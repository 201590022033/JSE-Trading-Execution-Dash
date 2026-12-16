"""Typed, allow-listed broker portfolio handoff for reports."""
from math import isfinite
import re
from typing import TypedDict


class PortfolioPosition(TypedDict, total=False):
    """One optional broker position; values retain the broker currency/unit."""
    ticker: str
    qty: int | float
    entry: int | float
    last: int | float
    stop: int | float
    target: int | float
    pnl_zar: int | float
    pnl_r: int | float
    status: str
    instrument_name: str
    instrument_type: str
    direction: str
    contract_id: str
    contract_expiry: str
    currency: str
    price_unit: str
    market_value: int | float
    notional_exposure: int | float
    unrealised_pnl: int | float
    realised_pnl: int | float
    margin_allocated: int | float
    opened_at: str
    pending_qty: int | float
    unit_cost: int | float
    total_cost: int | float
    previous_close_or_mtm: int | float
    current_or_bid_price: int | float
    current_value: int | float
    daily_price_change: int | float
    daily_change_percent: int | float
    daily_pnl: int | float
    total_price_change: int | float
    total_change_percent: int | float
    total_pnl: int | float
    initial_margin: int | float
    portfolio_weight_percent: int | float
    expiry_label: str
    current_price_basis: str


class ClosedPortfolioPosition(TypedDict, total=False):
    """One optional closed-today Project A row; monetary values are ZAR."""
    ticker: str
    qty: int | float
    entry: int | float
    exit: int | float
    pnl_zar: int | float
    pnl_r: int | float


class PortfolioStatus(TypedDict, total=False):
    """Optional values provided by Project A; metrics are never calculated here."""
    as_of: str
    source_label: str
    verified: bool
    account_value: int | float
    cash: int | float
    open_risk_total: int | float
    day_pnl: int | float
    total_pnl: int | float
    account_currency: str
    account_balance: int | float
    account_equity: int | float
    cash_balance: int | float
    available_funds: int | float
    buying_power: int | float
    margin_used: int | float
    available_margin: int | float
    initial_margin_requirement: int | float
    jset_cash_balance: int | float
    derivatives_initial_margin: int | float
    daily_derivatives_pnl: int | float
    total_cash: int | float
    available_trading_funds: int | float
    available_before_auto_close_out: int | float
    unrealised_pnl: int | float
    realised_pnl: int | float
    connection_state: str
    freshness: str
    retrieved_at: str
    valuation_at: str
    account_state: str
    positions_state: str
    positions_freshness: str
    working_orders_state: str
    working_orders_freshness: str
    working_orders: list[dict]
    broker_data: bool
    open_positions: list[PortfolioPosition]
    closed_today: list[ClosedPortfolioPosition]


