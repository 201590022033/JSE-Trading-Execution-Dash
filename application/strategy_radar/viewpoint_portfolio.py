"""Semantic, read-only extraction of visible ViewPoint portfolio tables."""
from decimal import Decimal, InvalidOperation
import hashlib
import re
import unicodedata
from datetime import datetime, timezone

from application.portfolio_snapshot import ACCOUNT_FIELDS


ACCOUNT_LABELS = {
    "total portfolio value": "total_portfolio_value",
    "portfolio value": "total_portfolio_value",
    "account balance": "account_balance",
    "balance": "account_balance",
    "account equity": "account_equity",
    "equity": "account_equity",
    "cash balance": "cash_balance",
    "cash": "cash_balance",
    "available funds": "available_funds",
    "available trading funds": "available_funds",
    "buying power": "buying_power",
    "margin used": "margin_used",
    "available margin": "available_margin",
    "initial margin requirement": "initial_margin_requirement",
    "unrealised profit and loss": "unrealised_pnl",
    "unrealized profit and loss": "unrealised_pnl",
    "unrealised p&l": "unrealised_pnl",
    "unrealized p&l": "unrealised_pnl",
    "realised profit and loss": "realised_pnl",
    "realized profit and loss": "realised_pnl",
    "daily profit and loss": "daily_pnl",
    "daily p&l": "daily_pnl",
    "total profit and loss": "total_pnl",
    "total p&l": "total_pnl",
    "currency": "currency",
    "account": "identity_source",
    "account name": "account_label",
    "account number": "identity_source",
    "account id": "identity_source",
    "portfolio id": "identity_source",
    "account type": "account_type",
    "portfolio": "account_label",
    "as of": "valuation_at",
    "valuation time": "valuation_at",
}
IDENTITY_PRIORITIES = {
    "account": 1,
    "portfolio id": 2,
    "account number": 3,
    "account id": 3,
}

POSITION_LABELS = {
    "position id": "position_id", "account": "account_id",
    "instrument": "instrument_name", "instrument name": "instrument_name",
    "symbol": "instrument_id", "instrument id": "instrument_id",
    "type": "instrument_type", "instrument type": "instrument_type",
    "contract": "contract_id", "contract id": "contract_id",
    "expiry": "contract_expiry", "contract expiry": "contract_expiry",
    "direction": "direction", "side": "direction",
    "quantity": "quantity", "qty": "quantity", "contracts": "quantity",
    "average price": "entry_price", "average entry price": "entry_price",
    "entry price": "entry_price", "current price": "current_price",
    "market value": "market_value", "notional exposure": "notional_exposure",
    "unrealised p&l": "unrealised_pnl", "unrealized p&l": "unrealised_pnl",
    "realised p&l": "realised_pnl", "realized p&l": "realised_pnl",
    "currency": "currency", "price unit": "price_unit",
    "opened": "opened_at", "opened at": "opened_at",
    "status": "status", "margin": "margin_allocated",
    "margin allocated": "margin_allocated", "valuation time": "valuation_at",
}

ORDER_LABELS = {
    "order id": "order_id", "account": "account_id", "instrument": "instrument_name",
    "instrument id": "instrument_id", "order type": "order_type", "type": "order_type",
    "direction": "direction", "side": "direction", "quantity": "quantity",
    "qty": "quantity", "trigger price": "trigger_price", "stop price": "trigger_price",
    "limit price": "limit_price", "status": "status", "updated": "updated_at",
    "updated at": "updated_at", "position id": "position_id",
}

NUMERIC_FIELDS = set(ACCOUNT_FIELDS) | {
    "quantity", "entry_price", "current_price", "market_value", "notional_exposure",
    "unrealised_pnl", "realised_pnl", "margin_allocated", "trigger_price", "limit_price",
}


def _label(value):
    text = unicodedata.normalize("NFKC", value or "").strip().casefold()
    return re.sub(r"\s+", " ", text.rstrip(":"))


def _number(value):
    if value is None:
        return None
    text = unicodedata.normalize("NFKC", str(value)).strip()
    negative = text.startswith("(") and text.endswith(")")
    text = text.strip("()").replace("\u2212", "-").replace("\u00a0", "").replace(" ", "")
    text = re.sub(r"ZAR|USD|EUR|GBP|R|\$|€|£", "", text, flags=re.I)
    sign = -1 if negative else 1
    if text.startswith(("-", "+")):
        sign *= -1 if text[0] == "-" else 1
        text = text[1:]
    if not text or not re.fullmatch(r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?", text):
        return None
    try:
        result = Decimal(text.replace(",", ""))
    except InvalidOperation:
        return None
    if not result.is_finite():
        return None
    return float(abs(result) * sign)


def _value(field, value):
    if field in NUMERIC_FIELDS:
        return _number(value)
    return " ".join(str(value).split())[:160] if value is not None else None


def _identity(value):
    normalized = re.sub(r"\s+", "", str(value)).casefold()
    return "SB-" + hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]


def _rows(root):
    tables = root.locator("table")
    result = []
    for table_index in range(tables.count()):
        table = tables.nth(table_index)
        if not table.is_visible():
            continue
        rows = table.locator("tr")
        parsed = []
        for row_index in range(rows.count()):
            row = rows.nth(row_index)
            cells = row.locator("th,td")
            values = [cells.nth(index).inner_text().strip() for index in range(cells.count())]
            if values:
                parsed.append(values)
        if parsed:
            result.append((table, parsed))
    return result


