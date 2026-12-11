"""Semantic, read-only extraction of visible ViewPoint portfolio tables."""
from decimal import Decimal, InvalidOperation
from math import isfinite
import re
import unicodedata
from datetime import datetime, timezone

from application.portfolio_snapshot import (
    ACCOUNT_FIELDS, normalize_account_identity, portfolio_account_key,
)


ACCOUNT_LABELS = {
    "total portfolio value": "total_portfolio_value",
    "portfolio value": "total_portfolio_value",
    "account balance": "account_balance",
    "balance": "account_balance",
    "account equity": "account_equity",
    "portfolio equity": "account_equity",
    "equity": "account_equity",
    "cash balance": "cash_balance",
    "cash": "cash_balance",
    "available funds": "available_funds",
    "available trading funds": "available_funds",
    "buying power": "buying_power",
    "margin used": "margin_used",
    "margin utilised": "margin_used",
    "margin utilized": "margin_used",
    "available margin": "available_margin",
    "initial margin requirement": "initial_margin_requirement",
    "unrealised profit and loss": "unrealised_pnl",
    "unrealized profit and loss": "unrealised_pnl",
    "unrealised p&l": "unrealised_pnl",
    "unrealized p&l": "unrealised_pnl",
    "realised profit and loss": "realised_pnl",
    "realized profit and loss": "realised_pnl",
    "realised p&l": "realised_pnl",
    "realized p&l": "realised_pnl",
    "daily profit and loss": "daily_pnl",
    "daily p&l": "daily_pnl",
    "total profit and loss": "total_pnl",
    "total p&l": "total_pnl",
    "currency": "currency",
    "account currency": "currency",
    "account": "identity_source",
    "account name": "account_label",
    "account number": "identity_source",
    "account id": "identity_source",
    "portfolio id": "identity_source",
    "account type": "account_type",
    "portfolio": "account_label",
    "as of": "valuation_at",
    "valuation time": "valuation_at",
    "valuation timestamp": "valuation_at",
}
IDENTITY_PRIORITIES = {
    "account": 1,
    "portfolio id": 2,
    "account number": 3,
    "account id": 3,
}

POSITION_LABELS = {
    "position id": "position_id", "account": "account_id", "account id": "account_id",
    "account number": "account_id", "portfolio id": "account_id", "portfolio": "account_id",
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
    "unrealised profit and loss": "unrealised_pnl", "unrealized profit and loss": "unrealised_pnl",
    "realised p&l": "realised_pnl", "realized p&l": "realised_pnl",
    "realised profit and loss": "realised_pnl", "realized profit and loss": "realised_pnl",
    "currency": "currency", "price unit": "price_unit",
    "opened": "opened_at", "opened at": "opened_at",
    "status": "status", "margin": "margin_allocated",
    "margin allocated": "margin_allocated", "valuation time": "valuation_at",
    "valuation timestamp": "valuation_at",
}