_TICKER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,23}")
PORTFOLIO_UNAVAILABLE_DETAILS = {
    "PORTFOLIO_CONTROL_UNAVAILABLE": "The ViewPoint collector could not find the Portfolio control.",
    "PORTFOLIO_PANEL_UNAVAILABLE": "The ViewPoint collector could not open the Portfolio view.",
    "PORTFOLIO_LAYOUT_UNSUPPORTED": "The ViewPoint collector could not read the Portfolio view.",
    "PORTFOLIO_READ_FAILED": "The last ViewPoint Portfolio read failed.",
    "PORTFOLIO_TARGET_NOT_CONFIGURED": "The designated Standard Bank portfolio is unconfigured.",
    "PORTFOLIO_TARGET_INVALID": "The designated Standard Bank portfolio setting could not be read.",
    "PORTFOLIO_ACCOUNT_NOT_VERIFIED": "The collector could not verify the designated Standard Bank portfolio.",
    "PORTFOLIO_WORKSHEET_RESTORE_FAILED": "The collector could not restore the original ViewPoint worksheet.",
    "PORTFOLIO_DIALOG_CLOSE_FAILED": "The collector could not close the ViewPoint Portfolio panel.",
    "VIEWPOINT_PAGE_UNAVAILABLE": "The ViewPoint collector could not find its broker page.",
    "VIEWPOINT_PAGE_AMBIGUOUS": "The collector found more than one ViewPoint broker page.",
    "VIEWPOINT_WORKSHEET_STATE_UNKNOWN": "The collector could not identify the original ViewPoint worksheet.",
    "ACCOUNT_IDENTITY_UNAVAILABLE": "The saved ViewPoint portfolio has no verified account identity.",
    "SNAPSHOT_INVALID": "The saved ViewPoint portfolio could not be read.",
    "AUTHENTICATION_REQUIRED": "The existing Standard Bank collector session requires authentication.",
    "OST_PORTFOLIO_ACCOUNT_UNVERIFIED": "The selected OST account did not match the designated portfolio.",
    "OST_PORTFOLIO_LINK_UNVERIFIED": "The collector could not verify the OST Portfolio link.",
    "OST_PORTFOLIO_TABLE_UNVERIFIED": "The collector could not verify the OST Portfolio table.",
    "OST_WORKSHEET_RESTORE_FAILED": "The collector could not restore the original OST worksheet.",
    "OST_ACCOUNT_RESTORE_FAILED": "OST could not confirm the original account after the read.",
    "OST_PORTFOLIO_CHANGED_DURING_READ": "The selected OST portfolio changed during collection.",
    "OST_PAGE_UNAVAILABLE": "The collector could not see an OST page in the connected Edge session.",
    "OST_CHART_ONLY": "The collector can see ViewPoint but cannot see the OST account page in the same Edge session.",
    "OST_PAGE_NOT_ATTACHED": "Edge reports an OST tab, but the collector cannot read it through the current connection.",
    "OST_CONTEXT_SPLIT": "OST and ViewPoint are in different Edge sessions. The collector kept them separate.",
    "OST_CONTEXT_UNVERIFIED": "The collector could not confirm that OST and ViewPoint belong to the same Edge session.",
    "OST_PORTFOLIO_REFRESH_UNSAFE": "The open OST Portfolio frame could not be refreshed safely.",
    "OST_PORTFOLIO_REFRESH_TIMEOUT": "The open OST Portfolio frame did not refresh in time.",
    "OST_PORTFOLIO_REFRESH_FAILED": "OST did not return a verified Portfolio page on refresh.",
    "OST_PORTFOLIO_PAGE_AMBIGUOUS": "More than one OST portfolio page matches the request.",
    "OST_WORKING_ORDERS_NOT_VISIBLE": "Working orders were not available on the verified OST Portfolio page.",
    "OST_PORTFOLIO_TARGET_NOT_CONFIGURED": "The designated OST portfolio is not configured.",
    "OST_PORTFOLIO_READ_UNAVAILABLE": "The last OST portfolio read was unavailable.",
    "OST_MENU_TIMEOUT": "The OST account menu did not open in time.",
    "OST_PORTFOLIO_NAVIGATION_TIMEOUT": "The OST Portfolio frame did not finish opening.",
    "OST_PORTFOLIO_NAVIGATION_FAILED": "The collector could not open the OST Portfolio frame.",
    "OST_PORTFOLIO_ACCOUNT_TIMEOUT": "The OST account selector did not respond in time.",
    "OST_PORTFOLIO_TABLE_TIMEOUT": "The OST Portfolio table did not finish loading.",
    "OST_PORTFOLIO_CURRENCY_UNVERIFIED": "The OST portfolio currency could not be verified.",
    "OST_PORTFOLIO_CONFLICTING_BALANCES": "OST showed conflicting balances for the same label.",
    "OST_PAGE_CLOSED": "The OST tab closed during the portfolio read.",
    "OST_FRAME_CHANGED": "The OST worksheet changed during the portfolio read.",
}


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if isfinite(number) else None


def _clean_text(value, limit):
    return " ".join(value.split())[:limit] if isinstance(value, str) else ""


