"""Compact, email-safe morning report presentation.

The report values are prepared by report.py; this module only selects and
formats existing values. Portfolio values come from the retained broker
snapshot and are never inferred from a scenario, journal, or paper fill.
"""
from datetime import datetime
from html import escape, unescape
from math import isfinite
import re

from .report import SAST
from .portfolio_contract import PortfolioStatus, clean_portfolio_status as _portfolio_status


PORTFOLIO_PLACEHOLDER = (
    "Portfolio snapshot unavailable. No balance or position is assumed."
)

CONDITION_ORDER = (
    "ema_uptrend",
    "breakout20",
    "ema20_reclaim",
    "rsi_50_70",
    "volume_above_prior20",
    "outperforming_benchmark20",
)
CONDITION_LABELS = {
    "ema_uptrend": "EMA uptrend",
    "breakout20": "Breakout",
    "ema20_reclaim": "Breakout",
    "rsi_50_70": "RSI 50-70",
    "volume_above_prior20": "Volume",
    "outperforming_benchmark20": "Benchmark",
}
TICKER_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,23}")


def select_backtest_candidates(cards):
    """Select a small review list using the editable placeholder-level rule.

    The default is deliberately provisional: at least 3 of the existing 6
    checks, ordered by checks met then the existing research rank, at most 3.
    """
    eligible = []
    for card in cards or []:
        if (not isinstance(card, dict) or card.get("applicable") != 6 or
                isinstance(card.get("passed"), bool) or
                not isinstance(card.get("passed"), int) or card["passed"] < 3):
            continue
        eligible.append(card)
    return sorted(
        eligible,
        key=lambda card: (
            -card["passed"],
            _rank_sort_value(card.get("rank")),
            str(card.get("instrument") or ""),
        ),
    )[:3]


def _rank_sort_value(value):
    number = _number(value)
    return number if number is not None else float("inf")


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if isfinite(result) else None


def _text(value, limit=240):
    return re.sub(r"\s+", " ", value).strip()[:limit] if isinstance(value, str) else ""


def _headline(value, limit=190):
    text = _text(unescape(value), limit) if isinstance(value, str) else ""
    if len(text) == limit and len(unescape(value)) > limit:
        text = text.rsplit(" ", 1)[0].rstrip() + "…"
    return text or "Headline unavailable"


def _ticker(value):
    text = _text(value, 24)
    return text.upper() if TICKER_RE.fullmatch(text) else ""


def _money(value):
    number = _number(value)
    return f"R{number:,.2f}" if number is not None else "No data"


def _signed_money(value):
    number = _number(value)
    if number is None:
        return "No data", "#5B6478"
    sign = "+" if number >= 0 else "-"
    color = "#1E7B4F" if number >= 0 else "#B3402F"
    return f"{sign}R{abs(number):,.2f}", color


def _signed_r(value):
    number = _number(value)
    if number is None:
        return "No data"
    sign = "+" if number >= 0 else "-"
    return f"{sign}{abs(number):g}R"


def _sast_stamp(value):
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            return "Unavailable"
        return parsed.astimezone(SAST).strftime("%Y-%m-%d %H:%M:%S SAST")
    except (AttributeError, TypeError, ValueError):
        return "Unavailable"


def _broker_money(value, currency):
    number = _number(value)
    if number is None:
        return "Unavailable"
    return f"{currency or 'Currency unavailable'} {number:,.2f}"


def _broker_order_text(order, currency):
    details = []
    for key in ("instrument_id", "order_type", "direction"):
        text = _text(order.get(key), 80)
        if text:
            details.append(text)
    if _number(order.get("quantity")) is not None:
        details.append("qty " + _display_qty(order.get("quantity")))
    status = _text(order.get("status"), 80)
    if status:
        details.append(status)
    prices = []
    if _number(order.get("trigger_price")) is not None:
        prices.append("trigger " + _broker_money(order["trigger_price"], currency))
    if _number(order.get("limit_price")) is not None:
        prices.append("limit " + _broker_money(order["limit_price"], currency))
    return " · ".join(part for part in (" · ".join(details), " / ".join(prices)) if part)


def _broker_collection_note(portfolio, section, label, has_rows):
    state = portfolio.get(f"{section}_state")
    freshness = portfolio.get(f"{section}_freshness")
    if has_rows:
        if freshness == "STALE":
            return f"Last-known {label}. The current collection is stale or unavailable."
        if state != "AVAILABLE" or freshness != "FRESH":
            return f"The {label} collection is incomplete."
        return None
    if (state == "AVAILABLE" and freshness == "FRESH"
            and portfolio.get("connection_state", "AVAILABLE") == "AVAILABLE"):
        return f"No {label} (complete broker observation)."
    return f"{label.capitalize()} unavailable or not collected."