ORDER_LABELS = {
    "order id": "order_id", "account": "account_id", "instrument": "instrument_name",
    "account id": "account_id", "account number": "account_id", "portfolio": "account_id",
    "portfolio id": "account_id", "symbol": "instrument_id", "instrument name": "instrument_name",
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
    number = float(abs(result) * sign)
    return number if isfinite(number) else None


def _value(field, value):
    if field in NUMERIC_FIELDS:
        return _number(value)
    text = " ".join(str(value).split())[:160] if value is not None else ""
    if field == "currency":
        return text.upper() if re.fullmatch(r"[A-Za-z]{3}", text) else None
    return text or None


def _read_tables(root):
    # Read a single DOM generation so a delayed widget refresh cannot mix cells.
    return root.evaluate("""panel => {
        const tableSelector = 'table,[role="table"],[role="grid"]';
        const visible = node => node.checkVisibility({checkOpacity: true, checkVisibilityCSS: true})
            && !node.closest('[aria-hidden="true"],[hidden]');
        return Array.from(panel.querySelectorAll(tableSelector)).filter(visible).map(table => {
            const labelledBy = (table.getAttribute('aria-labelledby') || '').split(/\\s+/)
                .map(id => document.getElementById(id)).filter(node => node && visible(node))
                .map(node => node.innerText).join(' ');
            const owner = table.closest('[data-portfolio-id]');
            const scope = owner && owner !== panel && panel.contains(owner)
                ? owner.getAttribute('data-portfolio-id') : null;
            const rows = Array.from(table.querySelectorAll('tr,[role="row"]'))
                .filter(row => row.closest(tableSelector) === table && visible(row))
                .map(row => Array.from(row.querySelectorAll(
                    'th,td,[role="columnheader"],[role="rowheader"],[role="cell"],[role="gridcell"]'
                )).filter(cell => cell.closest('tr,[role="row"]') === row && visible(cell))
                .map(cell => cell.innerText.trim()))
                .filter(row => row.length && row.some(Boolean));
            const declared = Number(table.getAttribute('aria-rowcount'));
            return {
                name: table.getAttribute('aria-label') || labelledBy || table.caption?.innerText || '',
                scope,
                incomplete: declared === -1 || declared > rows.length,
                rows,
            };
        }).filter(table => table.rows.length);
    }""")


_ORDER_TITLES = {"orders", "working orders", "open orders", "active orders"}
_POSITION_TITLES = {"positions", "open positions", "holdings", "open holdings"}
_INSTRUMENT_COLUMNS = {"instrument", "instrument name", "instrument id", "symbol"}
_QUANTITY_COLUMNS = {"quantity", "qty", "contracts"}
_HISTORICAL_TITLE = re.compile(r"\b(history|closed|completed|executions|expired|cancelled|canceled)\b")
_TERMINAL_ORDER_STATES = {"closed", "filled", "executed", "cancelled", "canceled", "expired", "rejected"}


def _table_kind(name, header):
    name = _label(name)
    columns = set(header)
    if _HISTORICAL_TITLE.search(name) or columns & {"execution id", "trade id"}:
        return "ignore"
    if name in _ORDER_TITLES or columns & {"order id", "order type", "trigger price", "limit price"}:
        return "working_orders"
    if name in _POSITION_TITLES or (
            columns & _INSTRUMENT_COLUMNS and columns & _QUANTITY_COLUMNS):
        return "positions"
    return None


def _read_account(tables):
    fields = {}
    identity_sources = []
    labels = set()
    portfolio_ids = set()
    conflicts = False
    for table in tables:
        has_labels = False
        for row in table["rows"]:
            if len(row) != 2:
                continue
            label = _label(row[0])
            field = ACCOUNT_LABELS.get(label)
            value = _value(field, row[1]) if field else None
            if value is None:
                continue
            has_labels = True
            if field == "identity_source":
                identity_sources.append((IDENTITY_PRIORITIES[label], normalize_account_identity(value)))
                if label == "portfolio id":
                    portfolio_ids.add(normalize_account_identity(value))
            elif field == "account_label":
                labels.add(normalize_account_identity(value))
                if label == "portfolio":
                    portfolio_ids.add(normalize_account_identity(value))
            elif field in fields and fields[field] != value:
                conflicts = True
            else:
                fields[field] = value
        if has_labels and table.get("scope"):
            portfolio_ids.add(normalize_account_identity(table["scope"]))
    return fields, identity_sources, labels, portfolio_ids, conflicts


def _section_rows(tables, kind, aliases, account_id, retrieved_at, require_scope=None):
    if not tables:
        return {"state": "UNAVAILABLE", "reason": "NOT_COLLECTED", "rows": []}
    is_position = kind == "positions"
    mapping = POSITION_LABELS if is_position else ORDER_LABELS
    id_field = "position_id" if is_position else "order_id"
    empty_labels = {"no open positions", "no positions"} if is_position else {
        "no working orders", "no open orders", "no orders",
    }
    by_key = {}
    rejected = set()
    incomplete = False
    confirmed_empty = False
    for table in tables:
        scope = normalize_account_identity(table["scope"]) if table.get("scope") else None
        scope_unverified = require_scope is not None and scope != require_scope
        header = [_label(cell) for cell in table["rows"][0]]
        fields = [mapping.get(cell) for cell in header]
        recognized = [field for field in fields if field is not None]
        if (scope and scope not in aliases) or len(set(recognized)) != len(recognized):
            incomplete = True
            continue
        incomplete = incomplete or table.get("incomplete", False)
        if len(header) == 1 and header[0] in empty_labels:
            incomplete = incomplete or scope_unverified
            confirmed_empty = confirmed_empty or not scope_unverified
            continue
        for row in table["rows"][1:]:
            if len(row) == 1 and _label(row[0]) in empty_labels:
                incomplete = incomplete or scope_unverified
                confirmed_empty = confirmed_empty or not scope_unverified
                continue
            if len(row) != len(fields):
                incomplete = True
                continue
            item = {key: value for key, cell in zip(fields, row)
                    if key and (value := _value(key, cell)) is not None}
            status = _label(item.get("status"))
            if status in ({"closed", "settled"} if is_position else _TERMINAL_ORDER_STATES):
                continue
            raw_identity = item.get("account_id")
            row_account = normalize_account_identity(raw_identity) if raw_identity else None
            if ((row_account and row_account not in aliases)
                    or (scope_unverified and row_account != require_scope)):
                incomplete = True
                continue
            if not (item.get("instrument_id") or item.get("instrument_name")) or (
                    is_position and item.get("quantity") is None) or (
                    not is_position and (not item.get("order_id") or not item.get("status"))):
                incomplete = True
                continue
            if account_id:
                item["account_id"] = account_id
            if is_position:
                item["retrieved_at"] = retrieved_at
            stable_id = item.get(id_field)
            key = ("id", stable_id) if stable_id else ("row", tuple(sorted(item.items())))
            if key in rejected:
                continue
            if key not in by_key:
                by_key[key] = item
            elif by_key[key] != item or stable_id is None:
                # The same key now has conflicting data, or rows lack a broker
                # identity and we cannot tell duplicate rendering from two positions.
                incomplete = True
                rejected.add(key)
                del by_key[key]
    if incomplete or (confirmed_empty and by_key) or (not by_key and not confirmed_empty):
        return {"state": "PARTIAL", "reason": "PORTFOLIO_SECTION_INCOMPLETE", "rows": list(by_key.values())}
    return {"state": "AVAILABLE", "reason": None, "rows": list(by_key.values())}


def extract_portfolio_tables(root, *, retrieved_at=None, expected_portfolio_id=None,
                             after_account_switch=False):
    """Extract only broker-labelled values from the verified account's visible data."""
    retrieved_at = (retrieved_at or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat()
    by_kind = {None: [], "positions": [], "working_orders": []}
    for table in _read_tables(root):
        headers = [_label(cell) for cell in table["rows"][0]]
        kind = _table_kind(table.get("name"), headers)
        if kind != "ignore":
            by_kind[kind].append(table)
    account, identities, labels, portfolios, conflicts = _read_account(by_kind[None])
    highest_priority = max((priority for priority, _ in identities), default=0)
    candidates = {value for priority, value in identities if priority == highest_priority}
    if not candidates:
        candidates = labels
    identity = next(iter(candidates)) if len(candidates) == 1 else None
    reason = None
    aliases = set()
    if expected_portfolio_id:
        expected = normalize_account_identity(expected_portfolio_id)
        account_number, separator, _ = expected.partition(".")
        aliases = {expected, account_number} if separator and account_number.isdecimal() else {expected}
        exact_rendered = expected in portfolios or expected in {value for _, value in identities}
        foreign = (portfolios - {expected}) | {value for priority, value in identities
                                             if priority >= 2 and value not in aliases}
        if not exact_rendered or foreign or conflicts:
            reason = "PORTFOLIO_ACCOUNT_NOT_VERIFIED"
            identity = None
        else:
            identity = expected
    elif identity is not None:
        aliases.add(identity)
    if conflicts and reason is None:
        reason = "PORTFOLIO_ACCOUNT_VALUES_CONFLICT"
    account_id = portfolio_account_key(identity) if identity and reason is None else None
    available_values = any(field in account for field in ACCOUNT_FIELDS)
    account_reason = (reason or ("ACCOUNT_SELECTION_AMBIGUOUS" if len(candidates) > 1 else
                      "ACCOUNT_IDENTITY_UNAVAILABLE" if identity is None else
                      "ACCOUNT_VALUES_UNAVAILABLE" if not available_values else None))
    if account_id:
        account.update(account_id=account_id, account_label="Standard Bank account")
    accounts = {
        "state": ("AVAILABLE" if account_id and available_values else
                  "PARTIAL" if available_values or account_id else "UNAVAILABLE"),
        "reason": account_reason,
        "rows": [{**account, "retrieved_at": retrieved_at}]
        if (available_values or account_id) and not reason else [],
    }
    if reason:
        unavailable = {"state": "UNAVAILABLE", "reason": reason, "rows": []}
        positions = dict(unavailable)
        orders = dict(unavailable)
    else:
        # A selector change can leave previous-account grids mounted until their
        # own asynchronous refresh. Require account evidence on those grids.
        required = identity if after_account_switch else None
        positions = _section_rows(by_kind["positions"], "positions", aliases, account_id, retrieved_at, required)
        orders = _section_rows(by_kind["working_orders"], "working_orders", aliases, account_id, retrieved_at, required)
    observed = account_id is not None and any(
        section["state"] == "AVAILABLE" for section in (accounts, positions, orders)
    )
    return {
        "source": "Standard Bank ViewPoint",
        "account_id": account_id,
        "account_verified": bool(expected_portfolio_id and account_id),
        "retrieved_at": retrieved_at,
        "last_attempted_at": retrieved_at,
        "last_successful_at": retrieved_at if observed else None,
        "connection_state": "AVAILABLE" if observed else "UNAVAILABLE",
        "freshness": "FRESH" if observed else "UNAVAILABLE",
        "reason": None if observed else reason or "PORTFOLIO_LAYOUT_UNSUPPORTED",
        "accounts": accounts,
        "positions": positions,
        "working_orders": orders,
    }
