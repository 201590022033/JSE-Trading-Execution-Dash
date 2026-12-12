"""Read the standalone Standard Bank OST portfolio via its visible UI."""
from datetime import datetime, timezone
from hashlib import sha256
import re
from time import monotonic
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo

from playwright.sync_api import Error

HOST = "securities.standardbank.co.za"
MENU = "/ost/sp/frontofficesecure/security/topmenu.aspx"
PORTFOLIO = "/ost/sp/frontofficesecure/portfoliomanagement/default.aspx"
ACCOUNT = 'select[id$="_ddlUserAccount"]'
SAST = ZoneInfo("Africa/Johannesburg")

SUMMARY_FIELDS = {
    "jset cash balance": "jset_cash_balance",
    "derivatives initial margin": "derivatives_initial_margin",
    "today's derivatives p&l": "daily_derivatives_pnl",
    "total cash": "total_cash",
    "portfolio value": "portfolio_value",
    "available trading funds": "available_trading_funds",
    "value available before auto close out": "available_before_auto_close_out",
}
POSITION_COLUMNS = {
    3: "unit_cost", 4: "total_cost", 5: "previous_close_or_mtm",
    6: "current_or_bid_price", 7: "current_value", 8: "daily_price_change",
    9: "daily_change_percent", 11: "daily_pnl", 12: "total_price_change",
    13: "total_change_percent", 15: "total_pnl", 16: "initial_margin",
    17: "portfolio_weight_percent",
}
POSITION_GROUPS = (
    "instrument", "cost", "prev close / mtm r", "current / bid", "today's movement",
    "total movement", "initial margin r", "% port", "on expiry", "tools",
)
POSITION_HEADINGS = (
    "code", "name", "quantity (pending)", "unit r", "total r", "price r", "total r",
    "price change r", "% change", "profit / loss r", "price change r", "% change", "profit / loss r",
)


def _ost_url(url):
    parts = urlsplit(url)
    return (parts.scheme == "https" and parts.netloc.casefold() == HOST
            and parts.path.casefold().startswith("/ost/"))


def _on(frame, path):
    return _ost_url(frame.url) and urlsplit(frame.url).path.casefold() == path


def _visible(locator):
    return [item for item in locator.all() if item.is_visible()]


def _open_portfolio(page):
    menus = [frame for frame in page.frames if _on(frame, MENU)]
    if len(menus) != 1:
        return False
    menu = menus[0]
    portfolio = menu.get_by_role("link", name="Portfolio", exact=True)
    if not _visible(portfolio):
        parent = _visible(menu.get_by_text("My account", exact=True))
        if len(parent) != 1:
            return False
        parent[0].hover(timeout=1500)
    candidates = _visible(portfolio)
    if len(candidates) != 1:
        return False
    link = candidates[0]
    href = link.get_attribute("href") or ""
    if href not in {"#", "javascript:void(0)", "javascript:void(0);"}:
        target = urljoin(menu.url, href)
        if not _ost_url(target) or urlsplit(target).path.casefold() != PORTFOLIO:
            return False
    link.click(timeout=2500)
    return True


def _account_selection(frame):
    accounts = _visible(frame.locator(ACCOUNT))
    if len(accounts) != 1:
        return None
    label = accounts[0].evaluate("""element => {
        const selected = element.selectedOptions[0];
        const defaults = Array.from(element.options).filter(option => option.defaultSelected);
        // OST's Go button applies an account change. A pending dropdown edit
        // must not relabel a portfolio rendered for the previous account.
        return selected && (defaults.length === 1 && defaults[0] === selected
            || !defaults.length && element.options.length === 1) ? selected.label : '';
    }""")
    match = re.fullmatch(r"\s*(\d{5,})\s+-\s+(.+?)\s*", label)
    return (match.group(1), match.group(2)) if match else None


