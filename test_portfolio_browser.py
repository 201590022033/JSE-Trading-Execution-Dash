"""Headless synthetic dashboard verification for the shared portfolio snapshot."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from flask import Flask, Response, jsonify
from werkzeug.serving import make_server

from application.daily_report.email_layout import render_email
from application.daily_report.sources import read_portfolio_status
from application.portfolio_snapshot import (
    OST_SOURCE, PortfolioSnapshotStore, empty_snapshot, merge_observation,
)
from application.strategy_radar.ost_portfolio import snapshot_observation
from application.strategy_radar.viewpoint_collector import ViewPointCollector
from connected_accounts import connected_snapshot
from connected_portfolio_api import create_connected_blueprint

try:
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import sync_playwright
except ImportError:
    PlaywrightError = None
    sync_playwright = None


ROOT = Path(__file__).resolve().parent
SYNTHETIC_PORTFOLIO = "0099887766.FUT-TEST"
HTML = """<!doctype html>
<meta charset="utf-8">
<button id="refresh-connected" type="button">Refresh</button>
<div id="paper-unlock"></div>
<div id="connected-totals"></div>
<div id="connected-tabs" role="tablist"></div>
<section id="connected-detail"></section>
<form id="journal-entry"><button type="submit">Save</button></form>
<form id="journal-close" hidden><button id="cancel-journal-close" type="button">Cancel</button></form>
<div id="journal-status"></div>
<div id="journal-review"></div>
<script>
const $ = selector => document.querySelector(selector);
const esc = value => String(value ?? '').replace(/[&<>"']/g, char => ({
  '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
}[char]));
const num = value => new Intl.NumberFormat('en-ZA', {
  minimumFractionDigits:2, maximumFractionDigits:2
}).format(value);
const when = value => value || 'Unavailable';
const sentence = value => String(value || '');
const paperTable = () => '';
const emptyPaper = () => '';
async function api(path) {
  const response = await fetch(path);
  const value = await response.json();
  if (!response.ok) throw new Error(value.error || `HTTP ${response.status}`);
  return value;
}
async function post(path, body) {
  const response = await fetch(path, {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)
  });
  const value = await response.json();
  if (!response.ok) throw new Error(value.error || `HTTP ${response.status}`);
  return value;
}
</script>
<script src="/static/js/accounts.js"></script>
"""
VIEWPOINT_HTML = """<!doctype html>
<div id="worksheetTabs">
  <button id="chartTab" role="tab" aria-selected="true" aria-controls="chartPanel">COLLECTOR</button>
  <button id="portfolioTab" role="tab" aria-selected="false" aria-controls="portfolioPanel">Portfolio</button>
</div>
<section id="chartPanel" role="tabpanel">Synthetic chart worksheet</section>
<section id="portfolioPanel" role="tabpanel" hidden>
  <label for="brokerPortfolio">Portfolio account</label>
  <select id="brokerPortfolio">
    <option>0099887766.FUT-TEST-OTHER</option>
    <option>0099887766.FUT-TEST</option>
  </select>
  <div id="brokerData" aria-busy="false" data-portfolio-id="0099887766.FUT-TEST-OTHER">
  <table>
    <tr><td>Portfolio ID</td><td id="selectedPortfolio">0099887766.FUT-TEST-OTHER</td></tr>
    <tr><td>Account Number</td><td>0099887766</td></tr>
    <tr><td>Currency</td><td>ZAR</td></tr>
    <tr><td>Account Balance</td><td>R 24,500.00</td></tr>
    <tr><td>Cash Balance</td><td>R 10,000.00</td></tr>
    <tr><td>Available Funds</td><td>R 8,000.00</td></tr>
  </table>
  <table>
    <tr><th>Instrument</th><th>Type</th><th>Direction</th><th>Quantity</th><th>Current Price</th><th>Unrealised P&amp;L</th></tr>
    <tr><td>ALSI</td><td>Futures</td><td>LONG</td><td>1</td><td>101,750</td><td>250</td></tr>
  </table>
  <table>
    <tr><th>Order ID</th><th>Instrument</th><th>Order Type</th><th>Direction</th><th>Quantity</th><th>Trigger Price</th><th>Limit Price</th><th>Status</th></tr>
    <tr><td>synthetic-stop</td><td>ALSI</td><td>STOP</td><td>SELL</td><td>1</td><td>101,700</td><td>101,710</td><td>WORKING</td></tr>
  </table>
  </div>