def _ost_metrics(portfolio):
    fields = [
        ("Portfolio value", "account_value"),
        ("JSET cash balance", "jset_cash_balance"),
        ("Total cash", "total_cash"),
        ("Available trading funds", "available_trading_funds"),
        ("Derivatives initial margin", "derivatives_initial_margin"),
        ("Today's derivatives P&L", "daily_derivatives_pnl"),
        ("Value available before auto close out", "available_before_auto_close_out"),
        ("Account equity", "account_equity"),
        ("Cash balance", "cash_balance"),
        ("Margin used", "margin_used"),
        ("Available margin", "available_margin"),
        ("Unrealised P&L", "unrealised_pnl"),
        ("Realised P&L", "realised_pnl"),
    ]
    if portfolio.get("available_funds") != portfolio.get("available_trading_funds"):
        fields.append(("Available funds", "available_funds"))
    return fields


def _portfolio_html(portfolio_status, report_session=None, unavailable_detail=None):
    portfolio = _portfolio_status(portfolio_status)
    if not portfolio:
        return (
            '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
            'style="border:1px dashed #9AA3B5;border-radius:8px;background:#FFFFFF">'
            '<tr><td style="padding:16px"><strong style="color:#1B1F2A">Portfolio status</strong>'
            '<div style="font-size:13px;color:#5B6478;padding-top:5px">'
            + escape(unavailable_detail or PORTFOLIO_PLACEHOLDER) + "</div></td></tr></table>"
        )
    if portfolio.get("broker_data"):
        currency = portfolio.get("account_currency")
        native_ost = portfolio.get("source_label") == "Standard Bank OST"
        metrics = ([(escape(label, quote=False), key) for label, key in _ost_metrics(portfolio)]
                   if native_ost else (
            ("Total portfolio value", "account_value"),
            ("Account balance", "account_balance"),
            ("Account equity", "account_equity"),
            ("Cash balance", "cash_balance"),
            ("Available funds", "available_funds"),
            ("Buying power", "buying_power"),
            ("Margin used", "margin_used"),
            ("Available margin", "available_margin"),
            ("Initial margin requirement", "initial_margin_requirement"),
            ("Unrealised P&amp;L", "unrealised_pnl"),
            ("Realised P&amp;L", "realised_pnl"),
            ("Daily P&amp;L", "day_pnl"),
            ("Total P&amp;L", "total_pnl"),
        ))
        metric_rows = "".join(
            '<tr><td style="padding:4px 8px;color:#5B6478">'
            + label + '</td><td style="padding:4px 8px;text-align:right">'
            + escape(_broker_money(portfolio.get(key), currency)) + "</td></tr>"
            for label, key in metrics if _number(portfolio.get(key)) is not None
        )
        positions = portfolio.get("open_positions") or []
        position_note = _broker_collection_note(portfolio, "positions", "open positions", bool(positions))
        if positions:
            if native_ost:
                headers = ("Code", "Name", "Quantity", "Pending", "Unit cost", "Total cost",
                           "Previous close / MTM", "Current / Bid", "Current value", "Today's P&amp;L",
                           "Total P&amp;L", "Initial margin", "Portfolio weight", "Expiry", "Price basis")
                def ost_position_cells(row):
                    item_currency = row.get("currency") or currency
                    percent = lambda key: (f"{_number(row.get(key)):.2f}%"
                                           if _number(row.get(key)) is not None else "Unavailable")
                    return (
                        _ticker(row.get("ticker")) or "Unavailable",
                        _text(row.get("instrument_name"), 80) or "Unavailable",
                        _display_qty(row.get("qty")), _display_qty(row.get("pending_qty")),
                        _broker_money(row.get("unit_cost"), item_currency),
                        _broker_money(row.get("total_cost"), item_currency),
                        _broker_money(row.get("previous_close_or_mtm"), item_currency),
                        _broker_money(row.get("current_or_bid_price"), item_currency),
                        _broker_money(row.get("current_value"), item_currency),
                        _broker_money(row.get("daily_pnl"), item_currency),
                        _broker_money(row.get("total_pnl"), item_currency),
                        _broker_money(row.get("initial_margin"), item_currency),
                        percent("portfolio_weight_percent"),
                        _text(row.get("expiry_label"), 40) or "Unavailable",
                        _text(row.get("current_price_basis"), 40) or "Unavailable",
                    )
                row_values = [ost_position_cells(row) for row in positions]
            else:
                headers = ("Instrument", "Contract", "Type", "Direction", "Qty", "Entry", "Current", "P&amp;L", "Status")
                row_values = [(
                    row.get("ticker"), row.get("contract_id"), row.get("instrument_type"), row.get("direction"),
                    _display_qty(row.get("qty")),
                    " · ".join(item for item in (
                        _broker_money(row.get("entry"), row.get("currency") or currency),
                        _text(row.get("price_unit"), 40)) if item),
                    " · ".join(item for item in (
                        _broker_money(row.get("last"), row.get("currency") or currency),
                        _text(row.get("price_unit"), 40)) if item),
                    _broker_money(row.get("unrealised_pnl"), row.get("currency") or currency),
                    row.get("status"),
                ) for row in positions]
            rows = "".join(
                "<tr>" + "".join(
                    '<td style="padding:5px;border-bottom:1px solid #E3E7EF">'
                    + escape(_text(value, 80) or "Unavailable") + "</td>"
                    for value in values
                ) + "</tr>" for values in row_values
            )
            positions_html = ('<table width="100%" cellpadding="0" cellspacing="0"><tr>'
                              + "".join('<th align="left">' + label + "</th>" for label in headers)
                              + "</tr>" + rows + "</table>")
        else:
            positions_html = ""
        if position_note:
            positions_html = f"<p>{escape(position_note)}</p>" + positions_html
        orders = portfolio.get("working_orders") or []
        order_note = _broker_collection_note(portfolio, "working_orders", "working orders", bool(orders))
        orders_html = ("<ul>" + "".join(
            "<li>" + escape(_broker_order_text(item, currency)) + "</li>"
            for item in orders
        ) + "</ul>") if orders else ""
        if order_note:
            orders_html = f"<p>{escape(order_note)}</p>" + orders_html
        session_text = ("Market report session: " + _text(report_session, 20)
                        if report_session else "Market report session: unavailable")
        valuation = (_sast_stamp(portfolio.get("valuation_at"))
                     if portfolio.get("valuation_at") else "Unavailable")
        provenance = (
            f"<p>{escape(_text(portfolio.get('source_label'), 120) or 'Source unavailable')} · "
            f"Retrieved {_sast_stamp(portfolio.get('retrieved_at'))} · "
            f"Broker valuation {valuation} · "
            f"Freshness {escape(_text(portfolio.get('freshness'), 20) or 'UNAVAILABLE')} · "
            f"Completeness: accounts {escape(_text(portfolio.get('account_state'), 20) or 'UNAVAILABLE')}, "
            f"positions {escape(_text(portfolio.get('positions_state'), 20) or 'UNAVAILABLE')}, "
            f"working orders {escape(_text(portfolio.get('working_orders_state'), 20) or 'UNAVAILABLE')}</p>"
        )
        collection_detail = f"<p>{escape(unavailable_detail)}</p>" if unavailable_detail else ""
        return (
            '<div style="border:1px solid #D5DAE6;border-radius:8px;padding:12px">'
            f"<p>{escape(session_text)}</p>{provenance}{collection_detail}"
            f"<table width=\"100%\">{metric_rows}</table>"
            "<strong>Open positions</strong>" + positions_html
            + "<strong>Working orders</strong>" + orders_html + "</div>"
        )
    tiles = []
    for key, label in (
        ("account_value", "Account value"),
        ("cash", "Cash"),
        ("open_risk_total", "Open risk"),
        ("day_pnl", "Day P&amp;L"),
    ):
        if key == "day_pnl":
            amount, color = _signed_money(portfolio.get(key))
            value = (f'<span style="color:{color}">{escape(amount)}</span>'
                     if amount != "No data" else escape(amount))
        else:
            value = escape(_money(portfolio.get(key)))
        tiles.append(
            '<td width="25%" style="padding:8px;background:#F4F6FA;border-right:4px solid #FFFFFF">'
            '<div style="font-size:11px;color:#5B6478">' + label + "</div>"
            '<strong style="font-size:16px;color:#14213D">' + value + "</strong></td>"
        )
    parts = [
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>',
        "".join(tiles),
        "</tr></table>",
    ]
    positions = portfolio.get("open_positions") or []
    parts.append('<div style="padding-top:12px;font-weight:bold;color:#1B1F2A">Open positions</div>')
    if positions:
        parts.append(
            '<table role="presentation" width="100%" cellpadding="5" cellspacing="0" '
            'style="border-collapse:collapse;font-size:11px"><tr>'
            + "".join(
                '<th align="left" style="border-bottom:1px solid #D5DAE6;color:#5B6478">'
                + label + "</th>"
                for label in ("Share", "Qty", "Entry", "Last", "Stop", "Target", "P&amp;L")
            )
            + "</tr>"
        )
        for row in positions:
            pnl, color = _signed_money(row.get("pnl_zar"))
            pnl_html = escape(pnl)
            if pnl != "No data":
                pnl_html = f'<span style="color:{color}"><strong>{pnl}</strong></span>'
            values = (
                _ticker(row.get("ticker")) or "No data",
                _display_qty(row.get("qty")),
                _money(row.get("entry")),
                _money(row.get("last")),
                _money(row.get("stop")),
                _money(row.get("target")),
                pnl_html + "<br><span>" + escape(_signed_r(row.get("pnl_r"))) + "</span>",
            )
            parts.append(
                "<tr>" + "".join(
                    '<td style="border-bottom:1px solid #E3E7EF;vertical-align:top">'
                    + (value if index == 6 else escape(value)) + "</td>"
                    for index, value in enumerate(values)
                ) + "</tr>"
            )
        parts.append("</table>")
    else:
        parts.append('<div style="font-size:12px;color:#5B6478">No open positions reported.</div>')
    closed = portfolio.get("closed_today") or []
    if closed:
        parts.append('<div style="padding-top:12px;font-weight:bold;color:#1B1F2A">Closed today</div>')
        for row in closed:
            pnl, color = _signed_money(row.get("pnl_zar"))
            pnl_html = escape(pnl) if pnl == "No data" else (
                f'<span style="color:{color}"><strong>{pnl}</strong></span>'
            )
            parts.append(
                '<div style="font-size:12px;border-top:1px solid #E3E7EF;padding:5px 0">'
                + escape(_ticker(row.get("ticker")) or "No data")
                + " · qty " + escape(_display_qty(row.get("qty")))
                + " · entry " + escape(_money(row.get("entry")))
                + " · exit " + escape(_money(row.get("exit")))
                + " · P&amp;L " + pnl_html + " (" + escape(_signed_r(row.get("pnl_r"))) + ")</div>"
            )
    footer = []
    if portfolio.get("source_label"):
        footer.append(portfolio["source_label"])
    if portfolio.get("as_of"):
        footer.append("as of " + portfolio["as_of"])
    if _number(portfolio.get("total_pnl")) is not None:
        footer.append("Total P&L " + _money(portfolio["total_pnl"]))
    if portfolio.get("verified") is not True:
        footer.append("Broker fills unverified")
    parts.append(
        '<div style="font-size:11px;color:#5B6478;padding-top:10px">'
        + escape(" · ".join(footer) if footer else "Portfolio source time unavailable")
        + "</div>"
    )
    return "".join(parts)


