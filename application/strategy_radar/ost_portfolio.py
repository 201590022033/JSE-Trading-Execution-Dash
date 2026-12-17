"""Read the standalone Standard Bank OST portfolio via its visible UI."""
from datetime import datetime, timezone
from hashlib import sha256
import re
from time import monotonic
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo

from playwright.sync_api import Error, TimeoutError as PlaywrightTimeoutError
from application.portfolio_snapshot import ost_account_key, ost_account_matches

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
    "cash balance": "cash_balance",
    "available funds": "available_funds",
    "account equity": "account_equity",
    "portfolio equity": "account_equity",
    "margin utilised": "margin_used",
    "margin used": "margin_used",
    "available margin": "available_margin",
    "unrealised p&l": "unrealised_pnl",
    "unrealised profit and loss": "unrealised_pnl",
    "realised p&l": "realised_pnl",
    "realised profit and loss": "realised_pnl",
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
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    return (parts.scheme == "https" and parts.netloc.casefold() in {HOST, HOST + ":443"}
            and (parts.path.casefold() == "/ost" or parts.path.casefold().startswith("/ost/")))


def _on(frame, path):
    return _ost_url(frame.url) and urlsplit(frame.url).path.casefold() == path


def ost_page(page):
    """Recognise the signed-in frame tree even if the outer URL is a shell.

    An embedded broker frame on another site must never qualify. Check the
    actual top document from the recorded frame, subject to same-origin policy.
    """
    if _ost_url(page.url):
        return True
    try:
        for frame in getattr(page, "frames", ()):
            if not (_on(frame, MENU) or _on(frame, PORTFOLIO)):
                continue
            if frame.evaluate("""host => {
                try {
                    return window !== top && location.origin === "https://" + host &&
                        top.location.origin === location.origin;
                } catch { return false; }
            }""", HOST) is True:
                return True
    except Error:
        return False
    return False


def _visible(locator):
    return [item for item in locator.all() if item.is_visible()]


def _recorded_menu_link(menu):
    """Activate the recorded nested Portfolio anchor without requiring pointer focus.

    None leaves other layouts to the visible menu route. False rejects ambiguous
    or unsafe links in the recorded layout, including new browsing targets.
    """
    return menu.evaluate(r"""({host, menuPath, portfolioPath}) => {
        if (location.origin !== 'https://' + host ||
                location.pathname.toLowerCase() !== menuPath) return false;
        const links = Array.from(document.querySelectorAll('a')).filter(
            a => a.textContent.trim().toLowerCase() === 'portfolio');
        if (links.length === 0) return null;
        if (links.length !== 1) return false;
        const link = links[0];
        if (!link.matches('ul > li > ul > li > a')) return null;
        const frames = Array.from(document.querySelectorAll('iframe,frame'));
        if (!frames.length) return null;
        const destination = frames.filter(f => f.name === link.target);
        if (!link.target || link.target.startsWith('_') || destination.length !== 1 ||
                link.hasAttribute('download') || link.hasAttribute('onclick') ||
                link.onclick || link.getAttribute('aria-disabled') === 'true' ||
                link.origin !== location.origin || link.pathname.toLowerCase() !== portfolioPath ||
                link.search || link.hash) return false;
        const content = destination[0].contentDocument;
        if (!content || content.location.origin !== location.origin ||
                !content.location.pathname.toLowerCase().startsWith('/ost/sp/frontofficesecure/'))
            return false;
        link.click();
        return true;
    }""", {"host": HOST, "menuPath": MENU, "portfolioPath": PORTFOLIO})


def _open_portfolio(page):
    menus = [frame for frame in page.frames if _on(frame, MENU)]
    if len(menus) != 1:
        return False
    menu = menus[0]
    activated = _recorded_menu_link(menu)
    if activated is not None:
        return activated
    portfolio = menu.get_by_role("link", name="Portfolio", exact=True)
    if not _visible(portfolio):
        parent = _visible(menu.get_by_text("My account", exact=True))
        if len(parent) != 1:
            return False
        try:
            parent[0].hover(timeout=1500)
            portfolio.first.wait_for(state="visible", timeout=1000)
        except PlaywrightTimeoutError as exc:
            raise ValueError("OST_MENU_TIMEOUT") from exc
    candidates = _visible(portfolio)
    if len(candidates) != 1:
        return False
    link = candidates[0]
    target_frame = link.get_attribute("target")
    if target_frame and target_frame != "_self":
        destinations = [frame for frame in page.frames if frame.name == target_frame]
        if len(destinations) != 1 or not _ost_url(destinations[0].url):
            return False
    href = link.get_attribute("href") or ""
    target = urljoin(menu.url, href)
    if not _ost_url(target) or urlsplit(target).path.casefold() != PORTFOLIO:
        return False
    link.click(timeout=2500)
    return True