</section>
<script>
document.querySelector('#brokerPortfolio').addEventListener('change', event => {
  const data = document.querySelector('#brokerData');
  const selection = event.target.selectedOptions[0].textContent;
  data.setAttribute('aria-busy', 'true');
  setTimeout(() => {
    document.querySelector('#selectedPortfolio').textContent = selection;
    data.dataset.portfolioId = selection;
    data.setAttribute('aria-busy', 'false');
  }, 350);
});
document.querySelectorAll('[role="tab"]').forEach(tab => tab.addEventListener('click', () => {
  document.querySelectorAll('[role="tab"]').forEach(item => item.setAttribute('aria-selected', 'false'));
  document.querySelectorAll('[role="tabpanel"]').forEach(panel => panel.hidden = true);
  tab.setAttribute('aria-selected', 'true');
  document.getElementById(tab.getAttribute('aria-controls')).hidden = false;
}));
</script>
"""
VIEWPOINT_NO_SELECTION_HTML = (VIEWPOINT_HTML
    .replace(' aria-selected="true"', '')
    .replace(' aria-selected="false"', '')
    .replace('COLLECTOR</button>', 'ALMI</button>')
    .replace('Synthetic chart worksheet', '<div id="Chart_15">Verified chart worksheet</div>'))

VIEWPOINT_TOOLBAR_HTML = (VIEWPOINT_HTML
    .replace('<button id="portfolioTab" role="tab" aria-selected="false" aria-controls="portfolioPanel">Portfolio</button>', '')
    .replace('<section id="portfolioPanel" role="tabpanel" hidden>',
             '<div title="Portfolio" tabindex="0" id="portfolioTool">Holdings</div>'
             '<section id="portfolioPanel" role="dialog" aria-label="Portfolio" hidden>'
             '<button type="button" id="portfolioClose">Close</button>')
    .replace('</script>', """
