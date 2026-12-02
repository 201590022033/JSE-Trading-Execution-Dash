"""Typed, allow-listed Project A portfolio handoff for reports."""
from math import isfinite
import re
from typing import TypedDict


class PortfolioPosition(TypedDict, total=False):
    """One optional open Project A row; monetary values are ZAR."""
    ticker: str
    qty: int | float
    entry: int | float
    last: int | float
    stop: int | float
    target: int | float
    pnl_zar: int | float
    pnl_r: int | float
    status: str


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
    open_positions: list[PortfolioPosition]
    closed_today: list[ClosedPortfolioPosition]


_TICKER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,23}")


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
    numeric_fields = ("account_value", "cash", "open_risk_total", "day_pnl", "total_pnl")
    for key in numeric_fields:
        number = _number(value.get(key))
        if number is not None:
            result[key] = number
    for key in ("as_of", "source_label"):
        text = _clean_text(value.get(key), 120)
        if text:
            result[key] = text
    result["verified"] = value.get("verified") is True
    row_fields = {
        "open_positions": ("ticker", "qty", "entry", "last", "stop", "target", "pnl_zar", "pnl_r", "status"),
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
                    if field in ("ticker", "status"):
                        continue
                    number = _number(row.get(field))
                    if number is not None:
                        item[field] = number
                if key == "open_positions":
                    status = _clean_text(row.get("status"), 40)
                    if status:
                        item["status"] = status
                if item:
                    cleaned.append(item)
        result[key] = cleaned
    has_values = any(key in result for key in numeric_fields) or bool(
        result.get("open_positions") or result.get("closed_today")
    )
    return result if has_values else None
