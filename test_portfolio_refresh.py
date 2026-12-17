"""Bounded dashboard portfolio admission and browser receipt integration."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import urlsplit

from flask import Flask, Response
from werkzeug.serving import make_server

from application.opportunities.ost_data import atomic_json
from application.portfolio_snapshot import OST_SOURCE, PortfolioSnapshotStore
from application.strategy_radar.viewpoint_collector import ViewPointCollector
from application.strategy_radar.viewpoint_export_coord import (
    MANUAL_PORTFOLIO_REASON, PORTFOLIO_QUEUE_LIMIT_SECONDS, next_request,
)
from application.strategy_radar.viewpoint_portfolio_requests import (
    portfolio_refresh_status, request_portfolio_refresh,
)
from application.strategy_radar.viewpoint_supervisor import _pending_request_count
from connected_accounts import _portfolio_for_account
from connected_portfolio_api import create_connected_blueprint
from scripts.local_runtime import process_lock
from test_ost_portfolio_replay import HOST, HOME, INNER, MENU, PORTFOLIO, SHELL, portfolio, row
from test_portfolio_browser import HTML, ROOT, sync_playwright


_AUTH = {"Authorization": "Bearer synthetic-portfolio-operator"}
_ORIGIN = {**_AUTH, "Origin": "http://localhost"}
_PATH = "/api/portfolio/accounts/standard-bank/refresh"


class PortfolioRefreshTests(unittest.TestCase):
    def setUp(self):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        self.queue = self.root / "runtime/local-swing-data/strategy-radar/viewpoint-requests"
        self.queue.mkdir(parents=True)
        self.heartbeat = self.queue / "heartbeat"
        self.heartbeat.touch()
        atomic_json(self.queue.parent / "viewpoint-collector-lifecycle.json", {
            "state": "PANEL_VERIFIED",
            "broker_authentication_state": "VIEWPOINT_PANEL_VERIFIED_AT_STARTUP",
        })
        environment = patch.dict(os.environ, {"PAPER_CONTROL_TOKEN": "synthetic-portfolio-operator"})
        environment.start()
        self.addCleanup(environment.stop)
        self.app = Flask(__name__, static_folder=str(ROOT / "static"))
        self.app.secret_key = "synthetic-browser-only"
        self.app.register_blueprint(create_connected_blueprint(lambda: None, root=self.root))
        self.client = self.app.test_client()

    def test_boundary_and_unavailable_collector(self):
        self.assertEqual(self.client.post(_PATH, json={}).status_code, 401)
        self.assertEqual(self.client.post(_PATH, json={}, headers=_AUTH).status_code, 403)
        self.assertEqual(self.client.post(
            _PATH, json={}, headers={**_AUTH, "Origin": "https://other.example"}
        ).status_code, 403)
        self.assertEqual(self.client.post(_PATH, json={"account": "override"}, headers=_ORIGIN).status_code, 400)
        self.heartbeat.unlink()
        response = self.client.post(_PATH, json={}, headers=_ORIGIN)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json["state"], "COLLECTOR_UNAVAILABLE")
        self.assertEqual(list(self.queue.glob("*.json")), [])

    def test_ost_session_requires_matching_authentication_and_a_fresh_heartbeat(self):
        lifecycle = self.queue.parent / "viewpoint-collector-lifecycle.json"
        for state, auth in (("OST_SESSION_VERIFIED", "VIEWPOINT_PANEL_VERIFIED_AT_STARTUP"),
                            ("PANEL_VERIFIED", "OST_SESSION_VERIFIED_AT_STARTUP"),
                            ("EXITED", "OST_SESSION_VERIFIED_AT_STARTUP"),
                            ("UNKNOWN", None)):
            atomic_json(lifecycle, {"state": state, "broker_authentication_state": auth})
            self.assertEqual(request_portfolio_refresh(self.root)["state"], "COLLECTOR_UNAVAILABLE")
        atomic_json(lifecycle, {"state": "OST_SESSION_VERIFIED",
                                "broker_authentication_state": "OST_SESSION_VERIFIED_AT_STARTUP"})
        self.heartbeat.unlink()
        self.assertEqual(request_portfolio_refresh(self.root)["state"], "COLLECTOR_UNAVAILABLE")
        self.heartbeat.touch()
        now = datetime.fromtimestamp(self.heartbeat.stat().st_mtime, timezone.utc) + timedelta(seconds=1)
        self.assertEqual(request_portfolio_refresh(self.root, now=now)["state"], "QUEUED")

    def test_edge_wait_deadline_expires_without_claiming_an_ost_login_failure(self):
        from application.strategy_radar.viewpoint_portfolio_requests import portfolio_collector_status
        start = datetime.now(timezone.utc)
        atomic_json(self.queue.parent / "viewpoint-collector-lifecycle.json", {
            "state": "STARTING", "stage": "attach to the configured Edge profile",
            "recorded_at_utc": start.isoformat(),
        })
        deadline = start + timedelta(minutes=30)
        with process_lock(self.queue.parent / "viewpoint-collector.lock"):
            self.assertEqual(portfolio_collector_status(self.root, now=start + timedelta(minutes=10)),
                             {"state": "COLLECTOR_STARTING", "deadline_utc": deadline.isoformat()})
        self.assertEqual(request_portfolio_refresh(self.root, now=deadline),
                         {"state": "EDGE_CONNECTION_TIMED_OUT"})

    def test_late_approval_requires_an_active_collector_and_its_real_deadline(self):
        from application.strategy_radar.viewpoint_portfolio_requests import portfolio_collector_status
        # Today's reported connection was at 14:12 SAST, after both former timeouts.
        now = datetime(2026, 12, 14, 12, 12, tzinfo=timezone.utc)
        deadline = now.replace(hour=15, minute=50)
        atomic_json(self.queue.parent / "viewpoint-collector-lifecycle.json", {
            "state": "STARTING", "stage": "attach to the configured Edge profile",
            "recorded_at_utc": now.replace(hour=10, minute=21).isoformat(),
            "edge_attach_deadline_utc": deadline.isoformat(),
        })
        with process_lock(self.queue.parent / "viewpoint-collector.lock"):
            self.assertEqual(portfolio_collector_status(self.root, now=now),
                             {"state": "COLLECTOR_STARTING", "deadline_utc": deadline.isoformat()})
            self.assertEqual(portfolio_collector_status(self.root, now=deadline),
                             {"state": "EDGE_CONNECTION_TIMED_OUT"})
        self.assertEqual(portfolio_collector_status(self.root, now=now),
                         {"state": "COLLECTOR_UNAVAILABLE"})

    def test_edge_timeout_is_distinct_from_broker_authentication(self):
        atomic_json(self.queue.parent / "viewpoint-collector-lifecycle.json", {
            "state": "EXITED", "error_type": "CDP_ATTACH_TIMEOUT",
        })
        response = self.client.post(_PATH, json={}, headers=_ORIGIN)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json["state"], "EDGE_CONNECTION_TIMED_OUT")
        url = "/api/portfolio/accounts"
        with patch("application.portfolio_snapshot.OST_SNAPSHOT_PATH", self.root / "ost-snapshot.json"), \
                patch("connected_accounts.cached_ig_status", return_value={"state": "UNAVAILABLE"}):
            self.assertNotIn("portfolio_collector", self.client.get(url).json)
            status = self.client.get(url, headers=_AUTH).json["portfolio_collector"]
        self.assertEqual(status["state"], response.json["state"])
        self.assertEqual(status["message"], response.json["error"])
        self.assertEqual(list(self.queue.glob("*.json")), [])

    def test_tab_recovery_pauses_manual_requests_until_verified(self):
        lifecycle = self.queue.parent / "viewpoint-collector-lifecycle.json"
        for state, expected in (("CDP_BROKER_TAB_NOT_FOUND", "BROKER_TAB_PENDING"),
                                ("BROKER_TAB_PENDING", "BROKER_TAB_PENDING"),
                                ("CDP_BROKER_TAB_AMBIGUOUS", "BROKER_TABS_AMBIGUOUS"),
                                ("CDP_CONTEXT_SPLIT", "BROKER_TABS_AMBIGUOUS"),
                                ("EXITED", "BROKER_CONTEXT_LOST")):
            atomic_json(lifecycle, {"state": state, "exit_reason": "ATTACHED_BROKER_CONTEXT_LOST"})
            response = self.client.post(_PATH, json={}, headers=_ORIGIN)
            self.assertEqual(response.status_code, 409)
            self.assertEqual(response.json["state"], expected)
        self.assertEqual(list(self.queue.glob("*.json")), [])

    def test_automatic_limit_label_rolls_over_at_sast_midnight(self):
        from application.strategy_radar.viewpoint_portfolio_requests import portfolio_collector_status
        atomic_json(self.queue.parent / "viewpoint-collector-lifecycle.json", {
            "state": "EXITED", "error_type": "CDP_ATTACH_TIMEOUT",
        })
        atomic_json(self.queue.parent / "viewpoint-supervisor-state.json", {
            "date_sast": "2026-12-13", "attempts": 2,
        })
        now = datetime(2026, 12, 13, 21, 59, tzinfo=timezone.utc)
        self.assertTrue(portfolio_collector_status(self.root, now=now)["automatic_limit_reached"])
        self.assertEqual(portfolio_collector_status(self.root, now=now + timedelta(minutes=1)),
                         {"state": "EDGE_CONNECTION_TIMED_OUT"})

    def test_queue_coalesces_and_protects_receipts(self):
        first = self.client.post(_PATH, json={}, headers=_ORIGIN)
        self.assertEqual(first.status_code, 202)
        ticket = first.json["request_id"]
        second = self.client.post(_PATH, json={}, headers=_ORIGIN)
        self.assertEqual(second.json, {"state": "QUEUED", "request_id": ticket, "coalesced": True})
        request, command, kind = next_request(self.queue)
        self.assertEqual((request.stem, command["priority_reason"], kind),
                         (ticket, MANUAL_PORTFOLIO_REASON, "portfolio"))
        status_url = f"{_PATH}/{ticket}"
        self.assertEqual(self.client.get(status_url).status_code, 401)
        self.assertEqual(self.client.get(status_url, headers=_AUTH).json["state"], "QUEUED")
        atomic_json(request.with_suffix(".result"), {
            "state": "UNAVAILABLE",
            "reason": "PORTFOLIO_ACCOUNT_NOT_VERIFIED",
            "account_id": "never served by this endpoint",
        })
        receipt = self.client.get(status_url, headers=_AUTH)
        self.assertEqual(receipt.json, {
            "state": "FAILED", "request_id": ticket, "reason": "PORTFOLIO_ACCOUNT_NOT_VERIFIED",
        })
        self.assertEqual(receipt.headers["Cache-Control"], "no-store")
        self.assertEqual(self.client.post(_PATH, json={}, headers=_ORIGIN).status_code, 429)

    def test_automatic_request_can_satisfy_manual_refresh(self):
        scheduled = self.queue / ("d" * 32 + ".json")
        command = {
            "kind": "portfolio", "auto": True, "priority_reason": "MORNING_REPORT",
            "scheduled_at": datetime.now(timezone.utc).isoformat(),
        }
        atomic_json(scheduled, command)
        response = self.client.post(_PATH, json={}, headers=_ORIGIN)
        self.assertEqual(response.json["request_id"], scheduled.stem)
        self.assertTrue(response.json["coalesced"])
        ViewPointCollector._record_auto_portfolio(self.queue, command, {
            "state": "AVAILABLE", "accounts": "AVAILABLE", "positions": "PARTIAL",
        }, request_id=scheduled.stem)
        scheduled.unlink()
        receipt = self.client.get(f"{_PATH}/{scheduled.stem}", headers=_AUTH)
        self.assertEqual(receipt.json["state"], "PARTIAL")

    def test_expired_request_does_not_block_work_or_maintenance(self):
        now = datetime.now(timezone.utc)
        expired = self.queue / ("b" * 32 + ".json")
        atomic_json(expired, {
            "kind": "portfolio", "priority_reason": MANUAL_PORTFOLIO_REASON,
            "scheduled_at": (now - timedelta(seconds=PORTFOLIO_QUEUE_LIMIT_SECONDS + 1)).isoformat(),
        })
        self.assertEqual(portfolio_refresh_status(self.root, expired.stem, now=now)["state"], "EXPIRED")
        self.assertIsNone(next_request(self.queue))
        self.assertEqual(_pending_request_count(self.queue.parent), 0)
        result = request_portfolio_refresh(self.root, now=now)
        self.assertEqual(result["state"], "QUEUED")
        self.assertFalse(expired.exists())
        self.assertNotEqual(result["request_id"], expired.stem)

    def test_account_projection_rejects_foreign_or_unscoped_rows(self):
        portfolio = {
            "account_verified": True, "account_id": "SB-verified",
            "accounts": {"rows": [{"account_id": "SB-verified"}]},
            "positions": {"state": "AVAILABLE", "rows": [{"account_id": "SB-foreign"}]},
            "working_orders": {"state": "AVAILABLE", "rows": [{"order_id": "unknown-owner"}]},
        }
        scoped = _portfolio_for_account(portfolio, "SB-verified")
        for section in ("positions", "working_orders"):
            self.assertEqual(scoped[section]["state"], "PARTIAL")
            self.assertEqual(scoped[section]["rows"], [])

    @unittest.skipIf(sync_playwright is None, "Playwright is not installed")
    def test_attached_edge_rereads_open_portfolio_and_retains_snapshot_on_failure(self):
        """Attach after the synthetic OST frame tree and chart are open in Edge."""
        from application.strategy_radar import viewpoint_collector as worker
        from application.daily_report.sources import read_portfolio_status
        from connected_accounts import connected_snapshot

        profile = self.root / "TestEdge"
        directory = self.root / "runtime" / "portfolio"
        directory.mkdir()
        snapshot = directory / "ost-snapshot.json"
        expected = "1234567.FUT-JACKSON"
        display = "SYNTHETIC DISPLAY"
        pin = sha256((expected + "\n" + display).encode("utf-8")).hexdigest()
        atomic_json(directory / "target.json", {"portfolio_id": expected, "ost_label_sha256": pin})
        data = f'<iframe name="data" src="{PORTFOLIO}"></iframe>'
        documents = {
            (HOST, "/ost/"): f'<iframe src="{SHELL}"></iframe>',
            (HOST, SHELL): f'<iframe src="{INNER}"></iframe>',
            (HOST, INNER): f'<iframe src="{MENU}"></iframe>',
            (HOST, MENU): data,
            (HOST, PORTFOLIO): portfolio(account=display),
            ("viewpoint.iress.co.za", "/st/"): '<div id="worksheetTabs">Equity</div>',
        }
        requests = []

        def synthetic(route):
            target = urlsplit(route.request.url)
            requests.append((route.request.method, target.netloc, target.path))
            body = documents.get((target.netloc, target.path))
            if body is None or route.request.method != "GET":
                route.abort()
            else:
                route.fulfill(content_type="text/html", body=body)

        with (sync_playwright() as playwright,
              patch("application.portfolio_snapshot.OST_SNAPSHOT_PATH", snapshot),
              patch("connected_accounts.cached_ig_status", return_value={"state": "UNAVAILABLE"})):
            owner = playwright.chromium.launch_persistent_context(
                str(profile), channel="msedge", headless=True,
                args=["--disable-background-networking", "--remote-debugging-port=0",
                      "--remote-debugging-address=127.0.0.1", "--host-resolver-rules=MAP * ~NOTFOUND"])
            try:
                owner.route("**/*", synthetic)
                ost = owner.pages[0]
                ost.goto(f"https://{HOST}/ost/")
                chart = owner.new_page()
                chart.goto(worker.VIEWPOINT)
                port, path = (profile / "DevToolsActivePort").read_text("ascii").splitlines()[:2]
                self.assertTrue(port.isdigit() and path.startswith("/devtools/browser/"))
                with patch.object(worker, "edge_endpoint_info",
                                  return_value=("CDP_READY", f"ws://127.0.0.1:{port}{path}")):
                    browser, context = worker._attach_existing_edge(playwright, {})
                self.assertEqual(len(browser.contexts), 1)
                self.assertEqual(worker._portfolio_page_check(context)[0]["portfolio_frames"], 1)
                collector = ViewPointCollector(SimpleNamespace(root=self.root, folder=self.queue.parent))
                first = collector.collect_ost_portfolio(context)
                self.assertEqual(first["state"], "AVAILABLE")
                requests.clear()
                documents[HOST, PORTFOLIO] = portfolio(account=display).replace("2,286.89", "2,433.11")
                second = collector.collect_ost_portfolio(context)
                self.assertEqual(second["state"], "AVAILABLE")
                self.assertGreater(second["last_successful_at"], first["last_successful_at"])
                self.assertEqual(requests, [("GET", HOST, PORTFOLIO)])
                atomic_json(directory / "target.json", {"portfolio_id": expected, "ost_label_sha256": "0" * 64})
                rejected = collector.collect_ost_portfolio(context)
                self.assertEqual(rejected["reason"], "OST_PORTFOLIO_ACCOUNT_UNVERIFIED")
                self.assertNotIn(display, str(rejected))
                self.assertNotIn(pin, str(rejected))
                atomic_json(directory / "target.json", {"portfolio_id": expected, "ost_label_sha256": pin})
                documents[HOST, PORTFOLIO] = '<input type="password">'
                failed = collector.collect_ost_portfolio(context)
                self.assertEqual(failed["reason"], "AUTHENTICATION_REQUIRED")
                restored = PortfolioSnapshotStore(snapshot, source=OST_SOURCE).report_status()
                self.assertEqual(restored["last_successful_at"], second["last_successful_at"])
                self.assertEqual(restored["freshness"], "STALE")
                self.assertEqual(connected_snapshot()["portfolio_snapshot"], restored)
                report = read_portfolio_status()["data"]
                self.assertEqual(report["freshness"], "STALE")
                self.assertEqual(report["account_value"], 2433.11)
                self.assertEqual(report["retrieved_at"], second["last_successful_at"])
                self.assertEqual(owner.pages, [ost, chart])
                self.assertEqual(chart.url, worker.VIEWPOINT)
                self.assertEqual(chart.locator("#worksheetTabs").inner_text(), "Equity")
            finally:
                owner.close()

    @unittest.skipIf(sync_playwright is None, "Playwright is not installed")
    def test_click_queues_capture_and_renders_the_new_persisted_snapshot(self):
        browser_html = HTML.replace('<section id="connected-detail"></section>', '''
<section id="connected-detail"></section>
<div id="standard-bank-capture" hidden>
  <button id="request-portfolio-refresh" type="button" disabled>Refresh Standard Bank OST portfolio</button>
  <span id="portfolio-refresh-status" role="status"></span>
</div>''')
        self.app.add_url_rule("/", endpoint="portfolio_test",
                              view_func=lambda: Response(browser_html, mimetype="text/html"))
        self.app.add_url_rule("/favicon.ico", endpoint="portfolio_test_icon",
                              view_func=lambda: Response(status=204))
        server = make_server("127.0.0.1", 0, self.app, threaded=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        portfolio_dir = self.root / "runtime" / "portfolio"
        portfolio_dir.mkdir(parents=True)
        snapshot_path = portfolio_dir / "ost-snapshot.json"
        target_path = portfolio_dir / "target.json"
        target_path.write_text(json.dumps({"portfolio_id": "1234567.FUT-JACKSON"}), encoding="utf-8")
        lifecycle = self.queue.parent / "viewpoint-collector-lifecycle.json"
        atomic_json(lifecycle, {
            "state": "STARTING", "stage": "attach to the configured Edge profile",
            "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        })
        try:
            with patch("application.portfolio_snapshot.OST_SNAPSHOT_PATH", snapshot_path), patch(
                    "connected_accounts.cached_ig_status", return_value={"state": "UNAVAILABLE"}), sync_playwright() as playwright:
                browser = playwright.chromium.launch(channel="msedge", headless=True)
                context = browser.new_context(extra_http_headers=_AUTH)
                try:
                    page = context.new_page()
                    with process_lock(self.queue.parent / "viewpoint-collector.lock"):
                        page.goto(f"http://127.0.0.1:{server.server_port}/")
                        connection = page.locator("#ost-collector-status")
                        connection.filter(has_text="Connection window ends at").wait_for(timeout=6000)
                    self.assertIn("SAST", connection.inner_text())
                    atomic_json(lifecycle, {
                        "state": "OST_SESSION_VERIFIED",
                        "broker_authentication_state": "OST_SESSION_VERIFIED_AT_STARTUP",
                    })
                    page.reload()
                    connection.filter(has_text="Automatic portfolio checks").wait_for(timeout=6000)
                    button = page.get_by_role("button", name="Refresh Standard Bank OST portfolio")
                    with page.expect_response(lambda response: response.url.endswith(_PATH)
                                              and response.request.method == "POST") as submitted:
                        button.click()
                    self.assertEqual(submitted.value.status, 202)
                    ticket = submitted.value.json()["request_id"]
                    page.get_by_text("Standard Bank OST capture queued.").wait_for()
                    self.assertTrue(button.is_disabled())
                    request, command, kind = next_request(self.queue)
                    self.assertEqual((request.stem, command["priority_reason"], kind),
                                     (ticket, MANUAL_PORTFOLIO_REASON, "portfolio"))
                    broker_documents = {
                        SHELL: f'<iframe src="{INNER}"></iframe>',
                        INNER: f'<iframe src="{MENU}"></iframe><iframe name="data" src="{HOME}"></iframe>',
                        MENU: ('<style>li ul {display:none} li:hover ul {display:block}</style>'
                               '<ul><li><span>My account</span><ul>'
                               f'<li><a href="{PORTFOLIO}" target="data">Portfolio</a></li>'
                               '</ul></li></ul>'),
                        HOME: '<h1>Collector worksheet</h1>',
                        PORTFOLIO: portfolio(),
                    }

                    def broker_response(route):
                        target = urlsplit(route.request.url)
                        if target.netloc == HOST and target.path in broker_documents:
                            route.fulfill(content_type="text/html", body=broker_documents[target.path])
                        else:
                            route.abort()

                    broker_page = context.new_page()
                    broker_page.route("**/*", broker_response)
                    broker_page.goto(f"https://{HOST}{SHELL}")
                    collector = ViewPointCollector(SimpleNamespace(
                        root=self.root, folder=self.queue.parent,
                    ))
                    # Drain exactly the dashboard request through the normal serving loop.
                    atomic_json(self.queue.parent / "viewpoint-maintenance.json", {
                        "schema": "viewpoint-maintenance-v1", "phase": "REQUESTED",
                    })
                    with patch("application.strategy_radar.viewpoint_collector._verify_attached_csv_downloads",
                               side_effect=AssertionError("Portfolio requested a CSV download")):
                        self.assertEqual(collector.serve(
                            context, attached_page=broker_page, browser=browser,
                        ), "MAINTENANCE_REQUESTED")
                    captured = json.loads(request.with_suffix(".result").read_text(encoding="utf-8"))
                    self.assertEqual(captured["state"], "AVAILABLE")
                    self.assertEqual(captured["accounts"], "AVAILABLE")
                    self.assertEqual(captured["positions"], "AVAILABLE")
                    self.assertEqual(captured["working_orders"], "UNAVAILABLE")
                    page.get_by_text(
                        "Portfolio captured with unavailable sections. Check the section status below.",
                        exact=True,
                    ).wait_for()
                    details = page.locator("#connected-detail")
                    details.get_by_text("Synthetic share").wait_for()
                    self.assertIn("ZAR 2 286,89", " ".join(details.inner_text().split()))
                    self.assertIn("JSET cash balance", details.inner_text())
                    self.assertIn("Last successful update", details.inner_text())
                    self.assertTrue(button.is_enabled())
                    persisted = PortfolioSnapshotStore(
                        snapshot_path, source=OST_SOURCE, target_path=target_path,
                    ).read()
                    self.assertEqual(persisted["accounts"]["rows"][0]["account_label"],
                                     "FUT-JACKSON")
                    self.assertEqual(persisted["positions"]["rows"][0]["instrument_name"],
                                     "Synthetic share")
                    from application.daily_report.sources import read_portfolio_status
                    report = read_portfolio_status()["data"]
                    self.assertEqual(report["account_value"], persisted["accounts"]["rows"][0]["total_portfolio_value"])
                    self.assertEqual(report["retrieved_at"], persisted["last_successful_at"])
                    self.assertEqual(report["working_orders_state"], "UNAVAILABLE")
                    self.assertIsNone(report["unrealised_pnl"])
                    self.assertIsNone(report["margin_used"])
                    self.assertIsNone(report["available_margin"])
                    self.assertIsNone(report["realised_pnl"])
                    self.assertEqual(broker_page.frame(name="data").url,
                                     f"https://{HOST}{HOME}")

                    # Exercise the next scheduled read with a changed valuation.
                    # The collector should reuse the same tab and publish a new receipt.
                    extra = (row(["Account currency:", "ZAR"]) + row(["Portfolio equity:", "R 2,299"])
                             + row(["Cash balance:", "R 81.19"]) + row(["Margin utilised:", "R 37.55"])
                             + row(["Available margin:", "R 193.00"]) + row(["Unrealised P&L:", "R (14.35)"])
                             + row(["Realised P&L:", "R 0.00"]))
                    broker_documents[PORTFOLIO] = portfolio().replace("2,286.89", "2,310.12").replace(
                        "</table>", extra + "</table>")
                    clock = datetime.fromisoformat(persisted["last_attempted_at"])
                    collector._schedule_portfolio(self.queue, clock + timedelta(minutes=5, seconds=1))
                    scheduled, command, kind = next_request(self.queue)
                    self.assertTrue(command["auto"])
                    self.assertEqual(kind, "portfolio")
                    self.assertNotEqual(scheduled.stem, ticket)
                    atomic_json(self.queue.parent / "viewpoint-maintenance.json", {
                        "schema": "viewpoint-maintenance-v1", "phase": "REQUESTED",
                    })
                    self.assertEqual(collector.serve(
                        context, attached_page=broker_page, browser=browser,
                    ), "MAINTENANCE_REQUESTED")
                    receipt = json.loads((self.queue / "portfolio-auto-status.json").read_text(encoding="utf-8"))
                    self.assertEqual(receipt["last_request_id"], scheduled.stem)
                    self.assertEqual(receipt["last_result"], "AVAILABLE")
                    restored = PortfolioSnapshotStore(
                        snapshot_path, source=OST_SOURCE, target_path=target_path,
                    ).read()
                    self.assertGreater(restored["last_successful_at"], persisted["last_successful_at"])
                    refreshed = read_portfolio_status()["data"]
                    self.assertEqual(refreshed["retrieved_at"], restored["last_successful_at"])
                    self.assertEqual(refreshed["account_value"], 2310.12)
                    self.assertEqual(refreshed["cash_balance"], 81.19)
                    self.assertEqual(refreshed["account_equity"], 2299.0)
                    self.assertEqual(refreshed["margin_used"], 37.55)
                    self.assertEqual(refreshed["available_margin"], 193.0)
                    self.assertEqual(refreshed["unrealised_pnl"], -14.35)
                    self.assertEqual(refreshed["realised_pnl"], 0.0)
                    from application.daily_report.email_layout import _portfolio_html, _portfolio_text
                    text = "\n".join(_portfolio_text(refreshed))
                    html = _portfolio_html(refreshed)
                    for view in (text, html):
                        for field in ("Available margin", "Margin used", "Unrealised P", "Realised P", "14.35"):
                            self.assertIn(field, view)
                    page.reload()
                    details.get_by_text("Synthetic share").wait_for()
                    self.assertIn("ZAR 2 310,12", " ".join(details.inner_text().split()))
                    self.assertIn("Unrealised P&L", details.inner_text())
                    self.assertIn("14,35", details.inner_text())
                    self.assertEqual(context.pages, [page, broker_page])
                    self.assertEqual(broker_page.frame(name="data").url, f"https://{HOST}{HOME}")
                finally:
                    context.close()
                    browser.close()
        finally:
            server.shutdown()
            thread.join(timeout=10)
            server.server_close()