def extract_portfolio_tables(root, *, retrieved_at=None):
    """Extract only exact-labelled balance rows and explicitly headed tables."""
    retrieved_at = (retrieved_at or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat()
    tables = _rows(root)
    account = {}
    positions = []
    orders = []
    positions_seen = False
    orders_seen = False
    positions_empty_confirmed = False
    orders_empty_confirmed = False
    identity_sources = []
    account_labels = []
    for table, rows in tables:
        for row in rows:
            if len(row) >= 2:
                field = ACCOUNT_LABELS.get(_label(row[0]))
                if field:
                    value = _value(field, row[1])
                    if value is not None:
                        if field == "identity_source":
                            identity_sources.append((IDENTITY_PRIORITIES[_label(row[0])], value))
                        elif field == "account_label":
                            account_labels.append(value)
                        else:
                            account[field] = value
        header = [_label(item) for item in rows[0]]
        if any(item in POSITION_LABELS for item in header) and (
            "instrument" in header or "instrument name" in header or "symbol" in header
        ) and any(item in header for item in ("quantity", "qty", "contracts")):
            positions_seen = True
            mapping = [POSITION_LABELS.get(item) for item in header]
            for row in rows[1:]:
                row_text = " ".join(row).strip().casefold()
                if len(row) == 1 and row_text in {"no open positions", "no positions"}:
                    positions_empty_confirmed = True
                    continue
                if len(row) != len(mapping):
                    continue
                item = {}
                for key, raw in zip(mapping, row):
                    if key:
                        value = _value(key, raw)
                        if value is not None:
                            item[key] = value
                if item.get("instrument_id") or item.get("instrument_name"):
                    item["retrieved_at"] = retrieved_at
                    positions.append(item)
        if any(item in ORDER_LABELS for item in header) and "order id" in header and "status" in header:
            orders_seen = True
            mapping = [ORDER_LABELS.get(item) for item in header]
            for row in rows[1:]:
                row_text = " ".join(row).strip().casefold()
                if len(row) == 1 and row_text in {"no working orders", "no orders"}:
                    orders_empty_confirmed = True
                    continue
                if len(row) != len(mapping):
                    continue
                item = {}
                for key, raw in zip(mapping, row):
                    if key:
                        value = _value(key, raw)
                        if value is not None:
                            item[key] = value
                if item.get("order_id"):
                    orders.append(item)
    position_state = ("AVAILABLE" if positions or positions_empty_confirmed else
                      "UNAVAILABLE" if not positions_seen else "PARTIAL")
    order_state = ("AVAILABLE" if orders or orders_empty_confirmed else
                   "PARTIAL" if orders_seen else "UNAVAILABLE")
    highest_identity_priority = max((priority for priority, _ in identity_sources), default=0)
    unique_sources = {
        value for priority, value in identity_sources
        if priority == highest_identity_priority
    }
    unique_labels = {value for value in account_labels}
    identity_ambiguous = len(unique_sources) > 1 or (not identity_sources and len(unique_labels) > 1)
    identity = (next(iter(unique_sources)) if len(unique_sources) == 1 else
                next(iter(unique_labels)) if not unique_sources and len(unique_labels) == 1 else None)
    if identity:
        account["account_id"] = _identity(identity)
        account["account_label"] = "Standard Bank account"
    for row in positions:
        if row.get("account_id"):
            row["account_id"] = _identity(row["account_id"])
        elif account.get("account_id"):
            row["account_id"] = account["account_id"]
    for row in orders:
        if row.get("account_id"):
            row["account_id"] = _identity(row["account_id"])
        elif account.get("account_id"):
            row["account_id"] = account["account_id"]
    account_has_values = any(
        key not in {"account_id", "account_label"} for key in account
    )
    account_state = (
        "AVAILABLE" if account_has_values and account.get("account_id")
        else "PARTIAL" if account_has_values else "UNAVAILABLE"
    )
    account_reason = (
        "ACCOUNT_SELECTION_AMBIGUOUS" if identity_ambiguous else
        "ACCOUNT_IDENTITY_UNAVAILABLE" if account_state == "PARTIAL" else
        "ACCOUNT_VALUES_UNAVAILABLE" if account_state == "UNAVAILABLE" else None
    )
    account["retrieved_at"] = retrieved_at
    observed = (account_has_values or bool(positions) or positions_empty_confirmed
                or bool(orders) or orders_empty_confirmed)
    return {
        "source": "Standard Bank ViewPoint",
        "retrieved_at": retrieved_at,
        "last_attempted_at": retrieved_at,
        "last_successful_at": retrieved_at if observed else None,
        "connection_state": "AVAILABLE" if observed else "UNAVAILABLE",
        "freshness": "FRESH" if observed else "UNAVAILABLE",
        "reason": None if observed else "PORTFOLIO_LAYOUT_UNSUPPORTED",
        "accounts": {
            "state": account_state,
            "reason": account_reason,
            "rows": [account] if account_has_values else [],
        },
        "positions": {"state": position_state,
                      "reason": None if position_state == "AVAILABLE" else "POSITIONS_NOT_COLLECTED",
                      "rows": positions},
        "working_orders": {"state": order_state,
                           "reason": None if order_state == "AVAILABLE" else "WORKING_ORDERS_NOT_COLLECTED",
                           "rows": orders},
    }