def _account_identity(label):
    match = re.fullmatch(r"\s*([0-9]{5,})\s+-\s+(.+?)\s*", label)
    if not match:
        return None
    number, name = match.groups()
    # Preserve the exact trimmed display for pin verification and restoration.
    prefix, dot, suffix = name.partition(".")
    if dot and prefix.isdecimal() and (prefix != number or not suffix):
        return None
    return ost_account_key(number), name


def _matches_ost_option(expected, identity, ost_label_sha256):
    account_key, label = identity
    prefix, dot, suffix = label.partition(".")
    canonical = suffix if dot and prefix.isdecimal() else label
    if ost_account_matches(expected, account_key, canonical):
        return True
    # A broker display name can differ from the configured portfolio alias.
    # Bind the exact name to this composite. A name alone cannot select an account.
    if not isinstance(ost_label_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", ost_label_sha256):
        return False
    number, separator, alias = expected.partition(".")
    if (not separator or not alias or not re.fullmatch(r"[0-9]{5,}", number)
            or account_key != ost_account_key(number)):
        return False
    return sha256((expected + "\n" + label).encode("utf-8")).hexdigest() == ost_label_sha256


def _account_selection(frame, expected, *, ost_label_sha256=None):
    accounts = _visible(frame.locator(ACCOUNT))
    if len(accounts) != 1:
        return None
    labels = accounts[0].evaluate("""element => {
        const selected = element.selectedOptions[0];
        const defaults = Array.from(element.options).filter(option => option.defaultSelected);
        // OST's Go button applies an account change. A pending dropdown edit
        // must not relabel a portfolio rendered for the previous account.
        if (element.multiple || !selected || !(defaults.length === 1 && defaults[0] === selected
            || !defaults.length && element.options.length === 1)) return null;
        return {selected: selected.label, options: Array.from(element.options, option => option.label)};
    }""")
    if not labels:
        return None
    current = _account_identity(labels["selected"])
    choices = [_account_identity(label) for label in labels["options"]]
    matches = [item for item in choices if item and _matches_ost_option(expected, item, ost_label_sha256)]
    if not current or len(matches) != 1:
        return None
    keys = [item[0] for item in choices if item]
    if keys.count(current[0]) != 1 or keys.count(matches[0][0]) != 1:
        return None
    return current, matches[0]


def _apply_portfolio_account(frame, original, selected):
    """Use only the portfolio account selector's same-page Go submission."""
    if not _on(frame, PORTFOLIO):
        return False
    selector = frame.locator(ACCOUNT + ":visible")
    if selector.count() != 1:
        return False
    selector_id = selector.get_attribute("id")
    if not selector_id or not re.fullmatch(r"[A-Za-z0-9_]+_ctlUAS_ddlUserAccount", selector_id):
        return False
    prefix = selector_id.removesuffix("ddlUserAccount")
    go = frame.get_by_role("button", name="Go", exact=True).and_(
        frame.locator(f'[id^="{prefix}"]:visible'))
    if go.count() != 1 or not go.evaluate("""(button, id) => {
        const account = document.getElementById(id);
        const form = button.form;
        return form && account && form === account.form && button.type === 'submit'
            && !button.disabled && !button.hasAttribute('formaction')
            && !button.hasAttribute('formtarget') && !button.onclick && !account.onchange
            && (!form.target || form.target === '_self')
            && new URL(form.action).origin === location.origin
            && new URL(form.action).pathname === location.pathname
            && (!new URL(form.action).search || new URL(form.action).search === location.search);
    }""", selector_id):
        return False
    options = selector.evaluate("""el => {
        const selection = el.selectedOptions[0];
        if (!selection || !selection.defaultSelected) return [];
        return Array.from(el.options, opt => opt.label);
    }""")
    identities = [_account_identity(label) for label in options]
    if identities.count(selected) != 1 or identities.count(original) != 1:
        return False
    if selector.evaluate("el => el.selectedIndex") != identities.index(original):
        return False
    selected_index = identities.index(selected)
    selector.select_option(label=options[selected_index], timeout=1500)
    try:
        with frame.expect_navigation(wait_until="domcontentloaded", timeout=3500) as loaded:
            go.click(timeout=1500)
    except Error:
        # Revert only our own unsubmitted dropdown edit on the original document.
        if _on(frame, PORTFOLIO) and selector.count() == 1 and selector.evaluate(
                """(el, [pending, prior]) => el.selectedOptions[0]?.label === pending
                    && Array.from(el.options).some(opt => opt.defaultSelected && opt.label === prior)
                    && !el.onchange""", [options[selected_index], options[identities.index(original)]]):
            selector.select_option(label=options[identities.index(original)], timeout=1500)
        raise
    return bool(loaded.value and loaded.value.ok and _on(frame, PORTFOLIO))


def _target_rows(frame, expected, current, target, *, ost_label_sha256=None):
    """Require a fresh server-selected target and restore the previous account."""
    def selection():
        return _account_selection(frame, expected, ost_label_sha256=ost_label_sha256)

    switched = current != target
    if switched and not re.fullmatch(r"[0-9]{5,}\..+", expected):
        return None
    try:
        if switched and not _apply_portfolio_account(frame, current, target):
            return None
        if selection() != (target, target):
            return None
        rows = _portfolio_table(frame)
        if not _on(frame, PORTFOLIO) or selection() != (target, target):
            raise ValueError("OST_PORTFOLIO_CHANGED_DURING_READ")
        return rows
    finally:
        if switched:
            if selection() == (target, target):
                if not _apply_portfolio_account(frame, target, current):
                    raise ValueError("OST_ACCOUNT_RESTORE_FAILED")
            if selection() != (current, target):
                raise ValueError("OST_ACCOUNT_RESTORE_FAILED")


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
            field = SUMMARY_FIELDS.get(" ".join(cells[0].rstrip(":").casefold().split()))
            if field is not None:
                amount = _number(cells[1])
                if field in summary and summary[field] != amount:
                    raise ValueError("OST_PORTFOLIO_CONFLICTING_BALANCES")
                summary[field] = amount
    return summary, list(positions.values()), rejected


def _refresh_open_frame(page, frame):
    """GET only the known nested portfolio document, never replay a form submit."""
    original = frame.url
    if (frame.parent_frame is None or original.casefold() != f"https://{HOST}{PORTFOLIO}"
            or not frame.evaluate("""() => {
                try {
                    for (let current = window; current !== top; current = current.parent) {
                        if (current.parent.location.origin !== location.origin) return false;
                    }
                    return true;
                } catch { return false; }
            }""")):
        raise ValueError("OST_PORTFOLIO_REFRESH_UNSAFE")
    try:
        response = frame.goto(original, timeout=5000, wait_until="domcontentloaded")
    except PlaywrightTimeoutError as exc:
        raise ValueError("OST_PORTFOLIO_REFRESH_TIMEOUT") from exc
    except Error as exc:
        if page.is_closed() or frame.is_detached():
            raise
        raise ValueError("OST_PORTFOLIO_REFRESH_FAILED") from exc
    if frame.is_detached() or frame not in page.frames:
        raise ValueError("OST_FRAME_CHANGED")
    if _ost_url(frame.url) and _visible(frame.locator('input[type="password"]')):
        raise ValueError("AUTHENTICATION_REQUIRED")
    if (not response or response.status != 200 or response.request.method != "GET"
            or response.request.redirected_from is not None or response.url != original
            or response.frame is not frame or frame.url != original):
        raise ValueError("OST_PORTFOLIO_REFRESH_FAILED")


def read_portfolio(page, *, expected_portfolio=None, timeout_seconds=8, refresh_open=False,
                   ost_label_sha256=None):
    """Verify the designated portfolio before accepting its visible table."""
    timeout_reason = "OST_PORTFOLIO_NAVIGATION_TIMEOUT"
    try:
        if page.is_closed():
            return {"ok": False, "reason": "OST_PAGE_CLOSED"}
        if not isinstance(expected_portfolio, str) or not expected_portfolio.strip():
            return {"ok": False, "reason": "OST_PORTFOLIO_TARGET_NOT_CONFIGURED"}
        if not ost_page(page):
            return {"ok": False, "reason": "OST_PAGE_UNVERIFIED"}
        if any(_ost_url(frame.url) and _visible(frame.locator('input[type="password"]'))
               for frame in page.frames):
            return {"ok": False, "reason": "AUTHENTICATION_REQUIRED"}
        navigated = False
        open_frames = [frame for frame in page.frames if _on(frame, PORTFOLIO)]
        if not open_frames:
            navigated = _open_portfolio(page)
            if not navigated:
                return {"ok": False, "reason": "OST_PORTFOLIO_LINK_UNVERIFIED"}
        until = monotonic() + timeout_seconds
        frame = open_frames[0] if refresh_open and len(open_frames) == 1 else None
        original_selection = None
        account = None
        number, dot, alias = expected_portfolio.partition(".")
        portfolio_label = alias if dot and number.isdecimal() else expected_portfolio
        rows = []
        while True:
            if page.is_closed():
                return {"ok": False, "reason": "OST_PAGE_CLOSED"}
            frames = [frame for frame in page.frames if _on(frame, PORTFOLIO)]
            if len(frames) > 1:
                return {"ok": False, "reason": "OST_PORTFOLIO_PAGE_AMBIGUOUS"}
            if frame is not None and (not frames or frame is not frames[0]):
                return {"ok": False, "reason": "OST_FRAME_CHANGED"}
            if len(frames) == 1:
                frame = frames[0]
                timeout_reason = "OST_PORTFOLIO_ACCOUNT_TIMEOUT"
                if not frame.locator(ACCOUNT + ":visible").count():
                    if monotonic() >= until:
                        return {"ok": False, "reason": timeout_reason}
                    page.wait_for_timeout(150)
                    continue
                selection = _account_selection(frame, expected_portfolio, ost_label_sha256=ost_label_sha256)
                if selection is None:
                    return {"ok": False, "reason": "OST_PORTFOLIO_ACCOUNT_UNVERIFIED"}
                current, target = selection
                if original_selection is None:
                    original_selection = selection
                    # Applying a different account via Go already fetches a new document.
                    if refresh_open and open_frames and current == target:
                        _refresh_open_frame(page, frame)
                        continue
                elif selection != original_selection:
                    return {"ok": False, "reason": "OST_PORTFOLIO_CHANGED_DURING_READ"}
                rows = _target_rows(frame, expected_portfolio, current, target,
                                    ost_label_sha256=ost_label_sha256)
                if rows is None:
                    return {"ok": False, "reason": "OST_PORTFOLIO_ACCOUNT_UNVERIFIED"}
                account = target[0]
                if rows:
                    break
                if current != target:
                    return {"ok": False, "reason": "OST_PORTFOLIO_TABLE_UNVERIFIED"}
                timeout_reason = "OST_PORTFOLIO_TABLE_TIMEOUT"
            if monotonic() >= until:
                return {"ok": False, "reason": timeout_reason}
            page.wait_for_timeout(200)
        summary, positions, rejected = _read_rows(rows)
        has_currency_marker = any(
            re.search(r"\bR\s*[-+\d(]", " ".join(row["cells"])) for row in rows
        )
        currencies = {row["cells"][1].strip().upper() for row in rows
                      if not row["position"] and len(row["cells"]) >= 2
                      and row["cells"][0].rstrip(":").strip().casefold() == "account currency"}
        if currencies and currencies != {"ZAR"}:
            # This recorded layout quotes costs and margin in rand.
            return {"ok": False, "reason": "OST_PORTFOLIO_CURRENCY_UNVERIFIED"}
        explicit_empty = any(
            re.search(r"\bno\s+(?:open\s+)?positions\b", " ".join(row["cells"]), re.I)
            for row in rows
        )
        return {
            "ok": bool(summary or positions), "logged_in": True,
            "source": "Standard Bank OST", "url": f"https://{HOST}{PORTFOLIO}",
            "account_key": account,
            "account_label": portfolio_label,
            "currency": "ZAR" if currencies or has_currency_marker else None,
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
    except PlaywrightTimeoutError:
        return {"ok": False, "reason": timeout_reason}
    except Error as exc:
        message = str(exc).casefold()
        if page.is_closed() or "target page, context or browser has been closed" in message:
            return {"ok": False, "reason": "OST_PAGE_CLOSED"}
        if any(part in message for part in ("frame was detached", "frame has been detached",
                                            "execution context was destroyed", "frame is detached")):
            return {"ok": False, "reason": "OST_FRAME_CHANGED"}
        reason = ("OST_PORTFOLIO_NAVIGATION_FAILED" if timeout_reason == "OST_PORTFOLIO_NAVIGATION_TIMEOUT"
                  else "OST_PORTFOLIO_READ_UNAVAILABLE")
        return {"ok": False, "reason": reason}
    except ValueError as exc:
        if str(exc) in {"OST_PORTFOLIO_CHANGED_DURING_READ", "OST_ACCOUNT_RESTORE_FAILED",
                        "OST_PORTFOLIO_CONFLICTING_BALANCES", "OST_MENU_TIMEOUT",
                        "OST_PORTFOLIO_REFRESH_UNSAFE", "OST_PORTFOLIO_REFRESH_FAILED",
                        "OST_PORTFOLIO_REFRESH_TIMEOUT", "OST_FRAME_CHANGED",
                        "AUTHENTICATION_REQUIRED"}:
            return {"ok": False, "reason": str(exc)}
        return {"ok": False, "reason": "OST_PORTFOLIO_READ_UNAVAILABLE"}


def _menu_evidence(page):
    """Report only structure checks for the account menu, never browser content."""
    try:
        menus = [frame for frame in page.frames if _on(frame, MENU)]
        if len(menus) != 1:
            return {"unique_menu": False}
        return menus[0].evaluate("""path => {
            const links = Array.from(document.links).filter(
                a => a.textContent.trim().toLowerCase() === 'portfolio');
            if (links.length !== 1) return {unique_menu: true, unique_link: false};
            const link = links[0];
            const frames = Array.from(document.querySelectorAll('iframe,frame'));
            return {unique_menu: true, unique_link: true,
                    recorded_structure: link.matches('ul > li > ul > li > a'),
                    same_origin: link.origin === location.origin,
                    recorded_path: link.pathname.toLowerCase() === path,
                    query_present: Boolean(link.search || link.hash),
                    scripted: Boolean(link.onclick || link.hasAttribute('onclick')),
                    target_present: Boolean(link.target),
                    target_unique: frames.filter(f => f.name === link.target).length === 1};
        }""", PORTFOLIO)
    except Error:
        return {"menu_inspection_failed": True}


def read_open_portfolio(pages, *, expected_portfolio, refresh_open=False, ost_label_sha256=None):
    """Choose a unique existing OST portfolio tab or its observed navigation shell."""
    candidates = [page for page in pages if ost_page(page)]
    if len(candidates) != 1:
        return {"ok": False, "reason": "OST_PORTFOLIO_PAGE_AMBIGUOUS" if candidates else "OST_PAGE_UNAVAILABLE"}
    page = candidates[0]
    original_frames = {frame: frame.url for frame in page.frames if _ost_url(frame.url)}
    refreshing = refresh_open and any(_on(frame, PORTFOLIO) for frame in page.frames)
    result = read_portfolio(page, expected_portfolio=expected_portfolio, refresh_open=refreshing,
                            ost_label_sha256=ost_label_sha256)
    if result.get("reason") in {"OST_PORTFOLIO_LINK_UNVERIFIED", "OST_MENU_TIMEOUT",
                                "OST_PORTFOLIO_NAVIGATION_TIMEOUT"}:
        result["menu_checks"] = _menu_evidence(page)
    if page.is_closed():
        return {"ok": False, "reason": "OST_PAGE_CLOSED"}
    try:
        for frame in page.frames:
            if not _on(frame, PORTFOLIO):
                continue
            original = original_frames.get(frame)
            if original is None:
                raise Error("Unknown OST worksheet")
            if frame.url != original and not refreshing:
                restored = frame.goto(original, timeout=4000, wait_until="domcontentloaded")
                if not restored or not restored.ok or frame.url != original:
                    raise Error("Original OST worksheet was not restored")
        if result.get("ok") and any(
                frame.is_detached() or frame.url != original
                for frame, original in original_frames.items()):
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
        "available_funds": summary.get("available_funds", summary.get("available_trading_funds")),
        "available_before_auto_close_out": summary.get("available_before_auto_close_out"),
        "account_equity": summary.get("account_equity"),
        "cash_balance": summary.get("cash_balance"),
        "margin_used": summary.get("margin_used"),
        "available_margin": summary.get("available_margin"),
        "unrealised_pnl": summary.get("unrealised_pnl"),
        "realised_pnl": summary.get("realised_pnl"),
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