def _portfolio_table(frame):
    return frame.evaluate("""() => {
        const shown = element => element.getClientRects().length &&
            getComputedStyle(element).visibility !== 'hidden';
        const tidy = cell => cell.innerText.replace(/\u00a0/g, ' ').trim();
        const matching = Array.from(document.querySelectorAll('table')).filter(table => {
            if (!shown(table)) return false;
            const rows = Array.from(table.rows);
            return rows.some(row => /^Portfolio as at\\s*:/i.test(tidy(row))) &&
                rows.some(row => {
                    const cells = Array.from(row.cells, tidy);
                    return cells[0] === 'Code' && cells[1] === 'Name' &&
                        /^Quantity/.test(cells[2] || '');
                });
        });
        if (matching.length !== 1) return [];
        return Array.from(matching[0].rows).filter(shown).map(row => ({
            cells: Array.from(row.cells, tidy),
            position: Array.from(row.cells[0]?.querySelectorAll('a[href]') || []).some(link =>
                link.hostname === location.hostname &&
                /^\\/ost\\/sp\\/frontofficesecure\\/product\\/quote\\//i.test(link.pathname)),
        }));
    }""")


def _number(text):
    text = re.sub(r"^\[\d{1,2}\]\s*", "", text.strip())
    text = text.removeprefix("R").strip().removesuffix("%").strip()
    if text.startswith("(") and text.endswith(")"):
        text = "-" + text[1:-1].strip()
    if not re.fullmatch(r"[+-]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?", text):
        return None
    value = float(text.replace(",", ""))
    return value if abs(value) <= 1e15 else None


def _valuation_time(rows):
    for row in rows:
        label = " ".join(row["cells"])
        match = re.search(r"Portfolio as at\s*:\s*(\d{1,2} [A-Za-z]{3} \d{4} \d{2}:\d{2})", label)
        if match:
            try:
                return datetime.strptime(match.group(1), "%d %b %Y %H:%M").replace(tzinfo=SAST).isoformat()
            except ValueError:
                return None
    return None


def _read_rows(rows):
    summary = {}
    positions = {}
    rejected = False
    headers = [
        tuple(re.sub(r"\s+|\[\d+\]", " ", cell).strip().casefold()
              for cell in row["cells"] if cell.strip())
        for row in rows if not row["position"]
    ]
    known_layout = POSITION_HEADINGS in headers and any(
        len(header) == len(POSITION_GROUPS)
        and all(actual.startswith(expected) for actual, expected in zip(header, POSITION_GROUPS))
        for header in headers
    )
    for row in rows:
        cells = row["cells"]
        if row["position"]:
            # The observed compact layout has two indicator cells between
            # percentage change and P&L. A different layout needs its own mapping.
            if (not known_layout or len(cells) != 20
                    or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,23}", cells[0])):
                rejected = True
                continue
            quantity = re.fullmatch(r"(.+?)(?:\s+\(([^)]+)\))?", cells[2])
            item = {"ticker": cells[0], "instrument_name": cells[1], "currency": "ZAR",
                    "quantity": _number(quantity.group(1)) if quantity else None,
                    "pending_quantity": _number(quantity.group(2)) if quantity and quantity.group(2) else None,
                    "expiry_label": cells[18] if cells[18] not in {"", "N/A"} else None,
                    "current_price_basis": "RULING_FALLBACK" if cells[6].startswith("[2]") else "CURRENT_OR_BID"}
            item.update({field: _number(cells[index]) for index, field in POSITION_COLUMNS.items()})
            ticker = item["ticker"].casefold()
            if item["quantity"] is None or ticker in positions:
                rejected = True
                continue
            positions[ticker] = item
        elif len(cells) >= 2:
            field = SUMMARY_FIELDS.get(cells[0].strip().rstrip(":").casefold())
            if field is not None:
                summary[field] = _number(cells[1])
    return summary, list(positions.values()), rejected


