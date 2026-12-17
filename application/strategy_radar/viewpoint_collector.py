"""Read-only ViewPoint chart export through a dedicated signed-in Edge profile."""
from datetime import datetime, timezone, timedelta
from hashlib import sha256
from math import ceil
from os import environ, getpid
import re
from time import monotonic, sleep
import json
import sqlite3
import sys
from pathlib import Path
from uuid import uuid4
from urllib.parse import urlsplit

from application.opportunities.ost_data import atomic_json
from application.opportunities.zebra_instruments import mappings
from scripts.local_runtime import process_lock
from .intraday_adapters import viewpoint_table_csv
from .intraday_store import IntradayCache
from .viewpoint_inbox import _EXPORT, _MAX_BYTES
from .viewpoint_export_coord import (automatic_futures_slot, export_lock, next_request,
                                     request_kind, validate_futures_download, FUTURES_IDS,
                                     AUTO_FUTURES_ORDER,
                                     futures_acquisition_cadence,
                                     futures_source_interval)
from .viewpoint_browser_connection import (
    BrowserConnectionError,
    edge_wait_seconds,
    edge_download_canary,
    edge_endpoint_info,
    load_edge_connection_config,
)
from .viewpoint_native_download import (
    NativeBrowserDownload,
    capture_native_edge_download,
)
from .viewpoint_maintenance import (
    read_maintenance_marker,
    request_admission_lock,
    write_maintenance_marker,
)

VIEWPOINT = 'https://viewpoint.iress.co.za/st/'

OST = 'https://securities.standardbank.co.za/ost/sp/frontofficesecure/legacy/newframes.asp'


def _viewpoint_chart(context):
    for page in context.pages:
        if urlsplit(page.url).hostname == 'viewpoint.iress.co.za':
            if page.get_by_role('button', name='Table View', exact=True).first.is_visible():
                return page
    return None


def _pinned_chart(context, folder, kind):
    """Use observed worksheet and widget selectors; never guess from focus.

    The local target manifest requires observed identities and an isolated
    store path before a futures export can touch the worksheet.
    """
    path = folder / 'viewpoint-chart-targets.json'
    if not path.is_file():
        return None
    targets = json.loads(path.read_text(encoding='utf-8'))
    target = targets.get(kind, {})
    # The signed-in ViewPoint accessibility tree on 4 Dec 2026 showed the
    # operational five-minute equity chart in COLLECTOR / Chart_48. SHARES /
    # Chart_46 was a separate 30-minute IMP chart and must not be repurposed.
    expected = 'COLLECTOR' if kind == 'equity' else 'ALMI'
    if target.get('worksheet_name') != expected:
        raise ValueError('ViewPoint worksheet identity is not configured')
    widget_id = target.get('widget_id')
    if not isinstance(widget_id, str) or not re.fullmatch(r'Chart_\d+', widget_id):
        raise ValueError('ViewPoint chart-widget identity is not configured')
    # The active worksheet may be Portfolio or another non-chart view. Resolve
    # the ViewPoint page before selecting the pinned worksheet; requiring a
    # currently visible Table View would prevent recovery from that state.
    pages = [page for page in context.pages
             if urlsplit(page.url).hostname == 'viewpoint.iress.co.za']
    if not pages:
        return None
    if len(pages) != 1:
        raise ValueError('ViewPoint page identity is ambiguous')
    page = pages[0]
    explicit_selector = target.get('worksheet_selector')
    worksheet = (page.locator(explicit_selector) if explicit_selector else
                 page.locator('#worksheetTabs').get_by_role(
                     'tab', name=re.compile(r'^' + re.escape(expected) + r'(?:\s|$)')))
    if worksheet.count() != 1:
        raise ValueError('ViewPoint worksheet identity mismatch')
    if explicit_selector:
        labels = {worksheet.get_attribute('aria-label'), worksheet.get_attribute('title')}
        if expected not in labels and worksheet.get_by_text(expected, exact=True).count() != 1:
            raise ValueError('ViewPoint worksheet identity mismatch')
    _activate(worksheet)
    widget = page.locator(target.get('widget_selector') or f'#{widget_id}')
    if (widget.count() != 1 or not widget.is_visible()
            or widget.get_attribute(target.get('widget_id_attribute') or 'id') != widget_id
            or widget.get_by_role('button', name='Table View', exact=True).count() != 1):
        if target.get('allow_dynamic_discovery') is not True:
            raise ValueError('ViewPoint chart-widget identity mismatch')
        # Widget IDs can change after a session restore. Resolve only within the
        # explicitly selected worksheet and only when one visible chart exists.
        # Multiple candidates are unsafe: never choose the focused chart.
        charts = page.locator('[id^="Chart_"]')
        candidates = [candidate for candidate in (charts.nth(i) for i in range(charts.count()))
                      if candidate.is_visible()
                      and re.fullmatch(r'Chart_\d+', candidate.get_attribute('id') or '')
                      and candidate.get_by_role('button', name='Table View', exact=True).count() == 1]
        if len(candidates) != 1:
            raise ValueError('ViewPoint dynamic chart identity is ambiguous')
        widget = candidates[0]
    return page, widget


def _futures_target(context, folder, command):
    """Check chart identity and isolated storage before worksheet selection."""
    request_kind(command)
    path = folder / 'viewpoint-chart-targets.json'
    if not path.is_file():
        return None, {'state': 'CHART_IDENTITY_REQUIRED',
                      'contract_id': command['contract_id']}
    target = json.loads(path.read_text(encoding='utf-8')).get('futures', {})
    if _isolated_futures_store_path(folder, target.get('isolated_store_path')) is None:
        return None, {'state': 'ISOLATED_FUTURES_STORE_REQUIRED',
                      'contract_id': command['contract_id']}
    pinned = _pinned_chart(context, folder, 'futures')
    if pinned is None:
        return None, {'state': 'OST_SIGN_IN_OR_CHART_SETUP_REQUIRED',
                      'contract_id': command['contract_id']}
    return pinned, None


def _isolated_futures_store_path(collector_folder, configured):
    """Keep futures receipts out of the operational equity collector store."""
    if not isinstance(configured, str) or not configured.strip():
        return None
    candidate = Path(configured)
    if not candidate.is_absolute() or candidate.suffix.lower() != '.sqlite3':
        return None
    candidate = candidate.resolve()
    collector_root = Path(collector_folder).resolve()
    if candidate == collector_root or collector_root in candidate.parents:
        return None
    collector_checkout = _git_checkout(collector_root)
    candidate_checkout = _git_checkout(candidate.parent)
    if candidate_checkout is not None and candidate_checkout != collector_checkout:
        return None
    return candidate


def _git_checkout(path):
    current = Path(path).resolve()
    for parent in (current, *current.parents):
        if (parent / '.git').exists():
            return parent
    return None


def _viewpoint_pages(context):
    return [page for page in context.pages
            if _safe_browser_page_host(page) == 'viewpoint.iress.co.za']


def _existing_ost_shell(page):
    from .ost_portfolio import MENU, PORTFOLIO, _on, ost_page

    return (ost_page(page) and not _visible_broker_auth_form(page)
            and any(_on(frame, MENU) or _on(frame, PORTFOLIO) for frame in page.frames))


def _portfolio_page_check(context):
    """Reconcile Playwright with Edge on the owner's socket. Never log URLs or IDs."""
    from playwright.sync_api import Error
    from .ost_portfolio import HOST, MENU, PORTFOLIO, _on, _ost_url, ost_page

    pages = context.pages
    evidence = {
        'ost_pages': sum(ost_page(p) for p in pages),
        'chart_pages': len(_viewpoint_pages(context)),
        'menu_frames': sum(_on(f, MENU) for p in pages for f in p.frames),
        'portfolio_frames': sum(_on(f, PORTFOLIO) for p in pages for f in p.frames),
    }
    if not context.browser:
        return evidence, None
    # Edge can report different profile IDs for pages Playwright groups into
    # one default context. Metadata can veto a read but never authorise one.
    try:
        session = context.browser.new_browser_cdp_session()
        try:
            targets = session.send('Target.getTargets')['targetInfos']
        finally:
            session.detach()
        shells = {p.url for p in pages if ost_page(p)}
        ost, charts = [], []
        for target in targets:
            url = target.get('url', '')
            if not isinstance(url, str) or not url.startswith('https://'):
                continue
            try:
                host = urlsplit(url).hostname
            except ValueError:
                continue
            if target.get('type') != 'page':
                if _ost_url(url):
                    key = 'edge_ost_frames' if target.get('type') == 'iframe' else 'edge_ost_other'
                    evidence[key] = evidence.get(key, 0) + 1
                continue
            if host == HOST and (_ost_url(url) or url in shells):
                ost.append(target)
            elif host == 'viewpoint.iress.co.za':
                charts.append(target)
        evidence['edge_ost_pages'] = len(ost)
        evidence['edge_chart_pages'] = len(charts)
        if len(ost) > 1 or len(charts) > 1:
            return evidence, 'OST_PORTFOLIO_PAGE_AMBIGUOUS'
        if ost and charts:
            if not all(t.get('browserContextId') for t in (ost[0], charts[0])):
                return evidence, 'OST_CONTEXT_UNVERIFIED'
            if ost[0]['browserContextId'] != charts[0]['browserContextId']:
                return evidence, 'OST_CONTEXT_SPLIT'
    except (Error, ValueError, TypeError, KeyError):
        evidence['edge_check_unavailable'] = True
    if (evidence['ost_pages'] and evidence['chart_pages']
            and (evidence.get('edge_ost_pages') != 1 or evidence.get('edge_chart_pages') != 1)):
        return evidence, 'OST_CONTEXT_UNVERIFIED'
    return evidence, None


def _portfolio_pages(context):
    """Wait briefly for a late existing tab without navigating or starting Edge."""
    from playwright.sync_api import Error, TimeoutError as PlaywrightTimeoutError
    from .ost_portfolio import ost_page

    if not any(ost_page(p) for p in context.pages):
        try:
            # Handle a newly attached Page as well as navigation of a blank
            # tab. Re-evaluate the full context after pumping queued events.
            context.wait_for_event('page', predicate=ost_page, timeout=2000)
        except PlaywrightTimeoutError:
            pass
        except Error:
            return [], 'OST_PAGE_CLOSED'
    evidence, reason = _portfolio_page_check(context)
    if not reason:
        pages = context.pages
        if any(ost_page(p) for p in pages):
            selected, status = _select_attached_browser_context(
                context.browser.contexts if context.browser else [context])
            if selected == context and status == 'CDP_READY':
                return pages, None
            reason = ('OST_CONTEXT_SPLIT' if status == 'CDP_CONTEXT_SPLIT'
                      else 'OST_PORTFOLIO_PAGE_AMBIGUOUS')
        elif evidence.get('edge_ost_pages') or evidence.get('edge_ost_other'):
            reason = 'OST_PAGE_NOT_ATTACHED'
        elif evidence['chart_pages']:
            reason = 'OST_CHART_ONLY'
    print('OST portfolio page checks', json.dumps(evidence), flush=True)
    return [], reason or 'OST_PAGE_UNAVAILABLE'


def _wait_for_attached_session(context, *, on_authentication_required,
                               timeout_seconds=1800):
    """Observe normal sign-in on this connection. Never trigger a broker login."""
    from .ost_portfolio import ost_page
    from playwright.sync_api import Error

    deadline = monotonic() + 8  # Allow a loading shell to finish rendering.
    waiting_for_auth = False
    while context.pages:
        selected, state = _select_attached_browser_context(context.browser.contexts)
        if state != 'CDP_READY':
            raise BrowserConnectionError(state)
        if selected is not context:
            raise BrowserConnectionError('CDP_CONTEXT_SPLIT')
        candidates = _viewpoint_pages(context) + [
            page for page in context.pages if ost_page(page)]
        if any((_visible_viewpoint_panel(page) and not _visible_broker_auth_form(page))
               or _existing_ost_shell(page) for page in candidates):
            return
        if not waiting_for_auth:
            login = next((page for page in candidates if _visible_broker_auth_form(page)), None)
            if login is not None:
                waiting_for_auth = True
                deadline = monotonic() + timeout_seconds
                on_authentication_required(login)
        remaining = deadline - monotonic()
        if remaining <= 0:
            return
        if not candidates:
            raise BrowserConnectionError('CDP_BROKER_TAB_NOT_FOUND')
        page = candidates[0]
        try:
            page.wait_for_timeout(min(1000, remaining * 1000))
        except Error:
            if not page.is_closed():
                raise
    raise BrowserConnectionError('CDP_BROKER_TAB_NOT_FOUND')