def clean_portfolio_status(value) -> PortfolioStatus | None:
    """Return only finite, allow-listed values; empty/unavailable means None."""
    if not isinstance(value, dict):
        return None
    if "state" in value:
        if value.get("state") != "AVAILABLE" or not isinstance(value.get("data"), dict):
            return None
        value = value["data"]
    result: PortfolioStatus = {}
    numeric_fields = (
        "account_value", "cash", "open_risk_total", "day_pnl", "total_pnl",
        "account_balance", "account_equity", "cash_balance", "available_funds",
        "buying_power", "margin_used", "available_margin",
        "initial_margin_requirement", "unrealised_pnl", "realised_pnl",
        "jset_cash_balance", "derivatives_initial_margin", "daily_derivatives_pnl",
        "total_cash", "available_trading_funds", "available_before_auto_close_out",
    )
    for key in numeric_fields:
        number = _number(value.get(key))
        if number is not None:
            result[key] = number
    for key in ("as_of", "source_label", "account_currency", "connection_state",
                "freshness", "retrieved_at", "valuation_at", "account_state", "positions_state",
                "working_orders_state", "positions_freshness", "working_orders_freshness"):
        text = _clean_text(value.get(key), 120)
        if text:
            result[key] = text
    currency = result.get("account_currency")
    if currency and not re.fullmatch(r"[A-Za-z]{3}", currency):
        result.pop("account_currency", None)
    result["verified"] = value.get("verified") is True
    result["broker_data"] = value.get("broker_data") is True
    row_fields = {
        "open_positions": (
            "ticker", "qty", "entry", "last", "stop", "target", "pnl_zar", "pnl_r",
            "status", "instrument_name", "instrument_type", "direction", "contract_id",
            "contract_expiry", "currency", "price_unit", "market_value",
            "notional_exposure", "unrealised_pnl", "realised_pnl", "margin_allocated", "opened_at",
            "pending_qty", "unit_cost", "total_cost", "previous_close_or_mtm",
            "current_or_bid_price", "current_value", "daily_price_change",
            "daily_change_percent", "daily_pnl", "total_price_change",
            "total_change_percent", "total_pnl", "initial_margin",
            "portfolio_weight_percent", "expiry_label", "current_price_basis",
        ),
        "closed_today": ("ticker", "qty", "entry", "exit", "pnl_zar", "pnl_r"),
    }
    for key, fields in row_fields.items():
        cleaned = []
        rows = value.get(key)
        if isinstance(rows, list):
            for row in rows:
                if not isinstance(row, dict):
                    continue
                item = {}
                ticker = _clean_text(row.get("ticker"), 24)
                if _TICKER.fullmatch(ticker):
                    item["ticker"] = ticker.upper()
                for field in fields:
                    if field in ("ticker", "status", "instrument_name", "instrument_type",
                                 "direction", "contract_id", "contract_expiry", "currency",
                                 "price_unit", "opened_at", "expiry_label",
                                 "current_price_basis"):
                        continue
                    number = _number(row.get(field))
                    if number is not None:
                        item[field] = number
                for field in fields:
                    if field in ("ticker", "status") or field in item:
                        continue
                    text = _clean_text(row.get(field), 80)
                    if text:
                        item[field] = text
                if key == "open_positions":
                    status = _clean_text(row.get("status"), 40)
                    if status:
                        item["status"] = status
                if item:
                    cleaned.append(item)
        result[key] = cleaned
    orders = []
    for row in value.get("working_orders", []) if isinstance(value.get("working_orders"), list) else []:
        if not isinstance(row, dict):
            continue
        item = {}
        for field in ("instrument_id", "instrument_name", "order_type", "direction", "status", "updated_at"):
            text = _clean_text(row.get(field), 80)
            if text:
                item[field] = text
        for field in ("quantity", "trigger_price", "limit_price"):
            number = _number(row.get(field))
            if number is not None:
                item[field] = number
        if item:
            orders.append(item)
    result["working_orders"] = orders
    has_values = result.get("broker_data") is True or any(key in result for key in numeric_fields) or bool(
        result.get("open_positions") or result.get("closed_today")
    )
    return result if has_values else None