def read_portfolio(page, *, expected_portfolio=None, timeout_seconds=8):
    """Verify the designated portfolio before accepting its visible table."""
    try:
        if not isinstance(expected_portfolio, str) or not expected_portfolio.strip():
            return {"ok": False, "reason": "OST_PORTFOLIO_TARGET_NOT_CONFIGURED"}
        if not _ost_url(page.url):
            return {"ok": False, "reason": "OST_PAGE_UNVERIFIED"}
        if any(_ost_url(frame.url) and _visible(frame.locator('input[type="password"]'))
               for frame in page.frames):
            return {"ok": False, "reason": "AUTHENTICATION_REQUIRED"}
        navigated = False
        if not any(_on(frame, PORTFOLIO) for frame in page.frames):
            navigated = _open_portfolio(page)
            if not navigated:
                return {"ok": False, "reason": "OST_PORTFOLIO_LINK_UNVERIFIED"}
        until = monotonic() + timeout_seconds
        frame = None
        account = None
        portfolio_label = None
        rows = []
        while True:
            frames = [frame for frame in page.frames if _on(frame, PORTFOLIO)]
            if len(frames) == 1:
                frame = frames[0]
                selection = _account_selection(frame)
                if selection is None:
                    return {"ok": False, "reason": "OST_PORTFOLIO_ACCOUNT_UNVERIFIED"}
                account, portfolio_label = selection
                if re.sub(r"\s+", "", portfolio_label).casefold() != re.sub(
                        r"\s+", "", expected_portfolio).casefold():
                    return {"ok": False, "reason": "OST_PORTFOLIO_ACCOUNT_UNVERIFIED"}
                rows = _portfolio_table(frame)
                if rows:
                    break
            if monotonic() >= until:
                return {"ok": False, "reason": "OST_PORTFOLIO_TABLE_UNVERIFIED"}
            page.wait_for_timeout(200)
        rows = _portfolio_table(frame)
        if (not rows or not _on(frame, PORTFOLIO)
                or _account_selection(frame) != (account, portfolio_label)):
            return {"ok": False, "reason": "OST_PORTFOLIO_CHANGED_DURING_READ"}
        summary, positions, rejected = _read_rows(rows)
        has_currency_marker = any(
            re.search(r"\bR\s*[-+\d(]", " ".join(row["cells"])) for row in rows
        )
        explicit_empty = any(
            re.search(r"\bno\s+(?:open\s+)?positions\b", " ".join(row["cells"]), re.I)
            for row in rows
        )
        return {
            "ok": bool(summary or positions), "logged_in": True,
            "source": "Standard Bank OST", "url": f"https://{HOST}{PORTFOLIO}",
            "account_key": "OST-" + sha256(account.encode()).hexdigest()[:16],
            "account_label": portfolio_label,
            "currency": "ZAR" if has_currency_marker else None,
            "broker_valuation_at": _valuation_time(rows),
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "navigated_to_portfolio": navigated,
            "cash_available": summary.get("available_trading_funds"), "summary": summary,
            "holdings": positions, "holdings_found": len(positions),
            "positions_state": ("PARTIAL" if rejected else
                                "AVAILABLE" if positions or explicit_empty else "PARTIAL"),
            "positions_reason": ("OST_POSITION_LAYOUT_UNVERIFIED" if rejected else
                                 "OST_POSITIONS_EMPTY_UNCONFIRMED"
                                 if not positions and not explicit_empty else None),
            "working_orders_state": "UNAVAILABLE",
            "message": "Read the selected Standard Bank OST portfolio.",
        }
    except (Error, ValueError):
        return {"ok": False, "reason": "OST_PORTFOLIO_READ_UNAVAILABLE"}


def read_open_portfolio(pages, *, expected_portfolio):
    """Choose a unique existing OST portfolio tab or its observed navigation shell."""
    ost_pages = [page for page in pages if _ost_url(page.url)]
    portfolios = [page for page in ost_pages if any(_on(frame, PORTFOLIO) for frame in page.frames)]
    shells = [page for page in ost_pages if any(_on(frame, MENU) for frame in page.frames)]
    candidates = portfolios or shells or ost_pages
    if len(candidates) != 1:
        return {"ok": False, "reason": "OST_PORTFOLIO_PAGE_AMBIGUOUS" if candidates else "OST_PAGE_UNAVAILABLE"}
    page = candidates[0]
    original_frames = [(frame.name, frame.url) for frame in page.frames]
    result = read_portfolio(page, expected_portfolio=expected_portfolio)
    try:
        original_by_name = {name: url for name, url in original_frames if _ost_url(url)}
        restored = True
        for frame in page.frames:
            original = original_by_name.get(frame.name)
            if (original and _ost_url(frame.url) and frame.url != original
                    and _on(frame, PORTFOLIO)):
                frame.goto(original, timeout=4000, wait_until="domcontentloaded")
                restored = restored and frame.url == original
        if not restored:
            raise Error("Original OST worksheet was not restored")
    except Error:
        return {"ok": False, "reason": "OST_WORKSHEET_RESTORE_FAILED"}
    if not result.get("ok"):
        return result
    result["worksheet_restored"] = True
    return result