def _attached_broker_page_is_verified(context, page):
    """Keep the owner bound to its original broker tab and context."""
    try:
        selected, state = _select_attached_browser_context(context.browser.contexts)
        if state != 'CDP_READY' or selected != context or page not in context.pages:
            return False
        if _existing_ost_shell(page) and not page.is_closed():
            return True
        if (page.is_closed()
                or _safe_browser_page_host(page) != 'viewpoint.iress.co.za'
                or _visible_broker_auth_form(page)
                or not _visible_viewpoint_panel(page)):
            return False
        pages = _viewpoint_pages(context)
        return len(pages) == 1 and pages[0] == page
    except Exception:
        return False


def _select_attached_browser_context(contexts):
    """Select the unique Edge context with a ViewPoint or exact OST page."""
    from .ost_portfolio import ost_page

    viewpoint_matches = []
    ost_matches = []
    for context in contexts:
        viewpoint_matches.extend(
            (context, page) for page in _viewpoint_pages(context))
        ost_matches.extend(
            (context, page) for page in context.pages if ost_page(page))
    if len(viewpoint_matches) > 1:
        return None, 'CDP_BROKER_TAB_AMBIGUOUS'
    if len(ost_matches) > 1:
        return None, 'CDP_BROKER_TAB_AMBIGUOUS'
    if (viewpoint_matches and ost_matches
            and viewpoint_matches[0][0] is not ost_matches[0][0]):
        return None, 'CDP_CONTEXT_SPLIT'
    if viewpoint_matches:
        return viewpoint_matches[0][0], 'CDP_READY'
    if ost_matches:
        return ost_matches[0][0], 'CDP_READY'
    if not contexts:
        return None, 'CDP_CONTEXT_UNAVAILABLE'
    return None, 'CDP_BROKER_TAB_NOT_FOUND'


def _wait_for_broker_page(browser, *, original=None, on_wait=None, timeout_seconds=1800):
    """Observe tab changes over the same connection without driving any page."""
    from playwright.sync_api import Error, TimeoutError as PlaywrightTimeoutError
    from .ost_portfolio import ost_page

    deadline = monotonic() + timeout_seconds
    reported = None
    while browser.is_connected() and browser.contexts:
        context, reason = _select_attached_browser_context(browser.contexts)
        if original is not None and original not in browser.contexts:
            break
        if context is not None and original is not None and context is not original:
            return None, 'CDP_CONTEXT_SPLIT'
        if context is not None:
            if original is None:
                return context, 'CDP_READY'
            pages = _viewpoint_pages(context) + [p for p in context.pages if ost_page(p)]
            ready = next((p for p in pages if _attached_broker_page_is_verified(context, p)), None)
            if ready is not None:
                return ready, 'CDP_READY'
            reason = ('AUTHENTICATION_REQUIRED' if any(_visible_broker_auth_form(p) for p in pages)
                      else 'BROKER_TAB_PENDING')
        if reason != reported and on_wait:
            on_wait(reason)
        reported = reason
        remaining = deadline - monotonic()
        if remaining <= 0:
            return None, reason
        try:
            # Pump Playwright events even during a gap with no open broker pages.
            (original or browser.contexts[0]).wait_for_event(
                'page', timeout=max(1, min(1000, int(remaining * 1000))))
        except PlaywrightTimeoutError:
            pass
        except Error:
            break
    return None, 'CDP_CONTEXT_UNAVAILABLE'


def _attach_existing_edge(playwright, connection, *, on_wait=None, on_connect=None):
    """Attach once and resolve the existing broker context without navigation."""
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

    connection_state, websocket_endpoint = edge_endpoint_info(connection)
    if connection_state != 'CDP_READY':
        raise BrowserConnectionError(connection_state)
    started = datetime.now(timezone.utc)
    timeout_ms = ceil(edge_wait_seconds(started) * 1000)
    if on_connect:
        on_connect(started + timedelta(milliseconds=timeout_ms))
    try:
        browser = playwright.chromium.connect_over_cdp(
            websocket_endpoint, no_defaults=True, timeout=timeout_ms)
    except PlaywrightTimeoutError as exc:
        raise BrowserConnectionError('CDP_ATTACH_TIMEOUT') from exc
    context, context_state = _select_attached_browser_context(browser.contexts)
    if context_state == 'CDP_BROKER_TAB_NOT_FOUND' and on_wait:
        context, context_state = _wait_for_broker_page(
            browser, on_wait=on_wait, timeout_seconds=edge_wait_seconds(datetime.now(timezone.utc)))
    if context_state != 'CDP_READY':
        raise BrowserConnectionError(context_state)
    return browser, context


def _verify_attached_csv_downloads(context, browser, folder, connection):
    """Verify the CSV capability on the same socket on first chart export."""
    from scripts.viewpoint_edge_download_canary import verify_attached_download_canary

    browser_version = f'Edg/{browser.version}'
    if edge_download_canary(folder, browser_version=browser_version, config=connection) is None:
        verify_attached_download_canary(
            context, browser, folder, browser_version=browser_version,
            config=connection)


def _wait_for_ost_launch(context, ost_page, *, timeout_seconds, launch_state=None):
    """Follow the normal OST launcher and verify its popup or same-tab worksheet."""
    from playwright.sync_api import Error

    deadline = monotonic() + timeout_seconds
    if launch_state is None:
        launch_state = {'activated': False}
    while monotonic() < deadline:
        candidates = _viewpoint_pages(context)
        if len(candidates) > 1:
            return None
        if (candidates and _visible_viewpoint_panel(candidates[0])
                and not _visible_broker_auth_form(candidates[0])):
            return candidates[0]
        if (not launch_state['activated'] and not candidates and not ost_page.is_closed()
                and not _visible_broker_auth_form(ost_page)):
            for frame in ost_page.frames:
                if _safe_browser_page_host(frame) != 'securities.standardbank.co.za':
                    continue
                try:
                    link = frame.get_by_role('link', name='ViewPoint', exact=True)
                    if link.count() == 1 and link.is_visible():
                        launch_state['activated'] = True
                        _activate(link, timeout_ms=2000)
                        break
                except Error:
                    # The launcher could replace the frame before the click returns.
                    # A dispatched click is still counted as this attempt's launch.
                    if launch_state['activated']:
                        break
        pages = context.pages
        if not pages:
            break
        # Pump browser events while waiting for the OST sign-in or its popup.
        try:
            pages[0].wait_for_timeout(500)
        except Error:
            if pages[0] in context.pages:
                raise
    return None


def _open_ost_login_page(page, *, timeout_ms=15000):
    """Keep a committed broker login page open even if its DOM keeps loading."""
    from playwright.sync_api import TimeoutError

    try:
        page.goto(OST, wait_until='commit', timeout=timeout_ms)
    except TimeoutError:
        # A navigation timeout after commit must not close a usable sign-in
        # window. A closed page or a non-web placeholder remains a real error.
        if page.is_closed():
            raise
        host = _safe_browser_page_host(page)
        if not _is_standardbank_host(host) and host != 'viewpoint.iress.co.za':
            raise
    return 'AUTHENTICATION_PENDING'


def _open_viewpoint_page(page, *, timeout_ms=15000):
    """Navigate to ViewPoint at commit, without waiting for its full DOM load."""
    from playwright.sync_api import TimeoutError

    try:
        page.goto(VIEWPOINT, wait_until='commit', timeout=timeout_ms)
    except TimeoutError:
        if page.is_closed():
            raise
        if _safe_browser_page_host(page) != 'viewpoint.iress.co.za':
            raise
    return 'VIEWPOINT_NAVIGATION_PENDING'


def _restore_viewpoint_session(context, page, *, launch_state=None):
    """Restore through the existing profile, with one normal OST fallback."""
    from playwright.sync_api import Error, TimeoutError

    host = _safe_browser_page_host(page)
    if host != 'viewpoint.iress.co.za' and not _is_standardbank_host(host):
        original_url = page.url
        try:
            _open_viewpoint_page(page, timeout_ms=10000)
        except Error as exc:
            if page.is_closed():
                return page, False, 'VIEWPOINT_NAVIGATION_NOT_COMMITTED', type(exc).__name__
            # Let Chromium finish committing its error page before attempting
            # the OST navigation in the same tab.
            try:
                page.wait_for_url(lambda current: current != original_url,
                                  wait_until='commit', timeout=1000)
            except TimeoutError:
                pass
            except Error:
                return page, False, 'VIEWPOINT_NAVIGATION_NOT_COMMITTED', type(exc).__name__
        host = _safe_browser_page_host(page)
        if host != 'viewpoint.iress.co.za' and not _is_standardbank_host(host):
            try:
                _open_ost_login_page(page, timeout_ms=12000)
            except Error as exc:
                return page, False, 'OST_NAVIGATION_NOT_COMMITTED', type(exc).__name__
            host = _safe_browser_page_host(page)
            if host != 'viewpoint.iress.co.za' and not _is_standardbank_host(host):
                return page, False, 'OST_NAVIGATION_NOT_COMMITTED', 'OSTHostNotObserved'

    if _visible_broker_auth_form(page):
        return page, False, 'AUTHENTICATION_FORM_VISIBLE', None

    if _is_standardbank_host(host):
        try:
            restored = _wait_for_ost_launch(
                context, page, timeout_seconds=20, launch_state=launch_state)
        except Error as exc:
            return page, False, 'OST_LAUNCHER_NOT_VERIFIED', type(exc).__name__
        if restored:
            return restored, True, None, None
        candidates = _viewpoint_pages(context)
        if len(candidates) > 1:
            return page, False, 'AMBIGUOUS_VIEWPOINT_TABS', None
        # A launcher can open an unauthenticated or partially rendered popup.
        # Diagnose the popup itself instead of the original OST launcher tab.
        if not candidates:
            return page, False, 'OST_LAUNCHER_NOT_VERIFIED', 'ViewPointLaunchNotObserved'
        page = candidates[0]

    if _safe_browser_page_host(page) == 'viewpoint.iress.co.za':
        error_type = None
        try:
            page.locator('#worksheetTabs').wait_for(state='visible', timeout=8000)
        except Error as exc:
            error_type = type(exc).__name__
        if _visible_broker_auth_form(page):
            return page, False, 'AUTHENTICATION_FORM_VISIBLE', None
        if len(_viewpoint_pages(context)) > 1:
            return page, False, 'AMBIGUOUS_VIEWPOINT_TABS', None
        if _visible_viewpoint_panel(page):
            return page, True, None, None
        if _safe_browser_page_host(page) == 'viewpoint.iress.co.za':
            return page, False, 'WORKSHEET_NOT_DISCOVERED', error_type
        return page, False, 'VIEWPOINT_NAVIGATION_INTERRUPTED', error_type

    return page, False, 'OST_LAUNCHER_NOT_VERIFIED', None



def _activate(locator, *, key='Enter', timeout_ms=None):
    """Use the normal control, with keyboard activation if pointer input times out."""
    from playwright.sync_api import TimeoutError

    try:
        if timeout_ms is None:
            locator.click(no_wait_after=True)
        else:
            locator.click(timeout=timeout_ms, no_wait_after=True)
    except TimeoutError:
        locator.focus()
        locator.press(key, no_wait_after=True)


def _optional_unique_visible(locator, description):
    visible = [locator.nth(index) for index in range(locator.count())
               if locator.nth(index).is_visible()]
    if len(visible) > 1:
        raise ValueError(f'Ambiguous ViewPoint {description}')
    return visible[0] if visible else None


def _portfolio_control(page, tabs):
    # The operator's ViewPoint layout exposes a grey Portfolio toolbar action.
    controls = page.get_by_role('button', name='Portfolio', exact=True).or_(
        page.get_by_role('link', name='Portfolio', exact=True)).or_(
        page.get_by_role('menuitem', name='Portfolio', exact=True)).or_(
        page.locator('[title="Portfolio"], [aria-label="Portfolio"][tabindex]'))
    toolbar = _optional_unique_visible(controls, 'Portfolio control')
    if toolbar is not None:
        return toolbar, False
    return _optional_unique_visible(
        tabs.get_by_role('tab', name='Portfolio', exact=True), 'Portfolio worksheet'), True


def _portfolio_panel(page, control):
    dialogs = page.get_by_role('dialog', name='Portfolio', exact=True)
    dialog = _optional_unique_visible(dialogs, 'Portfolio dialog')
    if dialog is not None:
        return dialog, True
    panel_id = control.get_attribute('aria-controls')
    if panel_id and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*', panel_id):
        panel = _optional_unique_visible(page.locator(f'#{panel_id}'), 'Portfolio panel')
        if panel is not None:
            return panel, False
    panels = page.get_by_role('tabpanel', name='Portfolio', exact=True)
    return _optional_unique_visible(panels, 'Portfolio panel'), False