def _display_qty(value):
    number = _number(value)
    if number is None:
        return "No data"
    return f"{number:g}"


def _condition_rows(card):
    supplied = {
        row.get("id"): row.get("state")
        for row in (card.get("conditions") or [])
        if isinstance(row, dict) and row.get("id") in CONDITION_LABELS
    }
    return [(key, supplied.get(key, "UNKNOWN")) for key in CONDITION_ORDER]


def _missing_conditions(card):
    states = dict(_condition_rows(card))
    missing = []
    for key in CONDITION_ORDER:
        if key in ("breakout20", "ema20_reclaim"):
            continue
        state = states[key]
        if state == "FAIL":
            missing.append(CONDITION_LABELS[key])
        elif state != "PASS":
            missing.append(CONDITION_LABELS[key] + " unknown")
    entry = [states["breakout20"], states["ema20_reclaim"]]
    if "PASS" not in entry:
        if "UNKNOWN" in entry:
            missing.append("Breakout unknown")
        elif entry == ["FAIL", "FAIL"]:
            missing.append("Breakout")
    return missing


def _condition_dots(card):
    dots = []
    for key, state in _condition_rows(card):
        label = CONDITION_LABELS[key]
        filled = state == "PASS"
        color = "#14213D" if filled else "#FFFFFF"
        dots.append(
            f'<span role="img" aria-label="{escape(label)} {escape(str(state).lower())}" '
            f'title="{escape(label)}: {escape(str(state).lower())}" '
            f'style="display:inline-block;width:8px;height:8px;border-radius:50%;'
            f'margin-right:4px;background:{color};border:2px solid '
            f'{"#14213D" if filled else "#9AA3B5"}"></span>'
        )
    return "".join(dots)