document.querySelector('#portfolioTool').onclick = () => setTimeout(() => {
  document.querySelector('#portfolioPanel').hidden = false;
}, 700);
document.querySelector('#portfolioClose').onclick = () => {
  document.querySelector('#portfolioPanel').hidden = true;
};
</script>
"""))


class _BrokerPageProxy:
    def __init__(self, page):
        self.page = page
        self.url = "https://viewpoint.iress.co.za/st/"

    def __getattr__(self, name):
        return getattr(self.page, name)


class _BrokerContextProxy:
    def __init__(self, page):
        self.pages = [_BrokerPageProxy(page)]


def _configure_portfolio(root):
    folder = root / 'runtime/portfolio'
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'target.json').write_text(json.dumps({'portfolio_id': SYNTHETIC_PORTFOLIO}),
                                       encoding='utf-8')


def _snapshot(now, *, account_state="AVAILABLE", positions_state="AVAILABLE",
              orders_state="UNAVAILABLE", account_values=None, positions=None, orders=None):
    stamp = now.astimezone(timezone.utc).isoformat()
    summary = {
        "portfolio_value": 25000.0,
        "jset_cash_balance": 10000.0,
        "total_cash": 10000.0,
        "available_trading_funds": 8000.0,
        "derivatives_initial_margin": 5000.0,
        "daily_derivatives_pnl": 250.0,
        "available_before_auto_close_out": 6000.0,
    }
    if account_values is not None:
        summary.update(account_values)
    position_rows = positions if positions is not None else [{
        "ticker": "ALSI", "instrument_name": "ALSI Index", "quantity": 1,
        "pending_quantity": 0, "unit_cost": 101500.0, "total_cost": 101500.0,
        "previous_close_or_mtm": 101500.0, "current_or_bid_price": 101750.0,
        "current_value": 101750.0, "daily_pnl": 250.0, "total_pnl": 250.0,
        "initial_margin": 5000.0, "currency": "ZAR",
    }]
    observation = snapshot_observation({
        "ok": True, "source": OST_SOURCE, "account_key": "OST-0123456789abcdef",
        "account_label": "FUT-JACKSON", "currency": "ZAR", "retrieved_at": stamp,
        "broker_valuation_at": stamp, "worksheet_restored": True, "summary": summary,
        "holdings": position_rows, "positions_state": positions_state,
        "positions_reason": "POSITIONS_NOT_COLLECTED" if positions_state == "UNAVAILABLE" else None,
    })
    if account_state != "AVAILABLE":
        observation["accounts"]["state"] = account_state
        observation["accounts"]["reason"] = "SYNTHETIC_PARTIAL"
    return merge_observation(empty_snapshot(now, source=OST_SOURCE), observation,
                             attempted_at=now, source=OST_SOURCE)


class _SyntheticRepository:
    def close(self):
        pass


class _SyntheticJournal:
    def __init__(self, _repository):
        pass

    def review(self, _account_key):
        return {"closed_count": 0, "wins": 0, "net_pnl": 0, "scope": "Synthetic test only",
                "trades": []}


@unittest.skipIf(sync_playwright is None, "Playwright is not installed")
class PortfolioBrowserTests(unittest.TestCase):
    def test_isolated_dashboard_states_and_browser_diagnostics(self):
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            snapshot_path = Path(directory) / "ost-snapshot.json"
            target_path = Path(directory) / "target.json"
            target_path.write_text(json.dumps({"portfolio_id": "FUT-JACKSON"}), encoding="utf-8")
            store = PortfolioSnapshotStore(snapshot_path, source=OST_SOURCE,
                                           target_path=target_path)
            now = datetime.now(timezone.utc)
            app = Flask(__name__, static_folder=str(ROOT / "static"), static_url_path="/static")
            app.secret_key = "synthetic-browser-test-only"
            template = (ROOT / "templates/dashboard.html").read_text(encoding="utf-8")
            start = template.index('<section id="dashboard-ost"')
            panel = template[start:template.index('</section>', start) + len('</section>')]
            self.assertLess(template.index('id="market-overview"'), start)
            self.assertLess(start, template.index('class="panel strategy-radar-shell"'))
            dashboard_html = HTML.replace('<div id="paper-unlock"></div>', (
                '<link rel="stylesheet" href="/static/css/accounts.css">'
                + panel + '<details id="paper-unlock"><summary>Unlock</summary></details>'))
            app.add_url_rule("/synthetic-dashboard", endpoint="synthetic_dashboard",
                             view_func=lambda: Response(dashboard_html, mimetype="text/html"))
            app.add_url_rule("/synthetic-viewpoint", endpoint="synthetic_viewpoint",
                             view_func=lambda: Response(VIEWPOINT_HTML, mimetype="text/html"))
            app.add_url_rule("/synthetic-viewpoint-no-selection",
                             endpoint="synthetic_viewpoint_no_selection",
                             view_func=lambda: Response(
                                 VIEWPOINT_NO_SELECTION_HTML, mimetype="text/html"))
            app.add_url_rule("/synthetic-viewpoint-toolbar", endpoint="synthetic_viewpoint_toolbar",
                             view_func=lambda: Response(VIEWPOINT_TOOLBAR_HTML, mimetype="text/html"))
            app.add_url_rule("/favicon.ico", endpoint="synthetic_favicon",
                             view_func=lambda: Response(status=204))
            app.register_blueprint(create_connected_blueprint(
                lambda: _SyntheticRepository(), root=Path(directory)))

            server = make_server("127.0.0.1", 0, app, threaded=True)
            server_thread = threading.Thread(target=server.serve_forever, daemon=True)
            server_thread.start()
            browser = None
            context = None
            browser_errors = {"console": [], "page": [], "requests": [], "responses": []}
            patches = (
                patch("application.portfolio_snapshot.OST_SNAPSHOT_PATH", snapshot_path),
                patch("connected_accounts.cached_ig_status", return_value={"state": "UNAVAILABLE"}),
                patch("connected_portfolio_api.has_access", return_value=True),
                patch("connected_portfolio_api.ManualDemoJournal", _SyntheticJournal),
            )
            for active_patch in patches:
                active_patch.start()
            try:
                with sync_playwright() as playwright:
                    try:
                        browser = playwright.chromium.launch(channel="msedge", headless=True)
                    except PlaywrightError as error:
                        self.skipTest(f"Headless Playwright browser is unavailable: {error}")
                    try:
                        context = browser.new_context()
                        page = context.new_page()

                        def observe_errors(observed_page):
                            observed_page.on(
                                "console",
                                lambda message: browser_errors["console"].append(message.text)
                                if message.type == "error" else None,
                            )
                            observed_page.on("pageerror", lambda error: browser_errors["page"].append(str(error)))
                            observed_page.on("requestfailed", lambda request: browser_errors["requests"].append(
                                f"{request.url}: {request.failure}"))
                            observed_page.on("response", lambda response: browser_errors["responses"].append(
                                f"{response.status} {response.url}") if response.status >= 400 else None)

                        observe_errors(page)
                        base = f"http://127.0.0.1:{server.server_port}"
                        store.write(_snapshot(now))
                        page.goto(base + "/synthetic-dashboard", wait_until="domcontentloaded")
                        page.wait_for_function(
                            "() => document.querySelector('#connected-detail').innerText.includes('Portfolio value')",
                            timeout=5000,
                        )

                        def refresh_and_wait(expected):
                            with page.expect_response(
                                lambda response: response.url.endswith("/api/portfolio/accounts")
                            ):
                                page.locator("#refresh-connected").click()
                            page.wait_for_function(
                                "(expected) => document.querySelector('#connected-detail').innerText.includes(expected)",
                                arg=expected,
                            )
                            return page.locator("#connected-detail").inner_text()

                        text = " ".join(page.locator("#connected-detail").inner_text().split())
                        self.assertIn("ZAR 25 000,00", text)
                        self.assertIn("ZAR 10 000,00", text)
                        self.assertIn("ZAR 250,00", text)
                        self.assertIn("Working orders were not available on the OST Portfolio page.", text)
                        self.assertIn("FRESH", text)
                        summary = page.locator("#dashboard-ost")
                        values = summary.locator("dl")
                        open_bank = summary.get_by_role("button")
                        self.assertEqual(open_bank.get_attribute("data-open-tab"), "portfolio")
                        self.assertIn("Last successful update", summary.inner_text())
                        self.assertIn("Broker valuation", summary.inner_text())
                        metrics = " ".join(values.inner_text().split())
                        self.assertIn("Portfolio value ZAR 25 000,00", metrics)
                        self.assertIn("Total cash ZAR 10 000,00", metrics)
                        self.assertIn("Available trading funds ZAR 8 000,00", metrics)
                        self.assertIn("Derivatives initial margin ZAR 5 000,00", metrics)
                        self.assertIn("Daily derivatives P&L ZAR 250,00", metrics)
                        self.assertIn("Open positions 1", metrics)
                        self.assertNotIn("Unrealised", metrics)
                        page.set_viewport_size({"width": 360, "height": 780})
                        self.assertTrue(summary.evaluate("e => e.scrollWidth <= e.clientWidth"))
                        page.set_viewport_size({"width": 1280, "height": 720})
                        fallback = _snapshot(now)
                        fallback["accounts"]["rows"][0].update(
                            total_cash=None, cash_balance=1500, available_trading_funds=None,
                            available_funds=900, derivatives_initial_margin=None, margin_used=321)
                        store.write(fallback)
                        refresh_and_wait("321,00")
                        metrics = " ".join(values.inner_text().split())
                        self.assertIn("Cash balance ZAR 1 500,00", metrics)
                        self.assertIn("Available funds ZAR 900,00", metrics)
                        self.assertIn("Margin used ZAR 321,00", metrics)
                        self.assertNotIn("Derivatives initial margin", metrics)

                        store.write(_snapshot(
                            now, account_state="PARTIAL", positions=[],
                            account_values={"available_trading_funds": 0.0},
                        ))
                        text = refresh_and_wait("Account values are")
                        self.assertIn("Account values are unavailable", text)
                        self.assertNotIn("ZAR 0,00", " ".join(text.split()))
                        self.assertIn("No open positions (complete broker observation).", text)
                        self.assertNotIn("ZAR", values.inner_text())
                        self.assertIn("Open positions 0", " ".join(values.inner_text().split()))

                        store.write(_snapshot(
                            now, positions_state="UNAVAILABLE", positions=[],
                        ))
                        text = refresh_and_wait("Current open positions could not be verified")
                        self.assertNotIn("No open positions (complete broker observation).", text)
                        self.assertNotIn("Open positions", values.inner_text())

                        stale = _snapshot(now - timedelta(minutes=6))
                        store.write(stale)
                        text = refresh_and_wait("STALE")
                        self.assertIn("Last-known positions", text)
                        self.assertIn("Working orders were not available on the OST Portfolio page.", text)
                        self.assertIn("Stale", summary.inner_text())
                        self.assertIn("Last known positions 1", " ".join(values.inner_text().split()))
                        store.record_attempt(now=now, reason="OST_PAGE_UNAVAILABLE")
                        refresh_and_wait("OST_PAGE_UNAVAILABLE")
                        self.assertIn("OST page", summary.inner_text())
                        self.assertIn("Stale", summary.inner_text())
                        self.assertIn("ZAR 25 000,00", " ".join(values.inner_text().split()))
                        demo = {"broker": "IG", "environment": "DEMO", "account_id": "demo",
                                "account_currency": "ZAR", "available_funds": 999.0,
                                "retrieved_at": now.isoformat(), "freshness": "FRESH"}
                        with patch("connected_accounts.cached_ig_status", return_value={
                                "state": "AVAILABLE", "account": demo,
                        }), patch("connected_portfolio_api.has_access", return_value=False):
                            refresh_and_wait("IG DEMO")
                            self.assertTrue(values.is_hidden())
                            self.assertEqual(values.text_content(), "")
                            self.assertNotIn("FUT-JACKSON", summary.inner_text())
                            self.assertIn("Unlock", summary.inner_text())
                            open_bank.click()
                            self.assertEqual(page.locator('#connected-tabs [aria-selected=true]')
                                             .get_attribute("data-account"), "standard-bank")
                            self.assertTrue(page.locator("#paper-unlock").evaluate("e => e.open"))
                            locked = page.locator("#connected-detail").inner_text()
                            self.assertIn("Portfolio locked", locked)
                            self.assertIn("STALE", locked)
                            self.assertNotIn("No successful broker snapshot", locked)
                            self.assertNotIn("Standard Bank portfolio unavailable", locked)
                        with patch("connected_accounts.cached_ig_status", return_value={
                                "state": "AVAILABLE", "account": demo,
                        }):
                            refresh_and_wait("FUT-JACKSON")
                            page.get_by_role("tab", name="IG", exact=False).click()
                            self.assertIn("IG DEMO", page.locator("#connected-detail").inner_text())
                            self.assertNotIn("999", values.inner_text())
                            open_bank.click()
                            self.assertIn("FUT-JACKSON", page.locator("#connected-detail").inner_text())

                        store.write(empty_snapshot(source=OST_SOURCE))
                        text = refresh_and_wait("Standard Bank portfolio unavailable")
                        self.assertIn("PORTFOLIO_NOT_COLLECTED", text)
                        self.assertTrue(values.is_hidden())
                        self.assertNotIn("ZAR", summary.inner_text())

                        broker_page = context.new_page()
                        observe_errors(broker_page)
                        broker_page.goto(base + "/synthetic-viewpoint", wait_until="domcontentloaded")
                        collector_root = Path(directory) / "collector-root"
                        _configure_portfolio(collector_root)
                        collector = ViewPointCollector(SimpleNamespace(
                            root=collector_root, folder=collector_root,
                        ))
                        result = collector.collect_portfolio(_BrokerContextProxy(broker_page))
                        self.assertEqual(result["state"], "AVAILABLE")
                        self.assertEqual(broker_page.locator("#brokerPortfolio").input_value(),
                                         SYNTHETIC_PORTFOLIO)
                        self.assertEqual(broker_page.locator("#chartTab").get_attribute("aria-selected"), "true")
                        persisted = PortfolioSnapshotStore(
                            collector_root / "runtime/portfolio/snapshot.json"
                        ).read()
                        self.assertEqual(persisted["accounts"]["state"], "AVAILABLE")
                        self.assertEqual(persisted["accounts"]["rows"][0]["account_balance"], 24500.0)
                        self.assertEqual(persisted["positions"]["rows"][0]["instrument_name"], "ALSI")
                        self.assertEqual(persisted["working_orders"]["rows"][0]["order_type"], "STOP")
                        self.assertEqual(len(persisted["positions"]["rows"]), 1)
                        self.assertTrue(persisted["account_verified"])

                        broker_page.close()
                        unmarked_page = context.new_page()
                        observe_errors(unmarked_page)
                        unmarked_page.goto(
                            base + "/synthetic-viewpoint-no-selection",
                            wait_until="domcontentloaded",
                        )
                        fallback_root = Path(directory) / "collector-root-no-selection"
                        _configure_portfolio(fallback_root)
                        (fallback_root / "viewpoint-chart-targets.json").write_text(
                            json.dumps({
                                "futures": {
                                    "worksheet_name": "ALMI",
                                    "widget_id": "Chart_15",
                                },
                            }),
                            encoding="utf-8",
                        )
                        fallback_collector = ViewPointCollector(SimpleNamespace(
                            root=fallback_root, folder=fallback_root,
                        ))
                        fallback_result = fallback_collector.collect_portfolio(
                            _BrokerContextProxy(unmarked_page)
                        )
                        self.assertEqual(fallback_result["state"], "AVAILABLE")
                        self.assertEqual(
                            unmarked_page.locator("#chartTab").get_attribute("aria-selected"),
                            "true",
                        )

                        toolbar_page = context.new_page()
                        observe_errors(toolbar_page)
                        toolbar_page.goto(base + "/synthetic-viewpoint-toolbar",
                                          wait_until="domcontentloaded")
                        result = collector.collect_portfolio(_BrokerContextProxy(toolbar_page))
                        self.assertEqual(result["state"], "AVAILABLE")
                        self.assertTrue(toolbar_page.locator("#portfolioPanel").is_hidden())
                        self.assertEqual(toolbar_page.locator("#chartTab").get_attribute(
                            "aria-selected"), "true")
                        store.write(_snapshot(now))
                        text = refresh_and_wait("ALSI")
                        self.assertIn("ZAR 25 000,00", " ".join(text.split()))
                        _, plain, html = render_email({
                            "portfolio_status": read_portfolio_status(),
                            "session": "2026-12-08",
                        })
                        self.assertIn("Portfolio value: ZAR 25,000.00", plain)
                        self.assertIn("ZAR 25,000.00", html)
                        for rendered in (plain, html):
                            self.assertIn("ALSI", rendered)
                            self.assertNotIn("0099887766", rendered)

                        self.assertEqual(browser_errors, {
                            "console": [], "page": [], "requests": [], "responses": [],
                        })
                    finally:
                        if context is not None:
                            context.close()
                        if browser is not None:
                            browser.close()
            finally:
                for active_patch in reversed(patches):
                    active_patch.stop()
                server.shutdown()
                server.server_close()
                server_thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