def _select_portfolio_account(page, panel, expected):
    name = re.compile(r'^(portfolio|portfolio account|select portfolio|account|account number)$', re.I)
    selectors = panel.get_by_role('combobox', name=name).or_(
        panel.get_by_role('button', name=name).and_(panel.locator('[aria-haspopup="listbox"]')))
    selector = _optional_unique_visible(selectors, 'Portfolio account selector')
    if selector is None:
        return False  # An already selected account still needs exact rendered data evidence.
    expected_label = re.compile(r'^\s*' + re.escape(expected) + r'\s*$', re.I)
    if selector.evaluate("element => element.tagName === 'SELECT'"):
        matches = selector.get_by_role('option', name=expected_label, include_hidden=True)
        if matches.count() != 1:
            raise ValueError('PORTFOLIO_ACCOUNT_NOT_VERIFIED')
        changed = not matches.evaluate('option => option.selected')
        if changed:
            label = matches.evaluate('option => option.label')
            selector.select_option(label=label, timeout=3000)
        if not matches.evaluate('option => option.selected'):
            raise ValueError('PORTFOLIO_ACCOUNT_NOT_VERIFIED')
        return changed
    selected = selector.evaluate("element => element.value || element.innerText || ''")
    if expected_label.fullmatch(selected):
        return False
    if selector.get_attribute('aria-expanded') != 'true':
        _activate(selector, timeout_ms=3000)
    popup_id = selector.get_attribute('aria-controls') or selector.get_attribute('aria-owns')
    popup = (page.locator(f'#{popup_id}')
             if popup_id and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*', popup_id) else panel)
    options = popup.get_by_role('option', name=expected_label)
    for _ in range(12):
        option = _optional_unique_visible(options, 'Portfolio account option')
        if option is not None:
            _activate(option, timeout_ms=3000)
            return True  # The data panel must also confirm the selection after it loads.
        page.wait_for_timeout(250)
    if selector.get_attribute('aria-expanded') == 'true':
        selector.press('Escape', timeout=1500)
    raise ValueError('PORTFOLIO_ACCOUNT_NOT_VERIFIED')


def _clear_security_search(field):
    field.focus()
    field.press('Control+A')
    field.press('Backspace')
    if field.input_value() != '':
        raise ValueError('ViewPoint security search did not clear')


def _select_exact_security_result(search, symbol):
    """Wait for one exact result before clicking it; never accept a partial match."""
    results = search.get_by_role('list', name='Results')
    item = results.get_by_text(symbol, exact=True)
    if item.count() != 1:
        raise ValueError('ViewPoint exact security result is missing or ambiguous')
    item.wait_for(state='visible', timeout=10000)
    _activate(item, timeout_ms=5000)
    return item


def _wait_for_selected_security(search, result, selected_symbol):
    """Allow one exact-result retry only while the search dialog is still open."""
    from playwright.sync_api import TimeoutError

    try:
        selected_symbol.wait_for(state='visible', timeout=5000)
        return
    except TimeoutError:
        pass
    if (search.is_visible() and result.count() == 1
            and result.is_visible()):
        result.click(timeout=5000, no_wait_after=True)
    selected_symbol.wait_for(state='visible', timeout=25000)


def _original_worksheet(page, tabs, folder):
    tab_list = tabs.locator('[role="tab"]')
    for selector in ('[role="tab"][aria-selected="true"]',
                     '[role="tab"][aria-current="page"]'):
        selected = tabs.locator(selector)
        if selected.count() == 1:
            selected_index = selected.evaluate(
                "(element) => Array.from(element.closest('#worksheetTabs')"
                ".querySelectorAll('[role=tab]')).indexOf(element)"
            )
            if isinstance(selected_index, int) and 0 <= selected_index < tab_list.count():
                return tab_list.nth(selected_index)
        if selected.count() > 1:
            return None

    manifest_path = folder / 'viewpoint-chart-targets.json'
    if not manifest_path.is_file():
        return None
    targets = json.loads(manifest_path.read_text(encoding='utf-8'))
    candidates = []
    for kind in ('futures', 'equity'):
        target = targets.get(kind, {})
        expected = target.get('worksheet_name')
        widget_id = target.get('widget_id')
        if (not isinstance(expected, str) or not isinstance(widget_id, str)
                or not re.fullmatch(r'Chart_\d+', widget_id)):
            continue
        worksheet = tabs.get_by_role(
            'tab', name=re.compile(r'^' + re.escape(expected) + r'(?:\s|$)'))
        if worksheet.count() != 1 or not worksheet.is_visible():
            continue
        widget = page.locator(target.get('widget_selector') or f'#{widget_id}')
        if (widget.count() == 1 and widget.is_visible()
                and widget.get_attribute(target.get('widget_id_attribute') or 'id') == widget_id):
            candidates.append(worksheet)
    return candidates[0] if len(candidates) == 1 else None


def _restore_portfolio_worksheet(page, tabs, original_tab, folder):
    if original_tab.count() != 1 or not original_tab.is_visible():
        raise ValueError('Original ViewPoint worksheet is unavailable for restoration')
    original = original_tab.element_handle(timeout=2000)
    for attempt in range(13):
        active = _original_worksheet(page, tabs, folder)
        if active is not None and active.evaluate('(tab, original) => tab === original', original):
            return
        if attempt == 0:
            _activate(original_tab, timeout_ms=3000)
        else:
            page.wait_for_timeout(250)
    raise ValueError('Original ViewPoint worksheet could not be verified after restoration')


def _futures_download_name(name, contract_id):
    """A verified contract export may carry a GUID or its exact chart symbol."""
    return bool(isinstance(name, str) and contract_id in FUTURES_IDS and (
        re.fullmatch(r'[0-9a-f-]{32,36}(?:\.csv)?', name, re.I)
        or re.search(r'(?<![A-Z0-9.-])' + re.escape(contract_id) + r'(?![A-Z0-9-])',
                     name, re.I) and name.lower().endswith('.csv')))


def _download_table(page, dialog, *, browser=None, symbol=None, futures=False):
    from playwright.sync_api import TimeoutError

    button = dialog.get_by_role('button', name='Download', exact=True)
    if browser is not None:
        expected_symbol = str(symbol or '').removesuffix('.JSE').upper()

        def expected_filename(name):
            if futures:
                return _futures_download_name(name, symbol)
            match = _EXPORT.fullmatch(name) if isinstance(name, str) else None
            return bool(match and match[1].upper() == expected_symbol)

        return capture_native_edge_download(
            browser, page,
            lambda: button.click(no_wait_after=True),
            fallback=lambda: (
                button.focus(),
                button.press('Enter', no_wait_after=True),
            ),
            expected_filename=expected_filename,
            timeout_ms=14000,
        )
    try:
        with page.expect_download(timeout=7000) as pending:
            try:
                button.click(no_wait_after=True)
            except TimeoutError:
                # A download may already have fired before click's wait failed.
                # Let the download event decide; do not discard its bytes.
                pass
        return pending.value
    except TimeoutError:
        with page.expect_download(timeout=7000) as pending:
            button.focus()
            button.press('Enter', no_wait_after=True)
        return pending.value


def _failure(exc, stage):
    # Keep diagnostics useful without retaining raw page text, URLs or credentials.
    message = str(exc).lower()
    reasons = [reason for reason in (
        'intercepts pointer events', 'outside of the viewport', 'not visible',
        'not enabled', 'not stable', 'detached', 'navigation', 'timeout',
    ) if reason in message]
    return {'stage': stage, 'error': type(exc).__name__, 'reasons': reasons}


class ExportFailure(ValueError):
    def __init__(self, stage, cause):
        self.detail = _failure(cause, stage)
        super().__init__(f'ViewPoint export failed at {stage}')


def _step(stage, action):
    from playwright.sync_api import Error
    try:
        return action()
    except (AssertionError, Error, OSError, ValueError) as exc:
        raise ExportFailure(stage, exc) from exc


def _dismiss(dialog):
    from playwright.sync_api import TimeoutError

    close = dialog.get_by_role('button', name='close', exact=True)
    try:
        _activate(close)
        dialog.wait_for(state='hidden')
    except TimeoutError:
        if dialog.is_visible():
            dialog.press('Escape')
            dialog.wait_for(state='hidden')


def _scoped_dialog(page, root, name):
    """Allow ViewPoint's modal portal without accepting ambiguous dialogs."""
    local = root.get_by_role('dialog', name=name)
    if root is page or local.count() == 1:
        return local
    global_dialog = page.get_by_role('dialog', name=name)
    if global_dialog.count() > 1:
        raise ValueError('Ambiguous ViewPoint dialog')
    return global_dialog if global_dialog.count() == 1 else local


def _export(page, symbol, *, root=None, futures=False, interval_minutes=None,
            capture_clocks=False, browser=None):
    root = root or page
    interval_minutes = (int(interval_minutes or futures_source_interval(symbol))
                        if futures else 5)
    interval_label = f'{interval_minutes} minute'
    dialog = _scoped_dialog(page, root, 'Data Table')
    if dialog.is_visible():
        _step('close prior table', lambda: _dismiss(dialog))
    chart = root.get_by_role('img', name=re.compile(
        re.escape(interval_label) + r' candle chart displays price over time for symbol '
        + re.escape(symbol) + r'\b'))
    search = _scoped_dialog(page, root, 'Search for security')
    if not chart.is_visible():
        if not search.is_visible():
            _step('open security search', lambda: _activate(root.get_by_role('button', name='Security Search', exact=True)))
        field = search.get_by_role('combobox', name='Input Search Text')
        _step('clear security search', lambda: _clear_security_search(field))
        _step('type security symbol', lambda: field.press_sequentially(symbol))
        if futures:
            result = _step('select exact security', lambda: _select_exact_security_result(search, symbol))
        else:
            _step('select exact security', lambda: _activate(
                search.get_by_role('list', name='Results').get_by_text(
                    symbol, exact=True)))
        selected_symbol = root.get_by_role('img', name=re.compile(
            r'candle chart displays price over time for symbol ' + re.escape(symbol) + r'\b'))
        selection_timeout_ms = 30000 if futures else 15000
        if futures:
            _step('verify selected security', lambda: _wait_for_selected_security(
                search, result, selected_symbol))
        else:
            _step('verify selected security', lambda: selected_symbol.wait_for(
                state='visible', timeout=selection_timeout_ms))
        if futures:
            _step('open periodicity menu', lambda: _activate(
                root.get_by_role('button', name='Periodicity', exact=True)))
            _step(f'select {interval_minutes} minute interval', lambda: _activate(
                root.get_by_role('menuitem', name=f'{interval_minutes} Min', exact=True)))
    elif search.is_visible():
        _step('close Search for security dialog', lambda: _dismiss(search))
    _step(f'verify {interval_minutes} minute symbol', lambda: chart.wait_for(
        state='visible', timeout=15000))
    _step('open data table', lambda: _activate(root.get_by_role('button', name='Table View', exact=True)))
    _step('verify table symbol', lambda: dialog.get_by_role('heading', name=f'Symbol: {symbol}', exact=True).wait_for(state='visible'))
    volume = dialog.get_by_role('columnheader', name='Volume', exact=True)
    if not volume.is_visible():
        columns = dialog.get_by_role('switch', name='Show Additional Columns')
        checked = _step('read volume setting', lambda: columns.get_attribute('aria-checked'))
        if checked == 'true':
            from playwright.sync_api import TimeoutError
            try:
                volume.wait_for(state='visible', timeout=1500)
            except TimeoutError:
                _step('reset additional columns', lambda: _activate(columns, key='Space'))
                from playwright.sync_api import expect
                _step('verify additional columns off', lambda: expect(columns).to_have_attribute('aria-checked', 'false', timeout=2500))
                _step('enable volume', lambda: _activate(columns, key='Space'))
        else:
            _step('enable volume', lambda: _activate(columns, key='Space'))
    _step('verify volume', lambda: volume.wait_for(state='visible', timeout=5000))
    export_started_at = datetime.now(timezone.utc).isoformat()
    export_started_clock = monotonic()
    download = _step(
        'download table',
        lambda: _download_table(
            page, dialog, browser=browser, symbol=symbol, futures=futures))
    native_download = isinstance(download, NativeBrowserDownload)
    event_observed_at = (
        download.download_event_observed_at_utc if native_download
        else datetime.now(timezone.utc).isoformat())
    event_observed_clock = (
        export_started_clock + download.export_to_download_event_seconds
        if native_download else monotonic())
    name = download.suggested_filename
    path = download.path if native_download else None
    try:
        match = _EXPORT.fullmatch(name)
        if not futures and (not match or match[1].upper() + '.JSE' != symbol):
            raise ExportFailure(
                'verify native filename',
                ValueError('Unexpected export instrument'))
        if path is None:
            path = _step('finish download', download.path)
        with path.open('rb') as stream:
            raw = stream.read(_MAX_BYTES + 1)
    finally:
        # Attached Edge saves native downloads to the owner's configured
        # directory. Remove only this collector-triggered file after reading it;
        # dedicated-profile Playwright downloads remain context-managed.
        if native_download and path is not None:
            download.remove_if_unchanged()
    completed_at = (
        download.download_completed_at_utc if native_download
        else datetime.now(timezone.utc).isoformat())
    download_completed_clock = (
        event_observed_clock + download.download_event_to_file_complete_seconds
        if native_download else monotonic())
    read_at = datetime.now(timezone.utc).isoformat()
    if capture_clocks:
        return name, raw, {
            'export_action_started_at_utc': export_started_at,
            'download_event_observed_at_utc': event_observed_at,
            'download_completed_at_utc': completed_at,
            'raw_read_at_utc': read_at,
            'export_to_download_event_seconds': max(
                0.0, event_observed_clock - export_started_clock),
            'download_event_to_file_complete_seconds': max(
                0.0, download_completed_clock - event_observed_clock),
        }
    return name, raw


class ViewPointCollector:
    def __init__(self, service):
        self.service = service
        self.profile = service.folder / 'viewpoint-edge-profile'

    def _enqueue_request(self, queue, request, command):
        try:
            with request_admission_lock(self.service.folder):
                maintenance = read_maintenance_marker(self.service.folder)
                if maintenance and maintenance.get('phase') in {'REQUESTED', 'RESTARTING'}:
                    return {
                        'state': 'COLLECTOR_MAINTENANCE',
                        'maintenance_phase': maintenance['phase'],
                        'instruments': {},
                    }
                if command.get('kind') == 'futures':
                    for existing in queue.glob('*.json'):
                        if (existing == request
                                or existing.with_suffix('.result').exists()):
                            continue
                        try:
                            queued = json.loads(existing.read_text(encoding='utf-8'))
                        except (OSError, ValueError):
                            continue
                        if (queued.get('kind') == 'futures'
                                and queued.get('contract_id') == command.get('contract_id')
                                and queued.get('interval_minutes') == command.get('interval_minutes')):
                            return {
                                'state': 'DUPLICATE_FUTURES_REQUEST_SUPPRESSED',
                                'contract_id': command['contract_id'],
                                'interval_minutes': command['interval_minutes'],
                                'existing_request_id': existing.stem,
                                'instruments': {},
                            }
                atomic_json(request, command)
        except TimeoutError:
            return {'state': 'COLLECTOR_ADMISSION_BUSY', 'instruments': {}}
        except (OSError, ValueError) as exc:
            return {
                'state': 'COLLECTOR_ADMISSION_UNAVAILABLE',
                'reason': type(exc).__name__,
                'instruments': {},
            }
        return None

    def collect(self, watches):
        from instrument_universe import eligible_watches
        watches = eligible_watches(watches)
        if not watches:
            return {'state':'EMPTY_ELIGIBLE_WATCHLIST','instruments':{}}
        if not (self.profile / 'Local State').is_file():
            return {'state': 'BROWSER_SETUP_REQUIRED', 'instruments': {}}
        try:
            import playwright.sync_api
        except ImportError:
            return {'state': 'PLAYWRIGHT_REQUIRED', 'instruments': {}}
        queue = self.service.folder / 'viewpoint-requests'
        try:
            if not 0 <= monotonic() - float((queue / 'heartbeat').read_text()) <= 120:
                raise ValueError('collector heartbeat expired')
        except (OSError, ValueError):
            return {'state': 'START_OST_SETUP', 'instruments': {}}
        deadline = monotonic() + 150

        def send(selected):
            request = queue / f'{uuid4().hex}.json'
            response = request.with_suffix('.result')
            partial = request.with_suffix('.partial')
            rejected = self._enqueue_request(queue, request, {'watches': selected})
            if rejected:
                return rejected
            try:
                while monotonic() < deadline:
                    if response.exists():
                        return json.loads(response.read_text(encoding='utf-8'))
                    sleep(0.25)
                # Each completed symbol is durable before the next export begins.
                request.unlink(missing_ok=True)
                for path in (response, partial):
                    if path.exists():
                        saved = json.loads(path.read_text(encoding='utf-8'))
                        if path == partial:
                            saved['state'] = 'COLLECTOR_TIMEOUT'
                        return saved
                return {'state': 'COLLECTOR_TIMEOUT', 'instruments': {}}
            finally:
                request.unlink(missing_ok=True)
                response.unlink(missing_ok=True)
                partial.unlink(missing_ok=True)

        first = send(watches)
        retry = [key for key, error in first.get('errors', {}).items()
                 if first.get('state') == 'CHECKED'
                 and first.get('instruments', {}).get(key) == 'EXPORT_UNAVAILABLE'
                 and error.get('stage') in {'verify five minute symbol', 'verify volume'}
                 and error.get('error') == 'TimeoutError']
        if not retry or monotonic() >= deadline:
            return first
        # An older collector may switch away before the preceding chart renders.
        # Recover one exact symbol at a time; keep every attempt and the shared
        # 90-second budget. No successful export is requested again.
        result = {**first, 'attempts': [first]}
        for field in ('instruments', 'evidence', 'errors'):
            result[field] = dict(first.get(field, {}))
        for key in retry:
            for _ in range(2):
                if monotonic() >= deadline:
                    break
                attempt = send([{'instrument': key}])
                result['attempts'].append(attempt)
                for field in ('instruments', 'evidence', 'errors'):
                    result[field].update(attempt.get(field, {}))
                state = attempt.get('instruments', {}).get(key)
                if state in ('IMPORTED', 'ALREADY_RETAINED'):
                    result['errors'].pop(key, None)
                    break
                if attempt.get('state') != 'CHECKED':
                    result['retry_state'] = attempt.get('state')
                    break
                error = attempt.get('errors', {}).get(key, {})
                if error.get('error') != 'TimeoutError' or error.get('stage') not in {'verify five minute symbol', 'verify volume'}:
                    break
        return result

    def collect_futures(self, contract_id, *, interval_minutes=None,
                        timeout_seconds=150):
        """Ask the existing browser owner; never launch another Edge session."""
        from .viewpoint_export_coord import FUTURES_IDS
        if contract_id not in FUTURES_IDS:
            return {'state': 'CONTRACT_ID_UNVERIFIED', 'contract_id': contract_id}
        interval_minutes = (futures_source_interval(contract_id)
                            if interval_minutes is None else interval_minutes)
        try:
            request_kind({'kind': 'futures', 'contract_id': contract_id,
                          'interval_minutes': interval_minutes})
        except ValueError:
            return {'state': 'FUTURES_INTERVAL_UNVERIFIED',
                    'contract_id': contract_id,
                    'interval_minutes': interval_minutes}
        queue = self.service.folder / 'viewpoint-requests'
        try:
            if not 0 <= monotonic() - float((queue / 'heartbeat').read_text()) <= 120:
                raise ValueError('collector heartbeat expired')
        except (OSError, ValueError):
            return {'state': 'COLLECTOR_UNAVAILABLE', 'contract_id': contract_id}
        request = queue / f'{uuid4().hex}.json'
        response = request.with_suffix('.result')
        rejected = self._enqueue_request(
            queue, request, {'kind': 'futures', 'contract_id': contract_id,
                             'interval_minutes': interval_minutes})
        if rejected:
            return {**rejected, 'contract_id': contract_id}
        try:
            deadline = monotonic() + timeout_seconds
            while monotonic() < deadline:
                if response.exists():
                    return json.loads(response.read_text(encoding='utf-8'))
                sleep(0.25)
            return {'state': 'COLLECTOR_TIMEOUT', 'contract_id': contract_id}
        finally:
            request.unlink(missing_ok=True)
            response.unlink(missing_ok=True)

    def collect_portfolio(self, context):
        from playwright.sync_api import Error
        from .viewpoint_portfolio import extract_portfolio_tables
        from application.portfolio_snapshot import (
            PortfolioSnapshotStore, merge_observation, portfolio_target,
        )

        store = PortfolioSnapshotStore(self.service.root / 'runtime/portfolio/snapshot.json')
        now = datetime.now(timezone.utc)

        def unavailable(reason):
            snapshot = store.record_attempt(now=now, reason=reason)
            return {'state': snapshot['connection_state'], 'reason': snapshot['reason'],
                    'last_successful_at': snapshot.get('last_successful_at')}

        pages = [page for page in context.pages
                 if urlsplit(page.url).hostname == 'viewpoint.iress.co.za']
        if len(pages) != 1:
            return unavailable('VIEWPOINT_PAGE_AMBIGUOUS' if pages else 'VIEWPOINT_PAGE_UNAVAILABLE')
        page = pages[0]
        if page.locator("input[type='password']:visible").count():
            return unavailable('AUTHENTICATION_REQUIRED')
        try:
            expected = portfolio_target(store.path)
        except ValueError:
            return unavailable('PORTFOLIO_TARGET_INVALID')
        if expected is None:
            return unavailable('PORTFOLIO_TARGET_NOT_CONFIGURED')

        tabs = page.locator('#worksheetTabs')
        original_tab = (_original_worksheet(page, tabs, self.service.folder)
                        if tabs.count() == 1 else None)
        if original_tab is None:
            return unavailable('VIEWPOINT_WORKSHEET_STATE_UNKNOWN')
        tab_id = original_tab.get_attribute('id')
        if tab_id and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*', tab_id):
            original_tab = tabs.locator(f'#{tab_id}')
        else:
            tab_name = original_tab.get_attribute('aria-label') or original_tab.inner_text().strip()
            original_tab = tabs.get_by_role('tab', name=tab_name, exact=True)
        if original_tab.count() != 1 or not original_tab.is_visible():
            return unavailable('VIEWPOINT_WORKSHEET_STATE_UNKNOWN')
        reason = 'PORTFOLIO_CONTROL_UNAVAILABLE'
        touched = False
        panel = None
        close_dialog = False
        observation = None
        try:
            for _ in range(12):
                control, is_worksheet = _portfolio_control(page, tabs)
                if control is not None:
                    break
                page.wait_for_timeout(250)
            if control is not None:
                reason = 'PORTFOLIO_PANEL_UNAVAILABLE'
                panel, is_dialog = _portfolio_panel(page, control)
                if panel is None:
                    touched = True
                    if not is_worksheet or control.get_attribute('aria-selected') != 'true':
                        _activate(control, timeout_ms=3000)
                    for _ in range(16):
                        panel, is_dialog = _portfolio_panel(page, control)
                        if panel is not None:
                            break
                        page.wait_for_timeout(250)
                    close_dialog = is_dialog
                if panel is not None:
                    reason = 'PORTFOLIO_ACCOUNT_NOT_VERIFIED'
                    changed_account = _select_portfolio_account(page, panel, expected)
                    for _ in range(24):
                        if (panel.get_attribute('aria-busy') != 'true'
                                and not panel.locator('[aria-busy="true"]:visible').count()):
                            observation = extract_portfolio_tables(
                                panel, retrieved_at=datetime.now(timezone.utc),
                                expected_portfolio_id=expected, after_account_switch=changed_account)
                            reason = observation['reason']
                            if observation['connection_state'] == 'AVAILABLE':
                                break
                        page.wait_for_timeout(250)
        except (Error, ValueError):
            reason = reason or 'PORTFOLIO_READ_FAILED'
        finally:
            try:
                if close_dialog:
                    close = _optional_unique_visible(
                        panel.get_by_role('button', name='Close', exact=True),
                        'Portfolio dialog close control')
                    if close is None:
                        raise ValueError('ViewPoint Portfolio dialog has no unique close control')
                    _activate(close, timeout_ms=3000)
                    panel.wait_for(state='hidden', timeout=3000)
            except (Error, ValueError):
                reason = 'PORTFOLIO_DIALOG_CLOSE_FAILED'
            try:
                if touched or panel is not None:
                    _restore_portfolio_worksheet(page, tabs, original_tab, self.service.folder)
            except (Error, ValueError):
                reason = 'PORTFOLIO_WORKSHEET_RESTORE_FAILED'
        if reason or not observation:
            return unavailable(reason or 'PORTFOLIO_READ_FAILED')
        merged = merge_observation(store.read(), observation, attempted_at=now)
        store.write(merged)
        return {
            'state': merged['connection_state'],
            'accounts': merged['accounts']['state'],
            'positions': merged['positions']['state'],
            'working_orders': merged['working_orders']['state'],
            'retrieved_at': merged['retrieved_at'],
            'last_successful_at': merged['last_successful_at'],
        }

    def collect_ost_portfolio(self, context):
        """Read OST through the serialized collector's existing browser context."""
        from application.portfolio_snapshot import (
            OST_SOURCE, PortfolioSnapshotStore, merge_observation, ost_portfolio_target,
        )
        from .ost_portfolio import read_open_portfolio, snapshot_observation

        root = self.service.root
        target_path = root / 'runtime/portfolio/target.json'
        store = PortfolioSnapshotStore(
            root / 'runtime/portfolio/ost-snapshot.json',
            source=OST_SOURCE, target_path=target_path,
        )
        now = datetime.now(timezone.utc)

        def unavailable(reason):
            snapshot = store.record_attempt(now=now, reason=reason)
            return {'state': snapshot['connection_state'], 'reason': snapshot['reason'],
                    'last_successful_at': snapshot.get('last_successful_at'),
                    'accounts': snapshot['accounts']['state'],
                    'positions': snapshot['positions']['state'],
                    'working_orders': snapshot['working_orders']['state']}

        try:
            expected, label_pin = ost_portfolio_target(target_path)
        except ValueError:
            return unavailable('PORTFOLIO_TARGET_INVALID')
        if expected is None:
            return unavailable('PORTFOLIO_TARGET_NOT_CONFIGURED')
        pages, reason = _portfolio_pages(context)
        if reason:
            return unavailable(reason)
        previous = store.read()
        result = read_open_portfolio(
            pages, expected_portfolio=expected,
            refresh_open=bool(previous.get('last_successful_at')),
            ost_label_sha256=label_pin)
        reason = result.get('reason')
        if not result.get('ok'):
            if result.get('menu_checks'):
                print('OST portfolio menu checks', json.dumps(result['menu_checks']), flush=True)
            return unavailable(reason if isinstance(reason, str) else 'OST_PORTFOLIO_READ_FAILED')
        try:
            observation = snapshot_observation(result)
            merged = merge_observation(
                previous, observation, attempted_at=now, source=OST_SOURCE,
            )
            store.write(merged)
        except (OSError, ValueError, TypeError, KeyError):
            return unavailable('OST_PORTFOLIO_SNAPSHOT_WRITE_FAILED')
        return {
            'state': merged['connection_state'],
            'accounts': merged['accounts']['state'],
            'positions': merged['positions']['state'],
            'working_orders': merged['working_orders']['state'],
            'retrieved_at': merged['retrieved_at'],
            'last_successful_at': merged['last_successful_at'],
            'reason': merged.get('reason'),
        }

    def _schedule_portfolio(self, queue, now_utc):
        from .intraday_store import SAST
        from application.portfolio_snapshot import (
            OST_SOURCE, PortfolioSnapshotStore, parse_instant,
        )

        status_path = queue / 'portfolio-auto-status.json'
        try:
            status = json.loads(status_path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            status = {}
        if not isinstance(status, dict):
            status = {}
        from .viewpoint_export_coord import pending_portfolio_requests
        if next(pending_portfolio_requests(queue, now_utc), None) is not None:
            return
        now = now_utc.astimezone(timezone.utc)
        local = now.astimezone(SAST)
        root = getattr(self.service, 'root', None)
        if root is None:
            return
        store = PortfolioSnapshotStore(
            root / 'runtime/portfolio/ost-snapshot.json', source=OST_SOURCE,
            target_path=root / 'runtime/portfolio/target.json',
        )
        snapshot = store.report_status(now)
        attempted = parse_instant(snapshot.get('last_attempted_at'))
        last_auto = parse_instant(status.get('last_attempted_at'))
        last_attempt = max((value for value in (attempted, last_auto) if value), default=None)
        regular_due = last_attempt is None or now - last_attempt >= timedelta(seconds=300)
        priority_due = (local.weekday() < 5 and local.hour == 7 and local.minute >= 58
                        and status.get('priority_day') != local.date().isoformat())
        close_due = (local.weekday() < 5 and local.hour >= 17
                     and status.get('close_day') != local.date().isoformat())
        if not (regular_due or priority_due or close_due):
            return
        reasons = []
        if priority_due:
            reasons.append('MORNING_REPORT')
        if close_due:
            reasons.append('MARKET_CLOSE')
        request = queue / f'{uuid4().hex}.json'
        atomic_json(request, {
            'kind': 'portfolio', 'auto': True,
            'priority_reason': '+'.join(reasons) or 'REGULAR_REFRESH',
            'scheduled_at': now.isoformat(),
        })

    @staticmethod
    def _record_auto_portfolio(queue, command, result, *, request_id=None):
        from .intraday_store import SAST
        path = queue / 'portfolio-auto-status.json'
        try:
            status = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            status = {}
        if not isinstance(status, dict):
            status = {}
        stamp = result.get('retrieved_at') or datetime.now(timezone.utc).isoformat()
        local_day = datetime.now(timezone.utc).astimezone(SAST).date().isoformat()
        status.update(last_attempted_at=stamp, last_result=result.get('state'),
                      last_reason=command.get('priority_reason'))
        status.update(last_request_id=request_id, last_error=result.get('reason'),
                      last_sections={key: result[key] for key in (
                          'accounts', 'positions', 'working_orders') if key in result})
        if 'MORNING_REPORT' in command.get('priority_reason', ''):
            status['priority_day'] = local_day
        if 'MARKET_CLOSE' in command.get('priority_reason', ''):
            status['close_day'] = local_day
        atomic_json(path, status)

    def export_futures(self, page, root, command, *, request_id, browser=None):
        """Retain a registered native futures capture in the isolated store."""
        from project_b_futures_store import ingest_verified_viewpoint_contract_capture
        from project_b_viewpoint_replay import VERIFIED_CAPTURE_CONTRACTS

        contract_id = command['contract_id']
        request_kind(command)
        interval_minutes = command['interval_minutes']
        contract = VERIFIED_CAPTURE_CONTRACTS.get(contract_id)
        target_path = self.service.folder / 'viewpoint-chart-targets.json'
        target = json.loads(target_path.read_text(encoding='utf-8'))['futures']
        store_path = _isolated_futures_store_path(
            self.service.folder, target.get('isolated_store_path'))
        if store_path is None:
            return {'state': 'ISOLATED_FUTURES_STORE_REQUIRED', 'contract_id': contract_id}
        page.set_default_timeout(2500)
        download_options = {'browser': browser} if browser is not None else {}
        name, raw, clocks = _export(
            page, contract_id, root=root, futures=True,
            interval_minutes=interval_minutes, capture_clocks=True,
            **download_options)
        # Browser-managed storage paths may be GUIDs. A meaningful suggested
        # filename must still identify the requested contract, not another tab.
        if not _futures_download_name(name, contract_id):
            raise ValueError('Futures download filename attributes another instrument')
        now = clocks['raw_read_at_utc']
        checked = validate_futures_download(
            raw, contract_id=contract_id, table_symbol=contract_id,
            acquisition_time_utc=now, interval_minutes=interval_minutes)
        evidence_dir = store_path.parent / 'source-captures'
        evidence_dir.mkdir(parents=True, exist_ok=True)
        capture = evidence_dir / f'{request_id}.csv'
        with capture.open('xb') as stream:
            stream.write(raw)
        receipt = {
            **checked, 'instrument_id': contract.instrument_id if contract else contract_id,
            'source_id': contract.source_id if contract else 'IRESS_VIEWPOINT_NATIVE_CSV_UNREVIEWED',
            'contract_id': contract_id,
            'interval_minutes': interval_minutes,
            'displayed_expiry': contract.expiry_date if contract else None,
            'request_id': request_id, 'suggested_filename': name,
            'worksheet_name': target['worksheet_name'], 'widget_id': root.get_attribute('id'),
            'recovered_into_audit_workspace_at': now,
            **clocks,
            'live_delay_status': 'UNVERIFIED',
        }
        receipt_path = Path(str(capture) + '.provenance.json')
        atomic_json(receipt_path, receipt)
        if contract is None:
            # ALMI's exact chart code is observed, but its native CSV and
            # expiry have not been reconciled. Keep the source bytes for that
            # review without assigning a guessed contract or ingesting bars.
            return {'state': 'CAPTURE_REVIEW_REQUIRED', 'contract_id': contract_id,
                    'source_sha256': checked['sha256'], 'source_rows': checked['source_rows'],
                    'latest_source_start_utc': checked['latest_source_start_utc'],
                    'latest_completed_start_utc': checked['latest_completed_start_utc'],
                    'acquired_at_utc': now, 'capture_path': str(capture), **clocks}
        result = ingest_verified_viewpoint_contract_capture(
            contract, path=capture, receipt_path=receipt_path, store_path=store_path)
        return {'state': 'ALREADY_RETAINED' if result['duplicate'] else 'INGESTED_HISTORICAL',
                'contract_id': contract_id, 'source_sha256': checked['sha256'],
                'source_rows': checked['source_rows'], 'latest_source_start_utc': checked['latest_source_start_utc'],
                'latest_completed_start_utc': checked['latest_completed_start_utc'],
                'acquired_at_utc': now, 'ingested_at_utc': result['ingested_at_utc'],
                'capture_path': str(capture), **clocks}

    def export_watches(self, page, watches, *, progress=None, checkpoint=None,
                       root=None, browser=None):
        from playwright.sync_api import Error

        from instrument_universe import eligible_watches
        watches = eligible_watches(watches)
        if not watches:
            return {'state':'EMPTY_ELIGIBLE_WATCHLIST','instruments':{}}
        page.set_default_timeout(2500)
        root = root or page
        from application.opportunities.zebra_instruments import current_mappings
        registered = current_mappings()
        instruments = dict.fromkeys(w['instrument'] for w in watches)
        instruments.update(dict.fromkeys(w.get('benchmark') for w in watches if w.get('benchmark')))
        result = {}
        errors = {}
        evidence = {}
        cache = IntradayCache(self.service.folder / 'intraday.sqlite3')
        stage = 'prepare chart'
        try:
            page.bring_to_front()
            charts = root.get_by_role('img', name=re.compile('5 minute candle chart'))
            if not charts.is_visible():
                for name in ('Search for security', 'Data Table'):
                    dialog = _scoped_dialog(page, root, name)
                    if dialog.is_visible():
                        stage = f'close {name} dialog'
                        _dismiss(dialog)
                stage = 'open periodicity menu'
                _activate(root.get_by_role('button', name='Periodicity', exact=True))
                stage = 'select 5 minute interval'
                _activate(root.get_by_role('menuitem', name='5 Min', exact=True))
                stage = 'wait for 5 minute chart'
                # A blank previous symbol (e.g. GPL) has no chart image.
                # Select each requested symbol below and enforce its exact 5m
                # chart before downloading. Never require the old one to render.
            for instrument in instruments:
                if checkpoint and not checkpoint(result, evidence, errors):
                    break
                code = registered.get(instrument)
                if not code:
                    result[instrument] = 'MAPPING_UNAVAILABLE'
                    continue
                try:
                    stage = 'export table'
                    symbol = f'{code}.JSE'
                    if progress:
                        progress('DOWNLOADING')
                    download_options = ({'browser': browser} if browser is not None
                                        else {})
                    name, raw = (_export(page, symbol, **download_options)
                                 if root is page else
                                 _export(page, symbol, root=root,
                                         **download_options))
                    if progress:
                        progress('IMPORTING')
                    stage = 'parse CSV'
                    now = datetime.now(timezone.utc)
                    records = viewpoint_table_csv(raw, instrument, symbol, now, file_name=name,
                                                 accept_operator_conventions=True)
                    digest = sha256(raw).hexdigest()
                    stage = 'retain evidence'
                    old = [row for row in cache.read(instrument)
                           if row.get('source_raw_sha256') == digest and row.get('bar_end')]
                    retained = {(row['bar_end'], row['provisional']) for row in old}
                    new_rows = [row for row in records
                                if (row['bar_end'], row['provisional']) not in retained
                                and (row['bar_end'], False) not in retained]
                    if new_rows:
                        cache.put_batch(new_rows, raw, evidence=True)
                    result[instrument] = 'IMPORTED' if new_rows else 'ALREADY_RETAINED'
                    evidence[instrument] = {'file_name': name, 'sha256': digest,
                                            'records': len(records),
                                            'checked_at': now.isoformat(),
                                            'received_at': now.isoformat() if new_rows else max(row['received_at'] for row in old),
                                            'latest_bar_end': max(row['bar_end'] for row in records)}
                except (Error, OSError, ValueError, sqlite3.Error) as exc:
                    errors[instrument] = exc.detail if isinstance(exc, ExportFailure) else _failure(exc, stage)
                    print(f'ViewPoint export failed for {instrument}: {json.dumps(errors[instrument])}', flush=True)
                    result[instrument] = 'EXPORT_UNAVAILABLE'
                if checkpoint and not checkpoint(result, evidence, errors):
                    break
        except (Error, OSError) as exc:
            detail = _failure(exc, stage)
            print(f'ViewPoint chart setup failed: {json.dumps(detail)}', flush=True)
            return {'state': 'BROWSER_UNAVAILABLE', 'instruments': result, 'error': detail}
        return {'state': 'CHECKED', 'instruments': result, 'errors': errors, 'evidence': evidence}

    def _schedule_futures(self, queue, now_utc):
        """Enqueue one futures export at a time on its configured cadence.

        The existing browser owner processes these in its fair request queue;
        ALSI is attempted first when both contracts are configured. A second
        contract waits for the first contract's current slot to complete or
        exhaust its bounded retries. This method never opens another browser
        or touches the equity widget.
        """
        manifest = self.service.folder / 'viewpoint-chart-targets.json'
        if not manifest.is_file():
            return
        target = json.loads(manifest.read_text(encoding='utf-8')).get('futures', {})
        contracts = target.get('auto_futures_contracts', [])
        if not isinstance(contracts, list) or not contracts or any(
                item not in FUTURES_IDS for item in contracts) or len(set(contracts)) != len(contracts):
            return
        if _isolated_futures_store_path(
                self.service.folder, target.get('isolated_store_path')) is None:
            return
        status_path = queue / 'futures-auto-status.json'
        try:
            status = json.loads(status_path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            status = {}
        pending = set()
        for path in queue.glob('*.json'):
            if not re.fullmatch(r'[0-9a-f]{32}', path.stem):
                continue
            try:
                command = json.loads(path.read_text(encoding='utf-8'))
            except (OSError, ValueError):
                continue
            if command.get('kind') == 'futures':
                pending.add(command.get('contract_id'))
        if pending:
            return
        configured = set(contracts)
        for contract_id in AUTO_FUTURES_ORDER:
            if contract_id not in configured:
                continue
            slot = automatic_futures_slot(now_utc, contract_id)
            if slot is None:
                continue
            previous = status.get('contracts', {}).get(contract_id, {})
            if previous.get('last_slot') == slot:
                if previous.get('state') in {'INGESTED_HISTORICAL', 'ALREADY_RETAINED',
                                             'CAPTURE_REVIEW_REQUIRED'}:
                    continue
                if previous.get('attempts_for_slot', 1) >= 3:
                    continue
                checked = previous.get('checked_at_utc')
                if checked and (now_utc - datetime.fromisoformat(checked)).total_seconds() < 300:
                    return
            request = queue / f'{uuid4().hex}.json'
            interval_minutes = futures_source_interval(contract_id)
            atomic_json(request, {'kind': 'futures', 'contract_id': contract_id,
                                  'interval_minutes': interval_minutes,
                                  'acquisition_cadence_minutes': futures_acquisition_cadence(contract_id),
                                  'auto': True,
                                  'auto_slot': slot})
            return

    @staticmethod
    def _record_auto_futures(queue, command, result, request):
        path = queue / 'futures-auto-status.json'
        try:
            status = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            status = {}
        contracts = status.setdefault('contracts', {})
        current = contracts.get(command['contract_id'], {})
        entry = {
            'last_slot': command['auto_slot'],
            'request_id': request.stem,
            'checked_at_utc': datetime.now(timezone.utc).isoformat(),
            'interval_minutes': command['interval_minutes'],
            'acquisition_cadence_minutes': command.get(
                'acquisition_cadence_minutes',
                futures_acquisition_cadence(command['contract_id'])),
            **{key: result[key] for key in (
                'state', 'source_sha256', 'latest_source_start_utc',
                'latest_completed_start_utc',
                'acquired_at_utc', 'ingested_at_utc', 'capture_path',
                'download_event_observed_at_utc', 'download_completed_at_utc',
                'raw_read_at_utc', 'export_action_started_at_utc',
                'export_to_download_event_seconds',
                'download_event_to_file_complete_seconds', 'request_started_at_utc',
                'request_finished_at_utc', 'duration_seconds') if key in result},
            'error': result.get('error'),
        }
        history = (current.get('history') or [])[-29:] + [
            {key: entry[key] for key in ('last_slot', 'state',
                'latest_completed_start_utc', 'source_sha256', 'interval_minutes',
                'checked_at_utc', 'duration_seconds')
             if key in entry}]
        entry['history'] = history
        entry['attempts_for_slot'] = sum(
            item.get('last_slot') == command['auto_slot'] for item in history)
        completed = []
        for item in reversed(history):
            if item.get('state') not in {'INGESTED_HISTORICAL', 'ALREADY_RETAINED',
                                         'CAPTURE_REVIEW_REQUIRED'}:
                continue
            stamp = item.get('latest_completed_start_utc')
            if stamp and stamp not in completed:
                completed.append(stamp)
        source_step_seconds = int(command.get('interval_minutes', 5)) * 60
        sequence = 0
        for stamp in completed:
            if sequence and (datetime.fromisoformat(completed[sequence - 1])
                             - datetime.fromisoformat(stamp)).total_seconds() != source_step_seconds:
                break
            sequence += 1
        entry['consecutive_completed_bars_observed'] = sequence
        entry['source_delay_classification'] = 'UNVERIFIED'
        contracts[command['contract_id']] = entry
        atomic_json(path, status)

    def serve(self, context, *, attached_page=None, browser=None, connection=None,
              on_ost_only=None, on_chart=None, on_wait=None):
        from playwright.sync_api import Error
        queue = self.service.folder / 'viewpoint-requests'
        queue.mkdir(parents=True, exist_ok=True)
        heartbeat = queue / 'heartbeat'
        previous_kind = None
        csv_verified = None
        def owner_available():
            return attached_page is None or _attached_broker_page_is_verified(context, attached_page)

        try:
            while context.pages or attached_page is not None:
                if not owner_available():
                    heartbeat.unlink(missing_ok=True)
                    if browser is None:
                        return 'ATTACHED_BROKER_CONTEXT_LOST'
                    # An OST redirect or chart reload can temporarily remove all
                    # verified pages. Never wait while holding a queue/export lock.
                    replacement, reason = _wait_for_broker_page(
                        browser, original=context, on_wait=on_wait,
                        timeout_seconds=edge_wait_seconds(datetime.now(timezone.utc)))
                    if replacement is None:
                        return ('AUTHENTICATION_PENDING_WINDOW_ENDED'
                                if reason == 'AUTHENTICATION_REQUIRED'
                                else 'ATTACHED_BROKER_CONTEXT_LOST')
                    attached_page = replacement
                    callback = on_ost_only if _existing_ost_shell(replacement) else on_chart
                    if callback:
                        callback()
                heartbeat.write_text(str(monotonic()), encoding='utf-8')
                try:
                    with request_admission_lock(self.service.folder):
                        if not owner_available():
                            continue
                        maintenance = read_maintenance_marker(self.service.folder)
                        maintenance_requested = bool(
                            maintenance and maintenance.get('phase') == 'REQUESTED')
                        if not maintenance_requested:
                            try:
                                self._schedule_futures(queue, datetime.now(timezone.utc))
                            except (OSError, ValueError) as exc:
                                detail = (str(exc) if isinstance(exc, ValueError)
                                          and str(exc) == 'ISOLATED_FUTURES_STORE_REQUIRED'
                                          else type(exc).__name__)
                                print('Automatic futures scheduling failed',
                                      type(exc).__name__, detail, flush=True)
                            try:
                                self._schedule_portfolio(queue, datetime.now(timezone.utc))
                            except (OSError, ValueError) as exc:
                                print('Portfolio scheduling failed',
                                      type(exc).__name__, flush=True)
                except (OSError, ValueError, TimeoutError) as exc:
                    print('Collector request admission unavailable',
                          type(exc).__name__, flush=True)
                pending = next_request(queue, previous_kind,
                                       prefer_initial_portfolio=browser is not None and previous_kind is None)
                if pending is None:
                    try:
                        with request_admission_lock(self.service.folder):
                            maintenance = read_maintenance_marker(self.service.folder)
                            if maintenance and maintenance.get('phase') == 'REQUESTED':
                                maintenance.update(
                                    state='RELEASED',
                                    released_at_utc=datetime.now(timezone.utc).isoformat(),
                                )
                                write_maintenance_marker(self.service.folder, maintenance)
                                return 'MAINTENANCE_REQUESTED'
                    except (OSError, ValueError, TimeoutError) as exc:
                        print('Collector maintenance marker is unavailable',
                              type(exc).__name__, flush=True)
                if pending:
                    request, command, kind = pending
                    previous_kind = kind
                    response = request.with_suffix('.result')
                    request_start = monotonic()
                    request_started_at_utc = datetime.now(timezone.utc).isoformat()
                    def checkpoint(states, evidence, errors):
                        heartbeat.write_text(str(monotonic()), encoding='utf-8')
                        if not request.exists():
                            return False
                        partial = request.with_suffix('.partial')
                        atomic_json(partial, dict(instruments=states, evidence=evidence, errors=errors))
                        if not request.exists():
                            partial.unlink(missing_ok=True)
                            return False
                        return True

                    stage = 'acquire export lock'
                    try:
                        with export_lock(queue / 'viewpoint-export.lock', timeout_seconds=5):
                            if not owner_available():
                                continue
                            csv_block = None
                            if browser is not None and kind != 'portfolio':
                                charts = _viewpoint_pages(context)
                                if len(charts) != 1 or not _attached_broker_page_is_verified(context, charts[0]):
                                    csv_block = 'VIEWPOINT_PANEL_NOT_VERIFIED'
                                else:
                                    if csv_verified is None:
                                        # Attempt once per attachment. A failed download cannot prevent a DOM read.
                                        try:
                                            _verify_attached_csv_downloads(context, browser, self.service.folder, connection)
                                        except (Error, OSError, ValueError, RuntimeError) as exc:
                                            csv_verified = False
                                            print('Attached Edge CSV verification failed', type(exc).__name__, flush=True)
                                        else:
                                            csv_verified = True
                                    if not csv_verified:
                                        csv_block = 'CDP_DOWNLOAD_CANARY_REQUIRED'
                            if csv_block:
                                result = {'state': csv_block, 'reason': csv_block}
                                if kind == 'futures':
                                    result['contract_id'] = command['contract_id']
                                else:
                                    result['instruments'] = {}
                            elif kind == 'futures':
                                stage = 'select pinned futures chart'
                                pinned, result = _futures_target(
                                    context, self.service.folder, command)
                                if result is None:
                                    stage = 'export futures table'
                                    result = self.export_futures(
                                        *pinned, command, request_id=request.stem,
                                        **({'browser': browser} if browser is not None
                                           else {}))
                            elif kind == 'portfolio':
                                stage = 'read standalone OST portfolio'
                                result = self.collect_ost_portfolio(context)
                            else:
                                stage = 'select pinned equity chart'
                                pinned = _pinned_chart(context, self.service.folder, kind)
                                chart, root = pinned if pinned else (_viewpoint_chart(context), None)
                                watches = command['watches']
                                if chart and command.get('lab_session'):
                                    progress = request.with_name(f'{request.stem}-lab.progress')
                                    result = self.export_watches(
                                        chart, watches, root=root,
                                        **({'browser': browser} if browser is not None
                                           else {}),
                                        progress=lambda state: atomic_json(progress, {'state': state}))
                                else:
                                    result = (self.export_watches(chart, watches, root=root,
                                              checkpoint=checkpoint,
                                              **({'browser': browser}
                                                 if browser is not None else {})) if chart else
                                              {'state': 'OST_SIGN_IN_OR_CHART_SETUP_REQUIRED', 'instruments': {}})
                    except (Error, OSError, sqlite3.Error, ValueError, TimeoutError, KeyError, TypeError) as exc:
                        # A single failed request must not tear down the browser.
                        partial = request.with_suffix('.partial')
                        try:
                            partial_result = (json.loads(partial.read_text(encoding='utf-8'))
                                              if partial.exists() else {})
                        except (OSError, ValueError):
                            partial_result = {}
                        result = partial_result if isinstance(partial_result, dict) else {}
                        result.update(state='REQUEST_UNAVAILABLE', error=(
                            exc.detail if isinstance(exc, ExportFailure)
                            else _failure(exc, stage)))
                        if kind == 'portfolio':
                            from application.portfolio_snapshot import (
                                OST_SOURCE, PortfolioSnapshotStore,
                            )
                            snapshot = PortfolioSnapshotStore(
                                self.service.root / 'runtime/portfolio/ost-snapshot.json',
                                source=OST_SOURCE,
                                target_path=self.service.root / 'runtime/portfolio/target.json',
                            ).record_attempt(reason='PORTFOLIO_READ_FAILED')
                            result = {'state': snapshot['connection_state'],
                                      'reason': snapshot['reason']}
                        print('Collector request failed',
                              json.dumps(result.get('error', result.get('reason'))), flush=True)
                    result['request_started_at_utc'] = request_started_at_utc
                    result['request_finished_at_utc'] = datetime.now(timezone.utc).isoformat()
                    result['duration_seconds'] = round(monotonic() - request_start, 3)
                    if request.exists():
                        if command.get('auto'):
                            try:
                                if kind == 'portfolio':
                                    self._record_auto_portfolio(
                                        queue, command, result, request_id=request.stem)
                                else:
                                    self._record_auto_futures(queue, command, result, request)
                                request.unlink(missing_ok=True)
                                request.with_suffix('.partial').unlink(missing_ok=True)
                            except (OSError, ValueError) as exc:
                                print('Automatic portfolio receipt failed'
                                      if kind == 'portfolio'
                                      else 'Automatic futures receipt failed',
                                      type(exc).__name__, flush=True)
                        else:
                            atomic_json(response, result)
                pages = context.pages
                if pages:
                    try:
                        pages[0].wait_for_timeout(500)
                    except Error:
                        if pages[0] in context.pages:
                            raise
        finally:
            heartbeat.unlink(missing_ok=True)


def _record_collector_lifecycle(folder, *, state, stage, started_at_utc,
                                broker_authentication_state, exit_code=None,
                               error_type=None, exit_reason=None, edge_deadline=None):
    atomic_json(folder / 'viewpoint-collector-lifecycle.json', {
        'schema': 'viewpoint-collector-lifecycle-v1',
        'state': state,
        'stage': stage,
        'started_at_utc': started_at_utc,
        'recorded_at_utc': datetime.now(timezone.utc).isoformat(),
        **({'edge_attach_deadline_utc': edge_deadline.isoformat()} if edge_deadline else {}),
        'process_id': getpid(),
        'broker_authentication_state': broker_authentication_state,
        'exit_code': exit_code,
        'error_type': error_type,
        'exit_reason': exit_reason,
    })


def _safe_browser_page_host(page):
    try:
        url = urlsplit(page.url)
        host = url.hostname if url.scheme == 'https' else None
    except Exception:
        return 'UNKNOWN'
    if (host == 'viewpoint.iress.co.za'
            or host == 'standardbank.co.za'
            or isinstance(host, str) and host.endswith('.standardbank.co.za')):
        return host
    return 'OTHER' if url.scheme else 'UNKNOWN'


def _is_standardbank_host(host):
    return (isinstance(host, str)
            and (host == 'standardbank.co.za'
                 or host.endswith('.standardbank.co.za')))


def _visible_broker_auth_form(page):
    """Only call authentication required for a visible form on a broker host."""
    host = _safe_browser_page_host(page)
    if host != 'viewpoint.iress.co.za' and not _is_standardbank_host(host):
        return False
    try:
        if page.locator("input[type='password']:visible").count() > 0:
            return True
        for frame in getattr(page, 'frames', ()):
            frame_host = _safe_browser_page_host(frame)
            if (frame_host == 'viewpoint.iress.co.za' or _is_standardbank_host(frame_host)):
                if frame.locator("input[type='password']:visible").count() > 0:
                    return True
    except Exception:
        return False
    return False


def _visible_viewpoint_panel(page):
    """Require the actual ViewPoint worksheet panel, not a hidden shell node."""
    if _safe_browser_page_host(page) != 'viewpoint.iress.co.za':
        return False
    try:
        tabs = page.locator('#worksheetTabs')
        return tabs.count() == 1 and tabs.is_visible()
    except Exception:
        return False


def _record_startup_diagnostic(folder, *, stage, failure_class, page_host,
                               authentication_form_visible, worksheet_visible):
    """Write safe startup evidence without URL paths, page text or credentials."""
    atomic_json(Path(folder) / 'viewpoint-startup-diagnostic.json', {
        'schema': 'viewpoint-startup-diagnostic-v1',
        'recorded_at_utc': datetime.now(timezone.utc).isoformat(),
        'process_id': getpid(),
        'stage': stage,
        'failure_class': failure_class,
        'page_host': page_host,
        'authentication_form_visible': bool(authentication_form_visible),
        'worksheet_visible': bool(worksheet_visible),
    })


def _record_browser_event(folder, *, event, stage, page_host='UNKNOWN',
                          cleanup_started=False):
    if event not in {'PAGE_CLOSED', 'PAGE_CRASHED', 'CONTEXT_CLOSED'}:
        return False
    record = {
        'schema': 'viewpoint-browser-event-v1',
        'recorded_at_utc': datetime.now(timezone.utc).isoformat(),
        'process_id': getpid(),
        'event': event,
        'stage': stage,
        'page_host': page_host,
        'cleanup_started': bool(cleanup_started),
    }
    path = Path(folder) / 'viewpoint-browser-events.jsonl'
    try:
        with path.open('a', encoding='utf-8') as handle:
            handle.write(json.dumps(record, sort_keys=True, allow_nan=False) + '\n')
    except OSError:
        return False
    return True


def _close_owned_browser_context(context, *, attached_to_existing_browser,
                                 pending_error=False):
    """Close only a context launched by this collector, never the user's Edge."""
    if attached_to_existing_browser:
        return
    from playwright.sync_api import Error
    try:
        context.close()
    except Error:
        # A context already closed by Edge must not mask the original page error.
        if not pending_error:
            raise


def setup():
    from playwright.sync_api import Error, sync_playwright
    from .service import RadarService

    stage = 'open or attach to the existing Edge profile'
    collector = ViewPointCollector(RadarService())
    started_at_utc = datetime.now(timezone.utc).isoformat()
    broker_authentication_state = 'UNVERIFIED'
    exit_code = 1
    error_type = None
    exit_reason = 'SETUP_INCOMPLETE'
    owner_lock_acquired = False
    try:
        with process_lock(collector.service.folder / 'viewpoint-collector.lock'):
            owner_lock_acquired = True
            try:
                _record_collector_lifecycle(
                    collector.service.folder, state='STARTING', stage=stage,
                    started_at_utc=started_at_utc,
                    broker_authentication_state=broker_authentication_state,
                )
                with sync_playwright() as playwright:
                    def record_wait(reason):
                        # Keep the active service stage for loss diagnosis after the wait.
                        _record_collector_lifecycle(
                            collector.service.folder, state=reason,
                            stage='waiting for the existing Edge broker tab',
                            started_at_utc=started_at_utc,
                            broker_authentication_state=(
                                'AUTHENTICATION_REQUIRED' if reason == 'AUTHENTICATION_REQUIRED'
                                else 'UNVERIFIED'))

                    connection = load_edge_connection_config(collector.service.folder)
                    attached_to_existing_browser = connection is not None
                    if connection is not None or environ.get('JSE_VIEWPOINT_ATTACH_EXISTING_ONLY') == '1':
                        stage = 'attach to the configured Edge profile'

                        def record_connection_window(deadline):
                            _record_collector_lifecycle(
                                collector.service.folder, state='STARTING', stage=stage,
                                started_at_utc=started_at_utc, edge_deadline=deadline,
                                broker_authentication_state=broker_authentication_state)

                        if connection is None:
                            raise BrowserConnectionError('CDP_ENDPOINT_UNAVAILABLE')
                        edge_browser, context = _attach_existing_edge(
                            playwright, connection, on_wait=record_wait,
                            on_connect=record_connection_window)
                    else:
                        stage = 'open dedicated browser profile'
                        context = playwright.chromium.launch_persistent_context(
                            str(collector.profile), channel='msedge', headless=False,
                            chromium_sandbox=True)
                    cleanup_state = {'started': False}

                    def record_page_event(event, page):
                        _record_browser_event(
                            collector.service.folder, event=event, stage=stage,
                            page_host=_safe_browser_page_host(page),
                            cleanup_started=cleanup_state['started'])

                    def observe_page(page):
                        page.on('close', lambda *_: record_page_event('PAGE_CLOSED', page))
                        page.on('crash', lambda *_: record_page_event('PAGE_CRASHED', page))

                    context.on('page', observe_page)
                    context.on('close', lambda *_: _record_browser_event(
                        collector.service.folder, event='CONTEXT_CLOSED', stage=stage,
                        cleanup_started=cleanup_state['started']))
                    for existing_page in context.pages:
                        observe_page(existing_page)

                    def record_chart_session():
                        nonlocal stage, broker_authentication_state
                        stage = 'serve existing ViewPoint chart requests'
                        broker_authentication_state = 'VIEWPOINT_PANEL_VERIFIED_AT_STARTUP'
                        _record_collector_lifecycle(
                            collector.service.folder, state='PANEL_VERIFIED', stage=stage,
                            started_at_utc=started_at_utc,
                            broker_authentication_state=broker_authentication_state)

                    def record_ost_session():
                        nonlocal stage, broker_authentication_state
                        stage = 'serve existing OST portfolio requests'
                        broker_authentication_state = 'OST_SESSION_VERIFIED_AT_STARTUP'
                        _record_collector_lifecycle(
                            collector.service.folder, state='OST_SESSION_VERIFIED', stage=stage,
                            started_at_utc=started_at_utc,
                            broker_authentication_state=broker_authentication_state)

                    def record_attached_authentication(page):
                        nonlocal stage, broker_authentication_state
                        stage = 'waiting for normal OST authentication in existing Edge'
                        broker_authentication_state = 'AUTHENTICATION_REQUIRED'
                        _record_startup_diagnostic(
                            collector.service.folder, stage=stage,
                            failure_class='AUTHENTICATION_FORM_VISIBLE',
                            page_host=_safe_browser_page_host(page),
                            authentication_form_visible=True, worksheet_visible=False)
                        _record_collector_lifecycle(
                            collector.service.folder, state='AUTHENTICATION_REQUIRED',
                            stage=stage, started_at_utc=started_at_utc,
                            broker_authentication_state=broker_authentication_state)

                    def serve_verified_viewpoint(verified_page):
                        nonlocal broker_authentication_state, error_type
                        result = collector.serve(
                            context,
                            attached_page=(verified_page
                                           if attached_to_existing_browser else None),
                            browser=(edge_browser if attached_to_existing_browser
                                     else None),
                            connection=connection,
                            on_ost_only=record_ost_session,
                            on_chart=record_chart_session,
                            on_wait=record_wait,
                        )
                        if (attached_to_existing_browser
                                and result == 'ATTACHED_BROKER_CONTEXT_LOST'):
                            broker_authentication_state = 'BROWSER_CONTEXT_UNAVAILABLE'
                            error_type = result
                        if result == 'AUTHENTICATION_PENDING_WINDOW_ENDED':
                            broker_authentication_state = 'AUTHENTICATION_REQUIRED'
                            error_type = result
                        return result

                    try:
                        maintenance = read_maintenance_marker(collector.service.folder)
                        maintenance_restart = bool(
                            maintenance and maintenance.get('phase') == 'RESTARTING')
                        if attached_to_existing_browser:
                            stage = 'identify existing OST or ViewPoint session'
                            _wait_for_attached_session(
                                context, on_authentication_required=record_attached_authentication,
                                timeout_seconds=edge_wait_seconds(datetime.now(timezone.utc)))
                        existing = _viewpoint_pages(context)
                        if len(existing) > 1:
                            print('Multiple ViewPoint tabs found; collector target is ambiguous.', flush=True)
                            exit_reason = 'AMBIGUOUS_VIEWPOINT_TABS'
                            return 1
                        if (existing and _visible_viewpoint_panel(existing[0])
                                and not _visible_broker_auth_form(existing[0])):
                            print('Existing ViewPoint tab found. Reusing the signed-in browser context.', flush=True)
                            error_type = None
                            broker_authentication_state = 'VIEWPOINT_PANEL_VERIFIED_AT_STARTUP'
                            if maintenance_restart:
                                maintenance.update(
                                    phase='COMPLETED',
                                    state='PANEL_VERIFIED',
                                    completed_at_utc=datetime.now(timezone.utc).isoformat(),
                                )
                                write_maintenance_marker(collector.service.folder, maintenance)
                            _record_collector_lifecycle(
                                collector.service.folder, state='PANEL_VERIFIED',
                                stage='serve existing ViewPoint chart requests',
                                started_at_utc=started_at_utc,
                                broker_authentication_state=broker_authentication_state,
                            )
                            stage = 'serve existing ViewPoint chart requests'
                            result = serve_verified_viewpoint(existing[0])
                            if result in {'ATTACHED_BROKER_CONTEXT_LOST', 'AUTHENTICATION_PENDING_WINDOW_ENDED'}:
                                exit_reason = result
                                return 1
                            exit_code = 0
                            exit_reason = (result if result == 'MAINTENANCE_REQUESTED'
                                           else 'COLLECTOR_STOPPED_CLEANLY')
                            return 0
                        if attached_to_existing_browser:
                            from .ost_portfolio import ost_page
                            ost_pages = [page for page in context.pages if ost_page(page)]
                            if len(ost_pages) == 1 and _existing_ost_shell(ost_pages[0]):
                                record_ost_session()
                                if maintenance_restart:
                                    maintenance.update(
                                        phase='COMPLETED', state='OST_SESSION_VERIFIED',
                                        completed_at_utc=datetime.now(timezone.utc).isoformat())
                                    write_maintenance_marker(collector.service.folder, maintenance)
                                result = serve_verified_viewpoint(ost_pages[0])
                                if result in {'ATTACHED_BROKER_CONTEXT_LOST', 'AUTHENTICATION_PENDING_WINDOW_ENDED'}:
                                    exit_reason = result
                                    return 1
                                exit_code = 0
                                exit_reason = result or 'COLLECTOR_STOPPED_CLEANLY'
                                return 0
                            # Attach mode observes existing pages. The dedicated-profile
                            # recovery below can activate the launcher and is inapplicable.
                            auth_page = next((p for p in existing + ost_pages if _visible_broker_auth_form(p)), None)
                            auth_visible = auth_page is not None
                            page = auth_page or next(iter(existing + ost_pages), None)
                            stage = 'identify existing OST or ViewPoint session'
                            exit_reason = 'VIEWPOINT_PANEL_NOT_VERIFIED'
                            if auth_visible:
                                broker_authentication_state = 'AUTHENTICATION_REQUIRED'
                                error_type = 'ViewPointLaunchNotObserved'
                            else:
                                broker_authentication_state = 'UNVERIFIED'
                            _record_startup_diagnostic(
                                collector.service.folder, stage=stage,
                                failure_class=('AUTHENTICATION_FORM_VISIBLE' if auth_visible
                                               else 'WORKSHEET_NOT_DISCOVERED'),
                                page_host=_safe_browser_page_host(page),
                                authentication_form_visible=auth_visible, worksheet_visible=False)
                            return 1
                        else:
                            ost_pages = [page for page in context.pages
                                         if _is_standardbank_host(
                                             _safe_browser_page_host(page))]
                        if not existing and len(ost_pages) > 1:
                            print('Multiple Standard Bank tabs found; OST launcher is ambiguous.', flush=True)
                            exit_reason = 'AMBIGUOUS_OST_TABS'
                            return 1
                        retained = existing or ost_pages
                        page = (retained[0] if retained else next(
                            (page for page in context.pages if page.url == 'about:blank'), None))
                        if page is None:
                            if attached_to_existing_browser:
                                raise BrowserConnectionError('CDP_BROKER_TAB_NOT_FOUND')
                            page = context.new_page()
                        stage = 'restore ViewPoint session'
                        launch_state = {'activated': False}
                        page, verified, restore_error_class, restore_error_type = (
                            _restore_viewpoint_session(context, page, launch_state=launch_state)
                        )
                        if verified:
                            print('ViewPoint session restored from the existing Edge profile.', flush=True)
                            broker_authentication_state = 'VIEWPOINT_PANEL_VERIFIED_AT_STARTUP'
                            if maintenance_restart:
                                maintenance.update(
                                    phase='COMPLETED', state='PANEL_VERIFIED',
                                    completed_at_utc=datetime.now(timezone.utc).isoformat(),
                                )
                                write_maintenance_marker(collector.service.folder, maintenance)
                            stage = 'serve restored ViewPoint chart requests'
                            _record_collector_lifecycle(
                                collector.service.folder, state='PANEL_VERIFIED', stage=stage,
                                started_at_utc=started_at_utc,
                                broker_authentication_state=broker_authentication_state,
                            )
                            result = serve_verified_viewpoint(page)
                            exit_code = 0
                            exit_reason = (result if result in {
                                'MAINTENANCE_REQUESTED', 'ATTACHED_BROKER_CONTEXT_LOST'}
                                           else 'COLLECTOR_STOPPED_CLEANLY')
                            return 0
                        error_type = restore_error_type
                        auth_form_visible = _visible_broker_auth_form(page)
                        _record_startup_diagnostic(
                            collector.service.folder, stage=stage,
                            failure_class=('AUTHENTICATION_FORM_VISIBLE' if auth_form_visible
                                           else restore_error_class),
                            page_host=_safe_browser_page_host(page),
                            authentication_form_visible=auth_form_visible,
                            worksheet_visible=_visible_viewpoint_panel(page),
                        )
                        if maintenance_restart:
                            if auth_form_visible:
                                broker_authentication_state = 'AUTHENTICATION_REQUIRED'
                                exit_reason = 'AUTHENTICATION_PENDING_WINDOW_ENDED'
                                stage = 'waiting for normal OST authentication'
                                maintenance.update(
                                    phase='AUTHENTICATION_REQUIRED',
                                    state='OWNER_SIGN_IN_PENDING',
                                    failure_stage='restore ViewPoint session',
                                    failure_class='AUTHENTICATION_FORM_VISIBLE',
                                    failed_at_utc=datetime.now(timezone.utc).isoformat(),
                                )
                                write_maintenance_marker(collector.service.folder, maintenance)
                                _record_collector_lifecycle(
                                    collector.service.folder,
                                    state='AUTHENTICATION_REQUIRED', stage=stage,
                                    started_at_utc=started_at_utc,
                                    broker_authentication_state=broker_authentication_state,
                                )
                                sign_in_location = (
                                    'the existing Edge tab; the collector will not open another browser.'
                                    if attached_to_existing_browser
                                    else 'the collector-owned Edge window if normal sign-in is required.')
                                print(
                                    'The normal OST sign-in form is visible. Complete the usual sign-in in '
                                    + sign_in_location,
                                    flush=True,
                                )
                                chart = _wait_for_ost_launch(
                                    context, page, timeout_seconds=1800,
                                    launch_state=launch_state)
                                if chart:
                                    error_type = None
                                    broker_authentication_state = 'VIEWPOINT_PANEL_VERIFIED_AT_STARTUP'
                                    maintenance.update(
                                        phase='COMPLETED', state='PANEL_VERIFIED',
                                        completed_at_utc=datetime.now(timezone.utc).isoformat(),
                                    )
                                    write_maintenance_marker(collector.service.folder, maintenance)
                                    _record_collector_lifecycle(
                                        collector.service.folder, state='PANEL_VERIFIED',
                                        stage='serve restored ViewPoint chart requests',
                                        started_at_utc=started_at_utc,
                                        broker_authentication_state=broker_authentication_state,
                                    )
                                    stage = 'serve restored ViewPoint chart requests'
                                    result = serve_verified_viewpoint(chart)
                                    exit_code = 0
                                    exit_reason = (result if result in {
                                        'MAINTENANCE_REQUESTED',
                                        'ATTACHED_BROKER_CONTEXT_LOST'}
                                                   else 'COLLECTOR_STOPPED_CLEANLY')
                                    return 0
                            else:
                                exit_reason = 'VIEWPOINT_PANEL_NOT_VERIFIED'
                                maintenance.update(
                                    phase='START_FAILED',
                                    state='VIEWPOINT_PANEL_NOT_VERIFIED',
                                    failure_stage='restore ViewPoint session',
                                    failure_class=restore_error_class,
                                    failure_error_type=restore_error_type,
                                    failed_at_utc=datetime.now(timezone.utc).isoformat(),
                                )
                                write_maintenance_marker(collector.service.folder, maintenance)
                            return 1
                        stage = 'OST launch'
                        page_host = _safe_browser_page_host(page)
                        if (not _is_standardbank_host(page_host)
                                and page_host != 'viewpoint.iress.co.za'):
                            exit_reason = 'VIEWPOINT_PANEL_NOT_VERIFIED'
                            return 1
                        authentication_state = (
                            'AUTHENTICATION_REQUIRED' if auth_form_visible
                            else 'AUTHENTICATION_PENDING')
                        broker_authentication_state = authentication_state
                        stage = 'waiting for normal OST authentication'
                        _record_collector_lifecycle(
                            collector.service.folder,
                            state=authentication_state,
                            stage=stage,
                            started_at_utc=started_at_utc,
                            broker_authentication_state=broker_authentication_state,
                        )
                        if auth_form_visible:
                            sign_in_location = (
                                'the existing Edge tab; no second browser will be opened.'
                                if attached_to_existing_browser
                                else 'the collector-owned Edge window.')
                            print('The normal broker sign-in form is visible. Use '
                                  + sign_in_location, flush=True)
                        else:
                            waiting_location = (
                                'the existing Edge tab.' if attached_to_existing_browser
                                else 'the collector-owned Edge window.')
                            print('Waiting for the ViewPoint worksheet in '
                                  + waiting_location, flush=True)
                        chart = _wait_for_ost_launch(
                            context, page, timeout_seconds=1800,
                            launch_state=launch_state)
                        if chart:
                            print(
                                'ViewPoint chart verified. Leave the Edge tab and collector '
                                'available for Radar.', flush=True)
                            error_type = None
                            broker_authentication_state = 'VIEWPOINT_PANEL_VERIFIED_AT_STARTUP'
                            _record_collector_lifecycle(
                                collector.service.folder, state='PANEL_VERIFIED',
                                stage='serve chart requests',
                                started_at_utc=started_at_utc,
                                broker_authentication_state=broker_authentication_state,
                            )
                            stage = 'serve chart requests'
                            result = serve_verified_viewpoint(chart)
                            exit_code = 0
                            exit_reason = (result if result in {
                                'MAINTENANCE_REQUESTED', 'ATTACHED_BROKER_CONTEXT_LOST'}
                                           else 'COLLECTOR_STOPPED_CLEANLY')
                            return 0
                        print('No ViewPoint chart appeared. Run setup again to retry.')
                        exit_reason = 'VIEWPOINT_PANEL_NOT_VERIFIED'
                        return 1
                    finally:
                        pending_error = sys.exc_info()[0] is not None
                        cleanup_state['started'] = True
                        _close_owned_browser_context(
                            context,
                            attached_to_existing_browser=attached_to_existing_browser,
                            pending_error=pending_error,
                        )
            except BrowserConnectionError as exc:
                error_type = type(exc).__name__
                exit_reason = exc.state
                if exc.state == 'CDP_ATTACH_TIMEOUT':
                    error_type = exc.state
                    exit_reason = 'COLLECTOR_ERROR'
                    _record_startup_diagnostic(
                        collector.service.folder, stage=stage, failure_class=exc.state,
                        page_host='UNKNOWN', authentication_form_visible=False,
                        worksheet_visible=False)
                broker_authentication_state = 'UNVERIFIED'
                print('Collector did not attach to the configured Edge profile:',
                      exc.state, flush=True)
                return 1
            except (Error, OSError) as exc:
                error_type = type(exc).__name__
                exit_reason = 'COLLECTOR_ERROR'
                print('Collector stopped', json.dumps(_failure(exc, stage)), flush=True)
                return 1
            finally:
                _record_collector_lifecycle(
                    collector.service.folder, state='EXITED', stage=stage,
                    started_at_utc=started_at_utc,
                    broker_authentication_state=broker_authentication_state,
                    exit_code=exit_code, error_type=error_type,
                    exit_reason=exit_reason,
                )
    except (Error, OSError) as exc:
        message = 'Collector stopped' if owner_lock_acquired else 'Collector owner unavailable'
        print(message, type(exc).__name__, flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(setup())