def _local_report_date(report):
    try:
        value = datetime.fromisoformat(report["generated_at"])
        local = value.astimezone(SAST)
        return local.strftime("%A ") + str(local.day) + local.strftime(" %B %Y")
    except (KeyError, TypeError, ValueError):
        return "Date unavailable"


def _metric(value):
    return str(value) if isinstance(value, int) and not isinstance(value, bool) else "No data"


def _dashboard_url():
    return "http://localhost:5000/"


def _friendly_warning(value):
    text = _text(value, 180)
    key, separator, detail = text.partition(":")
    labels = {
        "watches": "Watch list",
        "swing": "Swing conditions",
        "monitor": "5-minute monitor",
        "freshness": "Freshness",
        "news": "News",
        "calendar": "Calendar",
    }
    label = labels.get(key.casefold())
    return label + separator + detail if label and separator else text


def _portfolio_text(value, report_session=None, unavailable_detail=None):
    portfolio = _portfolio_status(value)
    if not portfolio:
        return ["Portfolio status", unavailable_detail or PORTFOLIO_PLACEHOLDER]
    lines = ["Portfolio status"]
    if portfolio.get("broker_data"):
        currency = portfolio.get("account_currency")
        native_ost = portfolio.get("source_label") == "Standard Bank OST"
        lines.append("Market report session: " + (_text(report_session, 20) or "unavailable"))
        if unavailable_detail:
            lines.append(unavailable_detail)
        metrics = (_ost_metrics(portfolio) if native_ost else (
            ("Total portfolio value", "account_value"),
            ("Account balance", "account_balance"),
            ("Account equity", "account_equity"),
            ("Cash balance", "cash_balance"),
            ("Available funds", "available_funds"),
            ("Buying power", "buying_power"),
            ("Margin used", "margin_used"),
            ("Available margin", "available_margin"),
            ("Initial margin requirement", "initial_margin_requirement"),
            ("Unrealised P&L", "unrealised_pnl"),
            ("Realised P&L", "realised_pnl"),
            ("Daily P&L", "day_pnl"),
            ("Total P&L", "total_pnl"),
        ))
        for label, key in metrics:
            if _number(portfolio.get(key)) is not None:
                lines.append(f"{label}: {_broker_money(portfolio[key], currency)}")
        positions = portfolio.get("open_positions") or []
        lines.append("Open positions")
        position_note = _broker_collection_note(portfolio, "positions", "open positions", bool(positions))
        if position_note:
            lines.append(position_note)
        if positions:
            for row in positions:
                if native_ost:
                    item_currency = row.get("currency") or currency
                    percent = _number(row.get("portfolio_weight_percent"))
                    weight = f"{percent:.2f}%" if percent is not None else "Unavailable"
                    lines.append(
                        f"{_ticker(row.get('ticker')) or 'Unavailable'} · "
                        f"{_text(row.get('instrument_name'), 80) or 'Name unavailable'} · "
                        f"quantity {_display_qty(row.get('qty'))} · "
                        f"pending {_display_qty(row.get('pending_qty'))} · "
                        f"unit cost {_broker_money(row.get('unit_cost'), item_currency)} · "
                        f"total cost {_broker_money(row.get('total_cost'), item_currency)} · "
                        f"previous close / MTM {_broker_money(row.get('previous_close_or_mtm'), item_currency)} · "
                        f"current / bid {_broker_money(row.get('current_or_bid_price'), item_currency)} · "
                        f"current value {_broker_money(row.get('current_value'), item_currency)} · "
                        f"today's P&L {_broker_money(row.get('daily_pnl'), item_currency)} · "
                        f"total P&L {_broker_money(row.get('total_pnl'), item_currency)} · "
                        f"initial margin {_broker_money(row.get('initial_margin'), item_currency)} · "
                        f"portfolio weight {weight} · "
                        f"expiry {_text(row.get('expiry_label'), 40) or 'Unavailable'} · "
                        f"price basis {_text(row.get('current_price_basis'), 40) or 'Unavailable'}"
                    )
                    continue
                instrument = _ticker(row.get("ticker")) or _text(row.get("instrument_name"), 80) or "Unavailable"
                contract = _text(row.get("contract_id"), 60)
                expiry = _text(row.get("contract_expiry"), 40)
                if contract:
                    instrument += " · contract " + contract
                if expiry:
                    instrument += " · expiry " + expiry
                unit = _text(row.get("price_unit"), 40)
                lines.append(
                    f"{instrument} · {_text(row.get('instrument_type'), 40) or 'Type unavailable'} · "
                    f"{_text(row.get('direction'), 20) or 'Direction unavailable'} · "
                    f"qty {_display_qty(row.get('qty'))} · "
                    f"entry {_broker_money(row.get('entry'), row.get('currency') or currency)}"
                    f"{' ' + unit if unit else ''} · "
                    f"current {_broker_money(row.get('last'), row.get('currency') or currency)}"
                    f"{' ' + unit if unit else ''} · "
                    f"P&L {_broker_money(row.get('unrealised_pnl'), row.get('currency') or currency)} · "
                    f"{_text(row.get('status'), 40) or 'Status unavailable'}"
                )
        lines.append("Working orders")
        orders = portfolio.get("working_orders") or []
        order_note = _broker_collection_note(portfolio, "working_orders", "working orders", bool(orders))
        if order_note:
            lines.append(order_note)
        for row in orders:
            lines.append(_broker_order_text(row, currency))
        lines.append(
            f"Source: {_text(portfolio.get('source_label'), 120) or 'Unavailable'} · "
            f"retrieved {_sast_stamp(portfolio.get('retrieved_at'))} · "
            f"broker valuation {_sast_stamp(portfolio.get('valuation_at')) if portfolio.get('valuation_at') else 'Unavailable'} · "
            f"Freshness {_text(portfolio.get('freshness'), 20) or 'UNAVAILABLE'} · "
            f"Completeness: accounts {_text(portfolio.get('account_state'), 20) or 'UNAVAILABLE'}, "
            f"positions {_text(portfolio.get('positions_state'), 20) or 'UNAVAILABLE'}, "
            f"working orders {_text(portfolio.get('working_orders_state'), 20) or 'UNAVAILABLE'}"
        )
        return lines
    tiles = (
        ("Account value", "account_value"),
        ("Cash", "cash"),
        ("Open risk", "open_risk_total"),
        ("Day P&L", "day_pnl"),
    )
    for label, key in tiles:
        value = _signed_money(portfolio.get(key))[0] if key == "day_pnl" else _money(portfolio.get(key))
        lines.append(f"{label}: {value}")
    lines.append("Open positions")
    positions = portfolio.get("open_positions") or []
    if positions:
        for row in positions:
            lines.append(
                f"{_ticker(row.get('ticker')) or 'No data'} · qty {_display_qty(row.get('qty'))} · "
                f"entry {_money(row.get('entry'))} · last {_money(row.get('last'))} · "
                f"stop {_money(row.get('stop'))} · target {_money(row.get('target'))} · "
                f"P&L {_signed_money(row.get('pnl_zar'))[0]} ({_signed_r(row.get('pnl_r'))})"
            )
    else:
        lines.append("No open positions reported.")
    for row in portfolio.get("closed_today") or []:
        lines.append(
            f"Closed today: {_ticker(row.get('ticker')) or 'No data'} · qty {_display_qty(row.get('qty'))} · "
            f"entry {_money(row.get('entry'))} · exit {_money(row.get('exit'))} · "
            f"P&L {_signed_money(row.get('pnl_zar'))[0]} ({_signed_r(row.get('pnl_r'))})"
        )
    footer = []
    if portfolio.get("source_label"):
        footer.append(portfolio["source_label"])
    if portfolio.get("as_of"):
        footer.append("as of " + portfolio["as_of"])
    if _number(portfolio.get("total_pnl")) is not None:
        footer.append("Total P&L " + _money(portfolio["total_pnl"]))
    if portfolio.get("verified") is not True:
        footer.append("Broker fills unverified")
    lines.append(" · ".join(footer) if footer else "Portfolio source time unavailable")
    return lines