def snapshot_observation(result):
    """Map only labelled OST fields into the shared atomic snapshot contract."""
    from application.portfolio_snapshot import OST_SOURCE

    if not isinstance(result, dict) or not result.get("ok"):
        raise ValueError("OST_PORTFOLIO_READ_UNAVAILABLE")
    account_id = result.get("account_key")
    if not isinstance(account_id, str) or not account_id.startswith("OST-"):
        raise ValueError("OST_PORTFOLIO_ACCOUNT_UNVERIFIED")
    if not result.get("worksheet_restored", True):
        raise ValueError("OST_WORKSHEET_RESTORE_FAILED")
    summary = result.get("summary") if isinstance(result.get("summary"), dict) else {}
    account = {
        "account_id": account_id,
        "account_label": result.get("account_label"),
        "account_type": "LIVE",
        "currency": result.get("currency"),
        "retrieved_at": result.get("retrieved_at"),
        "valuation_at": result.get("broker_valuation_at"),
        "total_portfolio_value": summary.get("portfolio_value"),
        "jset_cash_balance": summary.get("jset_cash_balance"),
        "derivatives_initial_margin": summary.get("derivatives_initial_margin"),
        "daily_derivatives_pnl": summary.get("daily_derivatives_pnl"),
        "total_cash": summary.get("total_cash"),
        "available_trading_funds": summary.get("available_trading_funds"),
        "available_funds": summary.get("available_trading_funds"),
        "available_before_auto_close_out": summary.get("available_before_auto_close_out"),
    }
    holdings = result.get("holdings") if isinstance(result.get("holdings"), list) else []
    positions = []
    for item in holdings:
        if not isinstance(item, dict):
            continue
        positions.append({
            "account_id": account_id,
            "instrument_id": item.get("ticker"),
            "instrument_name": item.get("instrument_name"),
            "quantity": item.get("quantity"),
            "pending_quantity": item.get("pending_quantity"),
            "unit_cost": item.get("unit_cost"),
            "total_cost": item.get("total_cost"),
            "previous_close_or_mtm": item.get("previous_close_or_mtm"),
            "current_or_bid_price": item.get("current_or_bid_price"),
            "current_value": item.get("current_value"),
            "daily_price_change": item.get("daily_price_change"),
            "daily_change_percent": item.get("daily_change_percent"),
            "daily_pnl": item.get("daily_pnl"),
            "total_price_change": item.get("total_price_change"),
            "total_change_percent": item.get("total_change_percent"),
            "total_pnl": item.get("total_pnl"),
            "initial_margin": item.get("initial_margin"),
            "portfolio_weight_percent": item.get("portfolio_weight_percent"),
            "expiry_label": item.get("expiry_label"),
            "current_price_basis": item.get("current_price_basis"),
            "currency": item.get("currency"),
            "status": "OPEN",
        })
    account_state = "AVAILABLE" if any(
        isinstance(value, (int, float)) and not isinstance(value, bool)
        for value in account.values()
    ) else "PARTIAL"
    position_state = result.get("positions_state")
    return {
        "source": OST_SOURCE,
        "retrieved_at": result.get("retrieved_at"),
        "last_attempted_at": result.get("retrieved_at"),
        "last_successful_at": result.get("retrieved_at") if account_state == "AVAILABLE" else None,
        "connection_state": "AVAILABLE",
        "freshness": "FRESH",
        "account_id": account_id,
        "account_verified": True,
        "reason": result.get("positions_reason"),
        "accounts": {"state": account_state, "rows": [account]},
        "positions": {"state": position_state, "reason": result.get("positions_reason"),
                      "rows": positions},
        "working_orders": {"state": "UNAVAILABLE",
                           "reason": "OST_WORKING_ORDERS_NOT_VISIBLE", "rows": []},
    }
