"""Headless local acceptance for the isolated Project B terminal."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from contextlib import nullcontext
import hashlib
import importlib
import json
import os
from pathlib import Path
import sys
import tempfile
from threading import Thread
from urllib.parse import urlsplit
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from project_b_paper import paper_workspace
from application.portfolio_snapshot import (
    PortfolioSnapshotStore, empty_snapshot, merge_observation,
)


FUTURES_STORE = ROOT / "runtime" / "project-b-audit" / "project_b_futures.sqlite3"


def write_synthetic_portfolio_snapshot(path, positions, orders):
    now = datetime.now(timezone.utc)
    stamp = now.isoformat().replace("+00:00", "Z")
    observation = {
        "retrieved_at": stamp,
        "connection_state": "AVAILABLE",
        "accounts": {
            "state": "AVAILABLE",
            "rows": [{"account_id": "synthetic-account-id"}],
        },
        "positions": {"state": "AVAILABLE", "rows": positions},
        "working_orders": {"state": "AVAILABLE", "rows": orders},
    }
    snapshot = merge_observation(
        empty_snapshot(now), observation, attempted_at=now,
    )
    PortfolioSnapshotStore(path).write(snapshot)
    return stamp


def build_isolated_app(folder, snapshot_path):
    isolated = Path(folder)
    os.environ["PYTHON_DOTENV_DISABLED"] = "1"
    os.environ["APP_MODE"] = "DEVELOPMENT"
    os.environ["SQLITE_DB_PATH"] = str(isolated / "swing-dashboard.sqlite3")
    backtest_reports = isolated / "backtest-reports"
    (backtest_reports / "lab").mkdir(parents=True, exist_ok=True)
    os.environ["LOCAL_BACKTEST_REPORT_DIR"] = str(backtest_reports)
    os.environ["PROJECT_B_PORTFOLIO_SNAPSHOT_READ_ONLY_ENABLED"] = "true"
    os.environ["PROJECT_B_PORTFOLIO_SNAPSHOT_PATH"] = str(snapshot_path)
    os.environ.pop("DATABASE_URL", None)
    module = importlib.import_module("app")
    if getattr(module, "_project_b_integrated_test_loaded", False):
        module = importlib.reload(module)
    module._project_b_integrated_test_loaded = True
    app = module.app
    app.config.update(
        TESTING=True,
        PROJECT_B_STORE_PATH=isolated / "synthetic-only.sqlite3",
        PROJECT_B_FUTURES_STORE_PATH=FUTURES_STORE,
    )
    from application import portfolio_snapshot
    portfolio_snapshot.SNAPSHOT_PATH = isolated / "portfolio-default.json"
    from application.strategy_radar import service as radar_service
    radar_service.ROOT = isolated
    if not any(rule.rule == "/favicon.ico" for rule in app.url_map.iter_rules()):
        app.add_url_rule("/favicon.ico", view_func=lambda: ("", 204))
    return app


def main():
    if not FUTURES_STORE.is_file():
        raise FileNotFoundError("The accepted read-only Project B futures store is unavailable.")

    evidence = {
        "server": "127.0.0.1 isolated ephemeral port",
        "browser": "headless Edge with a fresh non-persistent context",
        "native_store": "read-only timeline API; no write route is invoked",
        "synthetic_store": "temporary isolated SQLite; removed at completion",
        "native_modes": [],
        "synthetic_lifecycle": [],
        "risk_assessment": None,
        "frozen_matrix": None,
        "manual_reconciliation": None,
        "worksheet_and_alerts": [],
        "application_restarts": [],
        "integrated_dashboard": {},
        "source_store_sha256_before": hashlib.sha256(FUTURES_STORE.read_bytes()).hexdigest(),
        "source_store_sha256_after": None,
        "page_errors": [],
        "console_errors": [],
        "expected_console_404s": [],
        "expected_console_unavailable": [],
        "request_failures": [],
        "expected_request_cancellations": [],
        "unexpected_http_errors": [],
        "expected_http_errors": [],
        "expected_http_unavailable": [],
        "external_requests": [],
    }

    with tempfile.TemporaryDirectory(prefix="project-b-terminal-") as folder:
        synthetic_opened_local = (
            datetime.now().astimezone() - timedelta(minutes=3)
        ).strftime("%Y-%m-%dT%H:%M")
        synthetic_opened_utc = (
            datetime.fromisoformat(synthetic_opened_local)
            .astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        )
        snapshot_path = Path(folder) / "portfolio-snapshot.json"
        broker_position = {
            "position_id": "synthetic-broker-position",
            "account_id": "synthetic-account-id",
            "instrument_id": "ALSIMN-DEC26.EDM",
            "contract_id": "ALSIMN-DEC26.EDM",
            "direction": "LONG",
            "quantity": 2,
            "entry_price": 100.25,
            "current_price": 100.5,
            "unrealised_pnl": 0.25,
            "margin_allocated": 100.0,
            "opened_at": synthetic_opened_utc,
        }
        broker_orders = [
            {
                "order_id": "synthetic-broker-stop",
                "position_id": "synthetic-broker-position",
                "account_id": "synthetic-account-id",
                "instrument_id": "ALSIMN-DEC26.EDM",
                "order_type": "STOP LOSS",
                "direction": "SELL",
                "quantity": 2,
                "trigger_price": 95.0,
                "status": "WORKING",
            },
            {
                "order_id": "synthetic-broker-target",
                "position_id": "synthetic-broker-position",
                "account_id": "synthetic-account-id",
                "instrument_id": "ALSIMN-DEC26.EDM",
                "order_type": "LIMIT",
                "direction": "SELL",
                "quantity": 2,
                "limit_price": 110.0,
                "status": "WORKING",
            },
        ]
        write_synthetic_portfolio_snapshot(
            snapshot_path, [broker_position], broker_orders,
        )
        app = build_isolated_app(folder, snapshot_path)
        server = make_server("127.0.0.1", 0, app, threaded=True)
        server_thread = Thread(target=server.serve_forever, daemon=True)
        server_thread.start()
        playwright = None
        browser = None
        context = None
        try:
            from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
            from playwright.sync_api import sync_playwright

            playwright = sync_playwright().start()
            with nullcontext(playwright):
                browser = playwright.chromium.launch(channel="msedge", headless=True)
                context = browser.new_context()
                page = context.new_page()
                synthetic_packets = []
                evidence["phase"] = "initial page load"
                page.on("pageerror", lambda error: evidence["page_errors"].append(str(error)))

                def record_console(message):
                    if message.type != "error":
                        return
                    if "status of 404 (NOT FOUND)" in message.text:
                        evidence["expected_console_404s"].append(message.text)
                    elif "status of 503 (SERVICE UNAVAILABLE)" in message.text:
                        evidence["expected_console_unavailable"].append(message.text)
                    else:
                        evidence["console_errors"].append(message.text)

                page.on("console", record_console)
                def record_request_failure(request):
                    failure = {
                        "method": request.method,
                        "url": request.url,
                        "failure": request.failure,
                        "phase": evidence["phase"],
                    }
                    if (
                        request.failure == "net::ERR_ABORTED"
                        and request.url in {
                            origin + "/api/project-b/portfolio-reconciliation",
                            origin + "/api/project-b/alerts",
                        }
                        and evidence["phase"] in {
                            "explicit browser refresh after matched position",
                            "explicit browser refresh after partial close",
                            "explicit browser refresh after full close",
                        }
                    ):
                        evidence["expected_request_cancellations"].append(failure)
                    elif (
                        request.failure == "net::ERR_ABORTED"
                        and request.url.startswith(origin + "/")
                        and evidence["phase"] in {
                            "explicit swing-to-terminal navigation",
                            "explicit terminal-to-swing navigation",
                        }
                    ):
                        evidence["expected_request_cancellations"].append(failure)
                    else:
                        evidence["request_failures"].append(failure)

                page.on("requestfailed", record_request_failure)

                def record_response(response):
                    if (response.status == 200 and
                            "/api/project-b/replay?" in response.url and
                            "instrument=ALMI_FIXTURE" in response.url and
                            evidence["phase"] == "explicit synthetic signal evaluation"):
                        synthetic_packets.append(response.json())
                    if response.status >= 400:
                        error = {
                            "status": response.status,
                            "url": response.url,
                        }
                        if (
                            response.status == 404
                            and (
                                "/api/project-b/positions/" in response.url
                                or "LEGACY_RECOVERY_AS_OF" in response.url
                                and "ALSIMN-DEC26.EDM" in response.url
                            )
                        ):
                            evidence["expected_http_errors"].append(error)
                        elif (
                            response.status == 503
                            and response.url.endswith("/api/v1/local-backtest/research-summary")
                            and response.json().get("state") == "UNAVAILABLE"
                        ):
                            error["state"] = "UNAVAILABLE"
                            evidence["expected_http_unavailable"].append(error)
                        else:
                            evidence["unexpected_http_errors"].append(error)

                page.on("response", record_response)
                origin = f"http://127.0.0.1:{server.server_port}"
                def isolate_browser_network(route):
                        hostname = urlsplit(route.request.url).hostname
                        if hostname not in {"127.0.0.1", "localhost"}:
                            evidence["external_requests"].append(route.request.url)
                            route.abort()
                        else:
                            route.continue_()

                context.route("**/*", isolate_browser_network)
                evidence["phase"] = "integrated swing dashboard load"
                dashboard_response = page.goto(origin + "/", wait_until="domcontentloaded")
                if dashboard_response.status != 200:
                    raise AssertionError("The integrated swing dashboard did not return HTTP 200.")
                page.locator("#market-overview").wait_for()
                dashboard_html = page.content()
                if ("id=\"market-overview\"" not in dashboard_html or
                        "Strategy Radar" not in dashboard_html or
                        "Intraday Terminal" not in dashboard_html or
                        "ALMI paper fills" not in dashboard_html):
                    raise AssertionError(
                        "The integrated swing dashboard or its Project B entry points were missing."
                    )
                evidence["phase"] = "explicit swing-to-terminal navigation"
                page.locator("a.project-b-nav").click()
                page.wait_for_url("**/project-b")
                evidence["phase"] = "integrated Project B journey"
                if "ALMI / ALSI Intraday Terminal" not in page.locator("h1").inner_text():
                    raise AssertionError("The integrated dashboard link did not open Project B.")
                evidence["integrated_dashboard"] = {
                    "swing_workspace": "rendered through app.py with market overview and Strategy Radar",
                    "project_b_entry": "direct dashboard navigation opened the integrated terminal route",
                    "legacy_paper_entry": "preserved separately in the swing dashboard",
                }
                page.locator("#instrument").select_option("ALSI_FIXTURE")
                page.wait_for_function(
                    "() => document.querySelector('#data-state').textContent.includes('ALSI FIXTURE')"
                )
                page.locator("#instrument").select_option("ALMI_FIXTURE")
                page.wait_for_function(
                    "() => document.querySelector('#data-state').textContent.includes('ALMI FIXTURE')"
                )
                page.wait_for_function(
                    "() => document.querySelector('#broker-only-positions').textContent.includes('BROKER_ONLY')"
                )
                page.wait_for_function(
                    "() => document.querySelector('#replay-alerts').textContent.includes('BROKER_POSITION_WITHOUT_OWNER_RECORD')"
                )
                if "BROKER_POSITION_WITHOUT_OWNER_RECORD" not in page.locator("#replay-alerts").inner_text():
                    raise AssertionError("The local alert panel did not show an unassociated broker position.")
                page.locator(
                    '.broker-only-position form[data-action="reconciliation-review"] textarea'
                ).fill("Reviewed synthetic broker-only position; no account or broker change made.")
                page.locator(
                    '.broker-only-position form[data-action="reconciliation-review"] [type="submit"]'
                ).click()
                page.wait_for_function(
                    "() => document.querySelector('#manual-entry-status').textContent.includes('reconciliation review receipt saved')"
                )
                page.wait_for_function(
                    "() => document.querySelector('#broker-only-positions').textContent.includes('Owner-entered local review receipts')"
                )
                page.wait_for_load_state("networkidle")
                synthetic_packets.clear()
                evidence["phase"] = "explicit synthetic signal evaluation"
                with page.expect_response(
                    lambda response: (
                        "/api/project-b/replay?" in response.url
                        and "instrument=ALMI_FIXTURE" in response.url
                    ),
                    timeout=15000,
                ) as synthetic_replay_response_info:
                    page.locator("#evaluate").click()
                if synthetic_replay_response_info.value.status != 200:
                    raise AssertionError("The synthetic replay evaluation did not return HTTP 200.")
                page.wait_for_function(
                    "() => document.querySelector('#replay-alerts').textContent.includes('NEW_DIRECTIONAL_SIGNAL')"
                )
                evidence["phase"] = "integrated Project B journey"
                page.locator("#worksheet-use-signal").click()
                page.locator("#worksheet-stop").fill("1000")
                page.locator("#worksheet-target").fill("1012")
                page.wait_for_function(
                    "() => document.querySelector('#worksheet-result').textContent.includes('2.00:1')"
                )
                if "not a current quote" not in page.locator("#worksheet-result").inner_text():
                    raise AssertionError("The informational worksheet did not label its reference as non-live.")
                observation_local = datetime.now().astimezone().strftime("%Y-%m-%dT%H:%M")
                entry_condition_form = page.locator("#entry-condition-form")
                entry_condition_form.locator('[name="observed_price"]').fill("1004")
                entry_condition_form.locator('[name="observed_at"]').fill(observation_local)
                entry_condition_form.locator('button[value="SATISFIED"]').click()
                page.wait_for_function(
                    "() => document.querySelector('#replay-alerts').textContent.includes('ENTRY_CONDITIONS_SATISFIED')"
                )
                entry_condition_form.locator('[name="observed_price"]').fill("1003")
                entry_condition_form.locator('[name="notes"]').fill("Synthetic invalidation transition.")
                entry_condition_form.locator('button[value="INVALIDATED"]').click()
                page.wait_for_function(
                    "() => document.querySelector('#replay-alerts').textContent.includes('ENTRY_CONDITIONS_INVALIDATED')"
                )
                entry_condition_form.locator('[name="observed_price"]').fill("1004")
                entry_condition_form.locator('[name="notes"]').fill("Synthetic satisfied re-check before test fill.")
                entry_condition_form.locator('button[value="SATISFIED"]').click()
                page.wait_for_function(
                    "() => document.querySelector('#replay-alerts').textContent.includes('ENTRY_CONDITIONS_SATISFIED')"
                )
                evidence["worksheet_and_alerts"].extend([
                    "selected ALSI and ALMI synthetic identities without presenting them as exact live contracts",
                    "signal rationale, entry conditions, source time, and 2.00:1 price-distance worksheet rendered",
                    "owner-entered satisfied and invalidated condition transitions persisted locally",
                    "no broker ticket or external notification was used",
                ])
                if page.locator("#simulate-trade").is_disabled():
                    raise AssertionError("Directional synthetic fixture did not enable its replay-only lifecycle.")
                if len(synthetic_packets) != 1:
                    raise AssertionError("The isolated synthetic replay packet was not captured exactly once.")
                synthetic_packet = synthetic_packets[0]
                signal = synthetic_packet["hypothesis"]["signal"]
                lifecycle = synthetic_packet["lifecycle"]
                first_event = lifecycle["events"][0]
                signal_time = datetime.fromisoformat(signal["event_time"])
                entry_time = datetime.fromisoformat(first_event["time"])
                lifecycle_times = [
                    datetime.fromisoformat(event["time"])
                    for event in lifecycle["events"]
                ]
                if (not signal["available"] or signal["side"] != "LONG" or
                        entry_time <= signal_time or
                        first_event["fill_basis"] != "NEXT_BAR_CLOSE_AFTER_COMPLETION" or
                        lifecycle["monetary_risk"] is not None or
                        lifecycle["status"] != "CLOSED" or
                        lifecycle["exit_reason"] != "PROFIT_TARGET" or
                        lifecycle_times != sorted(lifecycle_times)):
                    raise AssertionError("The synthetic lifecycle violated its signal/entry/exit safeguards.")
                page.locator("#calculate-risk").click()
                risk_text = page.locator("#risk-output").inner_text()
                page.wait_for_function(
                    "() => document.querySelector('#risk-output').textContent.includes('UNAVAILABLE')"
                )
                risk_text = page.locator("#risk-output").inner_text()
                if "no size calculated" not in risk_text or "tick_size_points" not in risk_text:
                    raise AssertionError("Risk sizing proceeded without complete labelled terms: " + risk_text)
                evidence["risk_assessment"] = [
                    "Unavailable until exact contract and all user-supplied assumptions are provided."
                ]
                for selector, value in (
                    ("#assumption-label", "isolated browser test assumption"),
                    ("#assumption-contract", "ALSI-RESEARCH-DEC26"),
                    ("#assumption-expiry", "2026-12-17"),
                    ("#point-value", "10"),
                    ("#tick-size", "0.25"),
                    ("#margin-per-contract", "1000"),
                    ("#stop-points", "1.1"),
                    ("#round-trip-cost", "2"),
                    ("#slippage-ticks", "1"),
                    ("#daily-risk-limit", "250"),
                    ("#daily-risk-used", "0"),
                    ("#capital", "10000"),
                    ("#risk-percent", "1"),
                ):
                    page.locator(selector).fill(value)
                page.locator("#calculate-risk").click()
                page.wait_for_function(
                    "() => document.querySelector('#risk-output').textContent.includes('CALCULATED_RESEARCH_SCENARIO')"
                )
                scenario_text = page.locator("#risk-output").inner_text()
                if "5 whole contract(s)" not in scenario_text or "tick-rounded stop 1.25 points" not in scenario_text:
                    raise AssertionError("Research risk scenario UI disagreed with the checked whole-contract calculation.")
                page.wait_for_function(
                    "() => document.querySelector('#replay-alerts').textContent.includes('RESEARCH_RISK_LIMIT_CLEAR')"
                    " || document.querySelector('#replay-alerts').textContent.includes('RESEARCH_RISK_LIMIT_WARNING')"
                )
                evidence["worksheet_and_alerts"].append(
                    "research scenario emitted a deduplicated local risk-limit state under the supplied assumptions"
                )
                evidence["risk_assessment"].append(
                    "Explicit unverified assumptions calculated five whole contracts with tick-rounded stop and daily-risk display."
                )
                page.locator("#simulate-trade").click()
                page.wait_for_function(
                    "() => document.querySelector('#trade-status').textContent.includes('Saved synthetic')"
                )
                lifecycle_text = page.locator("#lifecycle").inner_text()
                if (page.locator("#trade-status").inner_text().find("CLOSED") < 0 or
                        "SIMULATED ENTRY" not in lifecycle_text or
                        "TRAILING STOP UPDATED" not in lifecycle_text or
                        "PROFIT TARGET" not in lifecycle_text):
                    raise AssertionError("Synthetic position monitoring or simulated exit was not displayed.")
                page.locator("#approve-paper").click()
                page.wait_for_function("() => !document.querySelector('#paper-ticket').hidden")
                if "SIMULATION ONLY" not in page.locator("#paper-ticket").input_value():
                    raise AssertionError("The reviewed note is not clearly simulation-only.")
                page.locator("#save-report").click()
                page.wait_for_function(
                    "() => document.querySelector('#report-status').textContent.includes('Replay report saved')"
                )
                evidence["synthetic_lifecycle"] = [
                    "directional synthetic signal rendered",
                    "signal precedes next-bar-close simulated entry",
                    "illustrative risk sizing correctly unavailable without verified terms",
                    "position persisted to temporary isolated SQLite",
                    "position monitoring and conservative trailing-stop/target exit rendered",
                    "simulation review required before note",
                    "simulation-only note displayed",
                    "report persisted to temporary isolated SQLite",
                    "no broker/order route used",
                ]

                page.locator("#manual-entry-status").wait_for()
                page.locator("#use-selected-signal").click()
                manual_entry = page.locator("#manual-entry-form")
                manual_entry.locator('[name="contract_id"]').select_option("ALSIMN-DEC26.EDM")
                manual_entry.locator('[name="account_ref"]').fill("synthetic-account-id")
                manual_entry.locator('[name="side"]').select_option("LONG")
                manual_entry.locator('[name="quantity"]').fill("2")
                manual_entry.locator('[name="intended_entry_price"]').fill("100")
                manual_entry.locator('[name="executed_entry_price"]').fill("100.25")
                manual_entry.locator('[name="execution_timestamp"]').fill(synthetic_opened_local)
                manual_entry.locator('[name="broker_fill_reference"]').fill("browser-entry-fill")
                manual_entry.locator('[name="intended_stop_loss"]').fill("95")
                manual_entry.locator('[name="target_price"]').fill("110")
                manual_entry.locator('[name="actual_transaction_costs_zar"]').fill("5")
                manual_entry.locator('[name="notes"]').fill("Isolated browser verification only")
                manual_entry.locator('[type="submit"]').click()
                page.wait_for_function(
                    "() => document.querySelector('#manual-entry-status').textContent.includes('Completed fill recorded')"
                )
                page.wait_for_function(
                    "() => document.querySelector('#manual-positions').textContent.includes('100.25') "
                    "&& document.querySelector('#manual-positions').textContent.includes('STALE_HISTORICAL_NOT_LIVE')"
                )
                page.wait_for_function(
                    "() => document.querySelector('#manual-positions').textContent.includes('Portfolio reconciliation: MATCHED') "
                    "&& document.querySelector('#manual-positions').textContent.includes('broker matches advisory Unavailable')"
                )
                page.locator("#manual-positions summary").filter(
                    has_text="Owner-entered local review receipts"
                ).click()
                if "Reviewed synthetic broker-only position" not in page.locator("#manual-positions").inner_text():
                    raise AssertionError("The local review receipt did not follow its broker position into a later match.")
                manual_text = page.locator("#manual-positions").inner_text()
                if ("NOT INDEPENDENTLY BROKER-VERIFIED" not in manual_text or
                        "100.25" not in manual_text or "STALE_HISTORICAL_NOT_LIVE" not in manual_text or
                        "unrealised P&L is unavailable" not in manual_text):
                    raise AssertionError("Owner-entered fill status or stale-price boundary was not visible.")
                evidence["phase"] = "wait before refresh after matched position"
                page.wait_for_load_state("networkidle")
                evidence["phase"] = "explicit browser refresh after matched position"
                page.reload(wait_until="networkidle")
                evidence["phase"] = "verify after refresh after matched position"
                page.wait_for_function(
                    "() => document.querySelector('#manual-positions').textContent.includes('100.25') "
                    "&& document.querySelector('#manual-positions').textContent.includes('NOT INDEPENDENTLY BROKER-VERIFIED')"
                )
                page.wait_for_load_state("networkidle")

                for selector, value in (
                    ("#assumption-label", "isolated browser test assumption"),
                    ("#assumption-contract", "ALSIMN-DEC26.EDM"),
                    ("#assumption-expiry", "2026-12-17"),
                    ("#point-value", "10"),
                    ("#tick-size", "0.25"),
                    ("#margin-per-contract", "1000"),
                    ("#round-trip-cost", "4"),
                    ("#slippage-ticks", "1"),
                    ("#daily-risk-limit", "250"),
                    ("#daily-risk-used", "0"),
                    ("#capital", "10000"),
                    ("#risk-percent", "1"),
                ):
                    page.locator(selector).fill(value)
                page.locator('#manual-positions button[data-action="risk"]').first.click()
                page.wait_for_function(
                    "() => document.querySelector('#manual-entry-status').textContent.includes('Research-only risk scenario saved')"
                )
                page.wait_for_function(
                    "() => document.querySelector('#manual-positions').textContent.includes('CALCULATED_RESEARCH_ESTIMATE')"
                )
                page.locator('.manual-event-form[data-action="advisory"] [name="stop_price"]').fill("97")
                page.locator('.manual-event-form[data-action="advisory"] [name="notes"]').fill("Advisory only")
                page.locator('.manual-event-form[data-action="advisory"] [type="submit"]').click()
                page.wait_for_function(
                    "() => document.querySelector('#manual-entry-status').textContent.includes('Advisory stop saved')"
                )
                page.wait_for_function(
                    "() => document.querySelector('#manual-positions').textContent.includes('Latest advisory stop') "
                    "&& document.querySelector('#manual-positions').textContent.includes('97')"
                )
                page.wait_for_function(
                    "() => document.querySelector('#manual-positions').textContent.includes('broker matches advisory false')"
                )
                page.wait_for_function(
                    "() => document.querySelector('#replay-alerts').textContent.includes('ADVISORY_TRAILING_STOP_UPDATED')"
                )
                write_synthetic_portfolio_snapshot(
                    snapshot_path,
                    [{**broker_position, "quantity": 1, "current_price": 108.0, "unrealised_pnl": 7.75}],
                    [{**broker_orders[0], "quantity": 1}, {**broker_orders[1], "quantity": 1}],
                )
                page.locator('.manual-event-form[data-action="closing"] [name="quantity"]').fill("1")
                page.locator('.manual-event-form[data-action="closing"] [name="executed_exit_price"]').fill("110")
                page.locator('.manual-event-form[data-action="closing"] [name="execution_timestamp"]').fill(
                    (datetime.now().astimezone() - timedelta(minutes=2)).strftime("%Y-%m-%dT%H:%M")
                )
                page.locator('.manual-event-form[data-action="closing"] [name="broker_fill_reference"]').fill("browser-exit-fill-1")
                page.locator('.manual-event-form[data-action="closing"] [name="actual_transaction_costs_zar"]').fill("2")
                page.locator('.manual-event-form[data-action="closing"] [name="exit_reason"]').select_option("TARGET_EXECUTED_MANUALLY")
                page.locator('.manual-event-form[data-action="closing"] [name="notes"]').fill("First partial close")
                page.locator('.manual-event-form[data-action="closing"] [type="submit"]').click()
                page.wait_for_function(
                    "() => document.querySelector('#manual-entry-status').textContent.includes('closing fill recorded')"
                )
                page.wait_for_function(
                    "() => document.querySelector('#manual-positions').textContent.includes('1 remaining / 2 entered')"
                )
                page.wait_for_function(
                    "() => document.querySelector('#manual-positions').textContent.includes('Portfolio reconciliation: MATCHED')"
                )
                if "1 remaining / 2 entered" not in page.locator("#manual-positions").inner_text():
                    raise AssertionError("The partial manual closing fill did not reduce remaining quantity.")
                evidence["phase"] = "wait before refresh after partial close"
                page.wait_for_load_state("networkidle")
                evidence["phase"] = "explicit browser refresh after partial close"
                page.reload(wait_until="networkidle")
                evidence["phase"] = "verify after refresh after partial close"
                page.wait_for_function(
                    "() => document.querySelector('#manual-positions').textContent.includes('current price 108')"
                )
                page.wait_for_load_state("networkidle")
                proximity_form = page.locator('.manual-event-form[data-action="proximity-check"]').first
                proximity_form.locator('[name="threshold_points"]').fill("3")
                proximity_form.locator('[type="submit"]').click()
                page.wait_for_function(
                    "() => document.querySelector('#replay-alerts').textContent.includes('TARGET_PROXIMITY')"
                )
                if "stop or target execution" not in page.locator("#replay-alerts").inner_text():
                    raise AssertionError("The proximity notice did not preserve the no-execution boundary.")
                evidence["worksheet_and_alerts"].append(
                    "fresh broker-reported price triggered owner-threshold target proximity; no execution was inferred"
                )
                write_synthetic_portfolio_snapshot(snapshot_path, [], [])
                page.locator('.manual-event-form[data-action="closing"] [name="executed_exit_price"]').fill("99")
                page.locator('.manual-event-form[data-action="closing"] [name="execution_timestamp"]').fill(
                    (datetime.now().astimezone() - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M")
                )
                page.locator('.manual-event-form[data-action="closing"] [name="broker_fill_reference"]').fill("browser-exit-fill-2")
                page.locator('.manual-event-form[data-action="closing"] [name="exit_reason"]').select_option("MANUAL")
                page.locator('.manual-event-form[data-action="closing"] [name="notes"]').fill("Final manual close")
                page.locator('.manual-event-form[data-action="closing"] [type="submit"]').click()
                page.wait_for_function(
                    "() => document.querySelector('#manual-entry-status').textContent.includes('closing fill recorded')"
                )
                page.wait_for_function(
                    "() => document.querySelector('#manual-positions').textContent.includes('Final journal:')"
                )
                manual_text = page.locator("#manual-positions").inner_text()
                if ("CLOSED" not in manual_text or "Final journal:" not in manual_text or
                        "advisory stop" not in manual_text.lower()):
                    raise AssertionError(
                        "Full close, advisory-stop history, or final journal was not rendered: "
                        + manual_text
                    )
                if ("OWNER_CLOSED_NOT_BROKER_CONFIRMED" not in manual_text or
                        "MISSING_CONFIRMED" in manual_text):
                    raise AssertionError(
                        "A fresh empty snapshot must not be treated as broker confirmation of manual closure or missing protection."
                    )
                evidence["phase"] = "wait before refresh after full close"
                page.wait_for_load_state("networkidle")
                evidence["phase"] = "explicit browser refresh after full close"
                page.reload(wait_until="networkidle")
                evidence["phase"] = "verify after refresh after full close"
                page.wait_for_function(
                    "() => document.querySelector('#manual-positions').textContent.includes('Final journal:')"
                )
                page.wait_for_function(
                    "() => document.querySelector('#replay-alerts').textContent.includes('TARGET_PROXIMITY')"
                )
                page.wait_for_load_state("networkidle")
                evidence["phase"] = "isolated server restart"
                old_port = server.server_port
                server.shutdown()
                server.server_close()
                server_thread.join(timeout=5)
                if server_thread.is_alive():
                    raise AssertionError("The first isolated Flask server did not stop before restart.")
                app = build_isolated_app(folder, snapshot_path)
                server = make_server("127.0.0.1", old_port, app, threaded=True)
                server_thread = Thread(target=server.serve_forever, daemon=True)
                server_thread.start()
                page.goto(f"http://127.0.0.1:{server.server_port}/project-b", wait_until="networkidle")
                page.wait_for_function(
                    "() => document.querySelector('#manual-positions').textContent.includes('Final journal:')"
                )
                page.wait_for_function(
                    "() => document.querySelector('#replay-alerts').textContent.includes('TARGET_PROXIMITY')"
                )
                page.wait_for_function(
                    "() => document.querySelector('#replay-journal').textContent.includes('synthetic replay only')"
                )
                evidence["phase"] = "native historical replay"
                evidence["application_restarts"].append(
                    "fresh Flask application/server instance restarted on the same isolated SQLite and synthetic snapshot files; journal, owner position and local alerts survived"
                )
                evidence["manual_reconciliation"] = [
                    "synthetic research signal and reference carried into an owner-entered post-fill record",
                    "exact ALMI contract, whole quantity, intended/actual entry, timestamp, costs, stop and target persisted",
                    "owner-entered and not independently broker-verified status rendered",
                    "owner-entered record survived a browser refresh",
                    "research-assumption fill risk saved without actual-account claim",
                    "retained historical close shown as stale/non-live; unrealised P&L withheld",
                    "advisory trailing stop recorded without a broker-order change",
                    "partial and full manual closing fills updated remaining quantity",
                    "final journal rendered; no broker action route used",
                    "synthetic PortfolioSnapshotStore match, working orders and broker-reported price/P&L displayed",
                    "partial owner close matched updated broker quantity without replacing the ledger",
                    "confirmed empty snapshot did not assert a broker-confirmed close",
                    "owner-entered local review receipt remained advisory and followed the broker identity",
                ]

                page.locator("#instrument").select_option("ALSI-DEC26.EDM")
                page.wait_for_function(
                    "() => document.querySelector('#chart-note').textContent.includes('aggregated from native 5m bars')"
                    " || document.querySelector('#chart-note').textContent.includes('displayed candle is native at this interval')"
                )
                if page.locator("#timeframe").input_value() != "30m":
                    raise AssertionError("Native ALSI did not retain the 30-minute display default.")
                alsi_note = page.locator("#chart-note").inner_text()
                if "aggregated from native 5m bars" in alsi_note:
                    if any(page.locator(f'#timeframe option[value="{value}"]').is_disabled()
                           for value in ("5m", "15m", "30m")):
                        raise AssertionError("Native five-minute ALSI source disabled a supported display interval.")
                    page.locator("#timeframe").select_option("5m")
                    page.wait_for_function(
                        "() => document.querySelector('#chart-note').textContent.includes('displayed candle is native at this interval')"
                    )
                    page.locator("#timeframe").select_option("30m")
                    page.wait_for_function(
                        "() => document.querySelector('#chart-note').textContent.includes('aggregated from native 5m bars')"
                    )
                elif (not page.locator('#timeframe option[value="5m"]').is_disabled()
                      or not page.locator('#timeframe option[value="15m"]').is_disabled()
                      or page.locator('#timeframe option[value="30m"]').is_disabled()):
                    raise AssertionError("Native thirty-minute ALSI source left smaller display intervals enabled.")
                page.wait_for_function(
                    "() => document.querySelector('#contract-reference').textContent.includes('PUBLIC REFERENCES ONLY')"
                )
                contract_reference_text = page.locator("#contract-reference").inner_text()
                if ("10 ZAR/point" not in contract_reference_text or
                        "tick size/value unknown" not in contract_reference_text or
                        "all-in cost unavailable" not in contract_reference_text):
                    raise AssertionError(
                        "The terminal did not expose dated public reference limitations: "
                        + contract_reference_text
                    )
                evidence["worksheet_and_alerts"].append(
                    "exact retained ALSI contract displayed public point-value/margin references, unknown tick and incomplete all-in costs; no values were inserted into account sizing"
                )

                page.locator("#instrument").select_option("ALSI-DEC26.EDM")
                page.wait_for_function(
                    "() => document.querySelector('#data-state').textContent.includes('LATEST_RETAINED')"
                )
                if page.locator("#simulate-trade").is_enabled():
                    raise AssertionError("Native historical replay unexpectedly enabled a paper position write.")
                page.locator("#evaluate").click()
                page.wait_for_function(
                    "() => document.querySelector('#signal-details').textContent.includes('Rationale:')"
                )
                if "Rationale:" not in page.locator("#signal-details").inner_text():
                    raise AssertionError("Native evaluation rationale is not displayed.")
                if "Entry conditions:" not in page.locator("#signal-details").inner_text():
                    raise AssertionError("Native entry conditions are not displayed.")
                page.wait_for_function(
                    "() => document.querySelector('#replay-alerts').textContent.includes('STALE_MARKET_DATA')"
                )
                if "not a current market observation" not in page.locator("#replay-alerts").inner_text():
                    raise AssertionError("Historical data was not labelled as stale/non-live in local alerts.")
                evidence["native_modes"].append({
                    "mode": "LATEST_RETAINED",
                    "data_state": "rendered",
                    "instrument": "ALSI-DEC26.EDM",
                    "signal_and_conditions": "rendered",
                    "position_writes": "disabled",
                })

                page.locator("#replay-mode").select_option("ACQUISITION_AS_OF")
                page.wait_for_function(
                    "() => document.querySelector('#data-state').textContent.includes('CUTOFF_REQUIRED')"
                )
                evidence["native_modes"].append({
                    "mode": "ACQUISITION_AS_OF",
                    "without_cutoff": "clear validation prompt; no invalid request",
                })
                page.locator("#decision-cutoff").fill("2026-12-08T12:16:00Z")
                page.locator("#decision-cutoff").press("Tab")
                page.wait_for_function(
                    "() => document.querySelector('#data-state').textContent.includes('ACQUISITION_AS_OF')"
                )
                evidence["native_modes"].append({
                    "mode": "ACQUISITION_AS_OF",
                    "cutoff_utc": "2026-12-08T12:16:00Z",
                    "data_state": "rendered",
                    "instrument": "ALSI-DEC26.EDM",
                })

                page.locator("#replay-mode").select_option("LEGACY_RECOVERY_AS_OF")
                page.wait_for_function(
                    "() => document.querySelector('#data-state').textContent.includes('LEGACY_RECOVERY_AS_OF')"
                    " || document.querySelector('#data-state').textContent.includes('UNAVAILABLE')"
                )
                evidence["native_modes"].append({
                    "mode": "LEGACY_RECOVERY_AS_OF",
                    "cutoff_utc": "2026-12-08T12:16:00Z",
                    "data_state": page.locator("#data-state").inner_text(),
                })

                page.locator("#instrument").select_option("ALSIMN-DEC26.EDM")
                if page.locator("#timeframe").input_value() != "30m":
                    raise AssertionError("Native ALMI did not retain the 30-minute display default.")
                page.wait_for_function(
                    "() => document.querySelector('#data-state').textContent.includes('LEGACY_RECOVERY_AS_OF')"
                    " || document.querySelector('#data-state').textContent.includes('UNAVAILABLE')"
                )
                if "UNAVAILABLE" in page.locator("#data-state").inner_text():
                    pass
                else:
                    page.wait_for_function(
                        "() => document.querySelector('#chart-note').textContent.includes('aggregated from native 5m bars')"
                        " || document.querySelector('#chart-note').textContent.includes('displayed candle is native at this interval')"
                    )
                    almi_note = page.locator("#chart-note").inner_text()
                    if "aggregated from native 5m bars" in almi_note:
                        if any(page.locator(f'#timeframe option[value="{value}"]').is_disabled()
                               for value in ("5m", "15m", "30m")):
                            raise AssertionError("Native five-minute ALMI source disabled a supported display interval.")
                    elif (not page.locator('#timeframe option[value="5m"]').is_disabled()
                          or not page.locator('#timeframe option[value="15m"]').is_disabled()
                          or page.locator('#timeframe option[value="30m"]').is_disabled()):
                        raise AssertionError("Native thirty-minute ALMI source left smaller display intervals enabled.")
                if "ALSI" in page.locator("#signal-lineage").inner_text():
                    raise AssertionError("The ALMI view displayed cross-instrument signal inputs.")
                evidence["native_modes"].append({
                    "mode": "LEGACY_RECOVERY_AS_OF",
                    "cutoff_utc": "2026-12-08T12:16:00Z",
                    "instrument": "ALSIMN-DEC26.EDM",
                    "data_state": page.locator("#data-state").inner_text(),
                })

                matrix_responses = []

                def record_matrix_response(response):
                    if "/api/project-b/hypothesis-matrix?" in response.url:
                        matrix_responses.append({
                            "status": response.status,
                            "body": response.json() if response.status == 200 else None,
                        })

                page.on("response", record_matrix_response)
                page.locator("#matrix-replay-mode").select_option("LATEST_RETAINED")
                page.locator("#matrix-instrument").select_option("ALL")
                try:
                    with page.expect_response(
                        lambda response: "/api/project-b/hypothesis-matrix?" in response.url,
                        timeout=180000,
                    ) as matrix_response_info:
                        page.locator("#load-matrix").click()
                except PlaywrightTimeoutError as exc:
                    matrix_state = page.evaluate("""() => ({
                        url: location.href,
                        buttonDisabled: document.querySelector('#load-matrix')?.disabled,
                        buttonText: document.querySelector('#load-matrix')?.textContent,
                        mode: document.querySelector('#matrix-replay-mode')?.value,
                        instrument: document.querySelector('#matrix-instrument')?.value,
                        status: document.querySelector('#matrix-status')?.textContent,
                        pageErrors: window.__browserAcceptanceErrors || [],
                    })""")
                    raise AssertionError(
                        "The matrix control did not issue its summary request: "
                        + json.dumps({
                            "state": matrix_state,
                            "page_errors": evidence["page_errors"],
                            "console_errors": evidence["console_errors"],
                        })
                    ) from exc
                matrix_response = matrix_response_info.value
                if matrix_response.status != 200:
                    raise AssertionError(
                        "The read-only matrix summary request returned HTTP "
                        + str(matrix_response.status)
                        + ": "
                        + matrix_response.text()
                    )
                page.wait_for_function(
                    "() => document.querySelector('#matrix-body').querySelectorAll('tr').length > 0",
                    timeout=180000,
                )
                if len(matrix_responses) != 1 or matrix_responses[0]["status"] != 200:
                    raise AssertionError("The read-only matrix summary request did not return exactly once.")
                matrix_body = matrix_responses[0]["body"]
                if "evaluations" in matrix_body or not matrix_body["summaries"]:
                    raise AssertionError("The matrix exposed raw evaluation rows or no summaries.")
                if not any(row["contract_id"] == "ALSI-DEC26.EDM" for row in matrix_body["summaries"]):
                    raise AssertionError("ALSI frozen hypotheses were missing from the matrix.")
                if not any(row["contract_id"] == "ALSIMN-DEC26.EDM" for row in matrix_body["summaries"]):
                    raise AssertionError("ALMI frozen hypotheses were missing from the matrix.")
                expected_hypotheses = {
                    "opening_range_breakout", "vwap_trend_continuation",
                    "impulse_long", "impulse_short",
                }
                for contract_id in ("ALSI-DEC26.EDM", "ALSIMN-DEC26.EDM"):
                    base_hypotheses = {
                        row["hypothesis_id"]
                        for row in matrix_body["summaries"]
                        if row["contract_id"] == contract_id and not row.get("variant")
                    }
                    if base_hypotheses != expected_hypotheses:
                        raise AssertionError(
                            f"The frozen comparison omitted hypotheses for {contract_id}."
                        )
                page.locator("#matrix-body button[data-evaluation-id]").first.click()
                page.wait_for_function(
                    "() => document.querySelector('#matrix-detail').textContent.includes('Selection cutoff (UTC)')"
                )
                detail_text = page.locator("#matrix-detail").inner_text()
                if "revision" not in detail_text.lower() or "Point-in-time claim" not in detail_text:
                    raise AssertionError("Matrix detail omitted cutoff or revision/availability limitations.")
                evidence["frozen_matrix"] = {
                    "summary_rows": len(matrix_body["summaries"]),
                    "summary_only_response": True,
                    "alsi_and_almi_comparison": "rendered",
                    "bounded_detail": "rendered with decision cutoff, revision clocks and limitations",
                    "base_hypotheses_per_contract": sorted(expected_hypotheses),
                }
                for mode in ("ACQUISITION_AS_OF", "LEGACY_RECOVERY_AS_OF"):
                    page.locator("#matrix-replay-mode").select_option(mode)
                    page.locator("#load-matrix").click()
                    page.wait_for_function(
                        "(mode) => document.querySelector('#matrix-caption').textContent.includes(mode)",
                        arg=mode,
                    )
                if [item["status"] for item in matrix_responses] != [200, 200, 200]:
                    raise AssertionError("A frozen matrix replay mode did not return HTTP 200.")
                evidence["frozen_matrix"]["modes"] = [
                    "LATEST_RETAINED", "ACQUISITION_AS_OF", "LEGACY_RECOVERY_AS_OF",
                ]
                evidence["phase"] = "matrix verification complete"

                evidence["phase"] = "explicit terminal-to-swing navigation"
                page.locator('a[href="/"]').click()
                page.wait_for_url(origin + "/")
                evidence["phase"] = "integrated swing return"
                if ("id=\"market-overview\"" not in page.content() or
                        "Strategy Radar" not in page.content()):
                    raise AssertionError("Returning from Project B did not restore the swing dashboard.")
                evidence["phase"] = "explicit swing-to-terminal navigation"
                page.locator("a.project-b-nav").click()
                page.wait_for_url("**/project-b")
                evidence["phase"] = "integrated Project B return"
                page.wait_for_function(
                    "() => document.querySelector('#manual-positions').textContent.includes('Final journal:')"
                )
                evidence["integrated_dashboard"]["return_navigation"] = (
                    "returned to swing workspace and back to Project B without losing the persisted journal"
                )
                page.wait_for_load_state("networkidle")

                evidence["source_store_sha256_after"] = hashlib.sha256(
                    FUTURES_STORE.read_bytes()
                ).hexdigest()
                if evidence["source_store_sha256_before"] != evidence["source_store_sha256_after"]:
                    raise AssertionError("Read-only matrix/browser verification changed the retained store.")

                if (evidence["page_errors"] or evidence["console_errors"] or
                        evidence["request_failures"] or
                        evidence["external_requests"] or
                        len(evidence["expected_console_404s"]) != len(evidence["expected_http_errors"]) or
                        len(evidence["expected_console_unavailable"]) != len(evidence["expected_http_unavailable"])):
                    raise AssertionError(
                        "The headless terminal reported browser/runtime errors: "
                        + json.dumps({
                            "page_errors": evidence["page_errors"],
                            "console_errors": evidence["console_errors"],
                            "expected_console_404s": evidence["expected_console_404s"],
                            "expected_console_unavailable": evidence["expected_console_unavailable"],
                            "expected_http_errors": evidence["expected_http_errors"],
                            "expected_http_unavailable": evidence["expected_http_unavailable"],
                            "unexpected_http_errors": evidence["unexpected_http_errors"],
                            "request_failures": evidence["request_failures"],
                            "external_requests": evidence["external_requests"],
                            "expected_request_cancellations": evidence["expected_request_cancellations"],
                        })
                    )
                if evidence["unexpected_http_errors"]:
                    raise AssertionError(
                        "The headless terminal returned unexpected HTTP errors: "
                        + json.dumps(evidence["unexpected_http_errors"])
                    )
        finally:
            try:
                if context is not None:
                    context.close()
            finally:
                try:
                    if browser is not None and browser.is_connected():
                        browser.close()
                finally:
                    try:
                        if playwright is not None:
                            playwright.stop()
                    finally:
                        server.shutdown()
                        server.server_close()
                        server_thread.join(timeout=5)

    evidence["server_stopped"] = not server_thread.is_alive()
    evidence["temporary_synthetic_store_removed"] = True
    print(json.dumps(evidence, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
