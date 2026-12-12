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


def _account_number(frame):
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
    match = re.fullmatch(r"\s*(\d{5,})\s+-\s+.+", label)
    return match.group(1) if match else None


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
            item.update(raw=cells, numbers=[_number(cell) for cell in cells[1:]])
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


def read_portfolio(page, *, expected_account=None, timeout_seconds=8):
    """Verify the selected account and the observed portfolio table before reading."""
    try:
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
        while True:
            frames = [frame for frame in page.frames if _on(frame, PORTFOLIO)]
            rows = _portfolio_table(frames[0]) if len(frames) == 1 else []
            if rows:
                break
            if monotonic() >= until:
                return {"ok": False, "reason": "OST_PORTFOLIO_TABLE_UNVERIFIED"}
            page.wait_for_timeout(200)
        frame = frames[0]
        account = _account_number(frame)
        if not account or (expected_account is not None and account != expected_account):
            return {"ok": False, "reason": "OST_PORTFOLIO_ACCOUNT_UNVERIFIED"}
        rows = _portfolio_table(frame)
        if not rows or not _on(frame, PORTFOLIO) or _account_number(frame) != account:
            return {"ok": False, "reason": "OST_PORTFOLIO_CHANGED_DURING_READ"}
        summary, positions, rejected = _read_rows(rows)
        return {
            "ok": bool(summary or positions), "logged_in": True,
            "source": "Standard Bank OST", "url": f"https://{HOST}{PORTFOLIO}",
            "account_key": "OST-" + sha256(account.encode()).hexdigest()[:16],
            "currency": "ZAR", "broker_valuation_at": _valuation_time(rows),
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "navigated_to_portfolio": navigated,
            "cash_available": summary.get("available_trading_funds"), "summary": summary,
            "holdings": positions, "holdings_found": len(positions),
            "positions_state": "PARTIAL" if rejected or not positions else "AVAILABLE",
            "working_orders_state": "UNAVAILABLE",
            "message": "Read the selected Standard Bank OST portfolio.",
        }
    except (Error, ValueError):
        return {"ok": False, "reason": "OST_PORTFOLIO_READ_UNAVAILABLE"}


def read_open_portfolio(pages):
    """Choose a unique existing OST portfolio tab or its observed navigation shell."""
    ost_pages = [page for page in pages if _ost_url(page.url)]
    portfolios = [page for page in ost_pages if any(_on(frame, PORTFOLIO) for frame in page.frames)]
    shells = [page for page in ost_pages if any(_on(frame, MENU) for frame in page.frames)]
    candidates = portfolios or shells or ost_pages
    if len(candidates) != 1:
        return {"ok": False, "reason": "OST_PORTFOLIO_PAGE_AMBIGUOUS" if candidates else "OST_PAGE_UNAVAILABLE"}
    return read_portfolio(candidates[0])