def render_email(report):
    """Return subject, plain-text, and HTML versions of the compact email."""
    report = report if isinstance(report, dict) else {}
    session = _text(report.get("session"), 20) or "date unavailable"
    date_label = _local_report_date(report)
    subject = f"JSE Dash · Morning brief · {date_label} · covers {session}"
    warnings = report.get("warnings") if isinstance(report.get("warnings"), list) else []
    cards = report.get("cards") if isinstance(report.get("cards"), list) else []
    source_states = report.get("source_states") if isinstance(report.get("source_states"), dict) else {}
    headlines = report.get("headlines") if isinstance(report.get("headlines"), list) else []
    headline_counts = report.get("headline_counts") if isinstance(report.get("headline_counts"), dict) else {}
    candidates = select_backtest_candidates(cards)
    alerts = report.get("alerts_fired")
    if alerts is None and report.get("monitor_available"):
        alerts = len(report.get("scorecard") or [])
    watched_count = len(cards) if source_states.get("watches") == "AVAILABLE" else None
    candidate_count = len(candidates) if (
        source_states.get("watches") == "AVAILABLE" and source_states.get("swing") == "AVAILABLE"
    ) else None
    top_cards = [card for card in cards if card.get("in_top5")][:5]
    shown_headlines = sorted(
        headlines,
        key=lambda row: (
            -(_number((row.get("attention") or {}).get("score")) or 0),
            str(row.get("headline") or ""),
        ),
    )[:5]
    hidden_count = (
        max(0, len(headlines) - len(shown_headlines))
        + sum(
            int(value) for key, value in headline_counts.items()
            if key in ("more_passing", "not_shown", "model_excluded", "below_display_floor")
            and isinstance(value, int) and not isinstance(value, bool) and value >= 0
        )
    )
    matched_any = any(
        (row.get("attention") or {}).get("matched_watches")
        for row in shown_headlines
    )
    portfolio = report.get("portfolio_status")

    tile_values = (
        ("Alerts fired", _metric(alerts)),
        ("Shares watched", _metric(watched_count)),
        ("Backtest ideas", _metric(candidate_count)),
        ("Data warnings", str(len(warnings))),
    )
    plain = [
        "JSE DASH · MORNING BRIEF",
        date_label + " · Covers " + session,
        " | ".join(label + ": " + value for label, value in tile_values),
        "",
        "1 · NEWS & HEADLINES, RANKED BY ATTENTION",
    ]
    html_parts = [
        '<html><body style="margin:0;padding:12px;background:#FFFFFF;font-family:Arial,sans-serif;color:#1B1F2A">',
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:680px;margin:0 auto;border-collapse:collapse">',
        '<tr><td style="padding:16px 14px;background:#14213D;color:#FFFFFF">',
        '<div style="font-size:11px;letter-spacing:1.2px;color:#D5DAE6">JSE DASH · MORNING BRIEF</div>',
        '<div style="font-size:20px;font-weight:bold;padding-top:4px">' + escape(date_label) + "</div>",
        '<div style="font-size:12px;color:#D5DAE6;padding-top:3px">Covers ' + escape(session) + "</div>",
        "</td></tr>",
        '<tr><td style="padding:10px 0"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>',
    ]
    for label, value in tile_values:
        html_parts.append(
            '<td width="25%" style="padding:10px 7px;background:#F4F6FA;border-right:4px solid #FFFFFF">'
            '<div style="font-size:10px;color:#5B6478">' + escape(label) + "</div>"
            '<strong style="font-size:17px;color:#14213D">' + escape(value) + "</strong></td>"
        )
    html_parts.append("</tr></table></td></tr>")

    def add_section(number, title):
        plain.extend(["", f"{number} · {title.upper()}"])
        html_parts.append(
            '<tr><td style="padding:20px 8px 7px;font-size:12px;font-weight:bold;'
            'letter-spacing:1.2px;color:#5B6478">'
            + str(number) + " · " + escape(title.upper()) + "</td></tr>"
        )

    html_parts.append(
        '<tr><td style="padding:20px 8px 7px;font-size:12px;font-weight:bold;'
        'letter-spacing:1.2px;color:#5B6478">1 · NEWS &amp; HEADLINES, RANKED BY ATTENTION</td></tr>'
    )
    if shown_headlines:
        for row in shown_headlines:
            attention = row.get("attention") if isinstance(row.get("attention"), dict) else {}
            score = _number(attention.get("score"))
            score_label = f"{score:g}" if score is not None else "No data"
            width = max(0.0, min(100.0, score)) if score is not None else 0.0
            sentiment = _text(row.get("sentiment"), 16).upper()
            tag = "▲ BULLISH" if sentiment == "BULLISH" else "▼ BEARISH" if sentiment == "BEARISH" else "NEWS"
            color = "#1E7B4F" if sentiment == "BULLISH" else "#B3402F" if sentiment == "BEARISH" else "#5B6478"
            source = _text(row.get("source"), 100) or "Source unavailable"
            if _text(row.get("kind"), 20).upper() == "SENS" and not source.upper().startswith("SENS"):
                source = "SENS · " + source
            headline = _headline(row.get("headline"))
            tickers = [_ticker(item) for item in (attention.get("matched_watches") or [])]
            tickers = [item for item in tickers if item]
            ticker_plain = ("[" + ", ".join(tickers) + "] ") if tickers else ""
            plain.extend([
                f"{tag} · {source}",
                ticker_plain + headline,
                f"Attention {score_label}/100",
            ])
            pills = "".join(
                '<span style="display:inline-block;margin-right:5px;padding:2px 6px;'
                'background:#14213D;color:#FFFFFF;border-radius:10px;font-size:10px">'
                + escape(ticker) + "</span>" for ticker in tickers
            )
            html_parts.append(
                '<tr><td style="padding:10px 8px;border-top:1px solid #E3E7EF">'
                '<div style="font-size:12px;color:' + color + ';font-weight:bold">'
                + escape(tag) + ' <span style="color:#5B6478;font-weight:normal">· '
                + escape(source) + "</span></div>"
                '<div style="font-size:14px;color:#1B1F2A;padding:4px 0">'
                + pills + escape(headline) + "</div>"
                '<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>'
                '<td style="background:#E3E7EF;height:6px;font-size:0;line-height:0">'
                '<table role="presentation" width="' + f"{width:.1f}" + '%" cellpadding="0" cellspacing="0"><tr>'
                '<td style="background:#14213D;height:6px;font-size:0;line-height:0">&nbsp;</td>'
                "</tr></table></td>"
                '<td width="42" align="right" style="font-size:12px;font-weight:bold;color:#14213D">'
                + escape(score_label) + "</td></tr></table></td></tr>"
            )
    else:
        note = "No qualifying headlines available."
        plain.append(note)
        html_parts.append('<tr><td style="padding:10px 8px;color:#5B6478">' + escape(note) + "</td></tr>")
    hidden_note = (
        "None of today's headlines name a watched share."
        if not matched_any else "At least one shown headline names a watched share."
    )
    hidden_note += f" {hidden_count} lower-ranked items hidden."
    plain.append(hidden_note)
    html_parts.append(
        '<tr><td style="padding:7px 8px;color:#5B6478;font-size:12px">'
        + escape(hidden_note) + "</td></tr>"
    )

    add_section(2, "Top 5 Shares — Conditions Met")
    if top_cards:
        plain.append("Share | Close | Conditions | Still missing")
        html_parts.append(
            '<tr><td style="padding:0 8px"><table role="presentation" width="100%" cellpadding="5" cellspacing="0" style="border-collapse:collapse">'
            '<tr><th align="left" style="font-size:11px;color:#5B6478">Share</th>'
            '<th align="left" style="font-size:11px;color:#5B6478">Close</th>'
            '<th align="left" style="font-size:11px;color:#5B6478">Conditions</th>'
            '<th align="left" style="font-size:11px;color:#5B6478">Still missing</th></tr>'
        )
        for card in sorted(
            top_cards,
            key=lambda item: (
                -(item.get("passed") if isinstance(item.get("passed"), int) and not isinstance(item.get("passed"), bool) else -1),
                _rank_sort_value(item.get("rank")),
            ),
        ):
            ticker = _ticker(card.get("instrument")) or "No data"
            close = _money(card.get("close"))
            passed = card.get("passed") if isinstance(card.get("passed"), int) and not isinstance(card.get("passed"), bool) else None
            count = f"{passed}/6" if passed is not None else "No data"
            missing = _missing_conditions(card)
            missing_text = ", ".join(missing) if missing else "None"
            plain.append(f"{ticker} | {close} | {count} | {missing_text}")
            html_parts.append(
                '<tr><td style="border-top:1px solid #E3E7EF;font-weight:bold">'
                + escape(ticker) + '</td><td style="border-top:1px solid #E3E7EF">'
                + escape(close) + '</td><td style="border-top:1px solid #E3E7EF;white-space:nowrap">'
                + _condition_dots(card) + '<strong style="font-size:11px;color:#14213D">'
                + escape(count) + "</strong></td>"
                '<td style="border-top:1px solid #E3E7EF;font-size:11px;color:#5B6478">'
                + escape(missing_text) + "</td></tr>"
            )
        html_parts.append("</table></td></tr>")
    else:
        note = "No watch data available." if source_states.get("watches") != "AVAILABLE" else "No watched shares available."
        plain.append(note)
        html_parts.append('<tr><td style="padding:8px;color:#5B6478">' + escape(note) + "</td></tr>")

    add_section(3, "Backtest Candidates · Placeholder-Level Default")
    if candidates:
        plain.extend(
            f"{_ticker(card.get('instrument')) or 'No data'} · {card['passed']} of 6 met · research rank {_metric(card.get('rank'))}"
            for card in candidates
        )
        html_parts.append('<tr><td style="padding:0 8px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>')
        for card in candidates:
            html_parts.append(
                '<td width="33%" style="padding:10px;border:1px solid #D5DAE6;border-radius:8px;vertical-align:top">'
                '<strong style="color:#14213D">' + escape(_ticker(card.get("instrument")) or "No data") + "</strong>"
                '<div style="font-size:12px;color:#5B6478;padding-top:4px">'
                + str(card["passed"]) + " of 6 met · research rank " + escape(_metric(card.get("rank")))
                + "</div></td>"
            )
        html_parts.append("</tr></table></td></tr>")
    else:
        note = "No shares currently meet the placeholder rule." if candidate_count == 0 else "Candidate data unavailable."
        plain.append(note)
        html_parts.append('<tr><td style="padding:8px;color:#5B6478">' + escape(note) + "</td></tr>")

    add_section(4, "Proposed Strategy Changes")
    plain.append("No new proposals.")
    html_parts.append(
        '<tr><td style="padding:12px;background:#F4F6FA;border-radius:8px">'
        + escape("No new proposals.") + "</td></tr>"
    )

    add_section(5, "Portfolio Status")
    unavailable_detail = _text(report.get("portfolio_unavailable_detail"), 120)
    plain.extend(_portfolio_text(portfolio, report.get("session"), unavailable_detail))
    html_parts.append('<tr><td style="padding:0 8px">'
                      + _portfolio_html(portfolio, report.get("session"), unavailable_detail)
                      + "</td></tr>")

    if warnings:
        caution = "; ".join(
            _friendly_warning(item).rstrip(". ")
            for item in warnings[:3] if _text(item, 180)
        )
        if caution:
            note = "Data caution: " + caution + ". Full list in the dashboard."
            plain.append(note)
            html_parts.append(
                '<tr><td style="padding:12px;background:#FFF4DB;color:#5C3D00;border-radius:8px;font-size:13px">'
                '<strong>Data caution:</strong> ' + escape(caution)
                + ". Full list in the dashboard.</td></tr>"
            )

    plain.extend(["", "Open the dashboard: " + _dashboard_url(), "Research reference only, not advice."])
    html_parts.extend([
        '<tr><td align="center" style="padding:24px 8px 8px">'
        '<a href="' + escape(_dashboard_url(), quote=True) + '" style="display:inline-block;background:#14213D;'
        'color:#FFFFFF;text-decoration:none;font-size:14px;font-weight:bold;padding:14px 28px;border-radius:8px">'
        "Open the dashboard</a></td></tr>",
        '<tr><td align="center" style="padding:0 8px 18px;font-size:11px;color:#5B6478">'
        "Research reference only, not advice.</td></tr>",
        "</table></body></html>",
    ])
    return subject, "\n".join(plain) + "\n", "".join(html_parts)
