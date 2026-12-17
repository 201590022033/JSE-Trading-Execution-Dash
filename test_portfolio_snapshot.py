import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from flask import Flask

from application.daily_report.email_layout import render_email
from application.daily_report.portfolio_contract import clean_portfolio_status
from application.daily_report.sources import read_portfolio_status
from application.portfolio_snapshot import (
    OST_SOURCE, OST_SNAPSHOT_PATH, PortfolioSnapshotStore, empty_snapshot, freshness, merge_observation,
    ost_account_key, ost_portfolio_target, portfolio_account_key,
)
from application.strategy_radar.ost_portfolio import snapshot_observation
from application.strategy_radar.intraday_store import SAST
from application.strategy_radar.viewpoint_collector import ViewPointCollector
from application.strategy_radar.viewpoint_export_coord import next_request
from application.strategy_radar.viewpoint_portfolio import extract_portfolio_tables
from connected_accounts import connected_snapshot
from connected_portfolio_api import create_connected_blueprint


NOW = datetime(2026, 12, 8, 6, 0, tzinfo=timezone.utc)
EXPECTED_PORTFOLIO = "0099887766.FUT-TEST"


class Table:
    def __init__(self, rows, visible=True, *, name='', scope=None, incomplete=False):
        self.data = dict(rows=rows, name=name, scope=scope, incomplete=incomplete)
        self.visible = visible


class PortfolioPage:
    def __init__(self, tables):
        self.tables = tables

    def evaluate(self, _dom_reader):
        return [table.data for table in self.tables if table.visible]


class PortfolioSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "snapshot.json"
        self.store = PortfolioSnapshotStore(self.path)
        self.ost_root = Path(self.tmp.name) / "ost"
        self.ost_path = self.ost_root / "ost-snapshot.json"
        self.ost_target_path = self.ost_root / "target.json"
        self.ost_root.mkdir()
        self.ost_target_path.write_text(json.dumps({"portfolio_id": "FUT-JACKSON"}),
                                        encoding="utf-8")
        self.ost_store = PortfolioSnapshotStore(
            self.ost_path, source=OST_SOURCE, target_path=self.ost_target_path,
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_ost_target_reads_optional_pin_and_rejects_invalid_configuration(self):
        self.assertEqual(ost_portfolio_target(self.ost_target_path), ("FUT-JACKSON", None))
        pin = "a" * 64
        self.ost_target_path.write_text(json.dumps({
            "portfolio_id": "1234567.FUT-JACKSON", "ost_label_sha256": pin,
        }), encoding="utf-8")
        self.assertEqual(ost_portfolio_target(self.ost_target_path), ("1234567.FUT-JACKSON", pin))
        for invalid in ("", "A" * 64, "z" * 64, 42):
            self.ost_target_path.write_text(json.dumps({
                "portfolio_id": "1234567.FUT-JACKSON", "ost_label_sha256": invalid,
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "PORTFOLIO_TARGET_INVALID"):
                ost_portfolio_target(self.ost_target_path)

    def fixture_page(self):
        account = Table([
            ["Account Number", "0099887766"],
            ["Currency", "ZAR"],
            ["Account Balance", "(R 1,250.50)"],
            ["Cash Balance", "ZAR 0.00"],
            ["Available Funds", "R 10,000.00"],
            ["Daily P&L", "-R 25.00"],
            ["As of", "2026-12-08T07:59:00+02:00"],
            ["Cash balance summary", "must not match"],
        ])
        positions = Table([
            ["Instrument ID", "Instrument Name", "Type", "Contract ID",
             "Contract Expiry", "Direction", "Quantity", "Average Entry Price",
             "Current Price", "Unrealised P&L", "Currency", "Price Unit", "Status"],
            ["ALSI", "ALSI Index", "Futures", "ALSI-DEC26.EDM", "2026-12-17",
             "SHORT", "1", "101,500", "101,250", "250", "ZAR", "index points", "OPEN"],
        ])
        orders = Table([
            ["Order ID", "Instrument ID", "Order Type", "Direction", "Quantity",
             "Trigger Price", "Limit Price", "Status", "Updated At"],
            ["order-1", "ALSI", "STOP", "BUY", "1", "101,700", "101,710",
             "WORKING", "2026-12-08T07:58:00+02:00"],
        ])
        hidden = Table([["Available Funds", "R 999999"]], visible=False)
        return PortfolioPage([account, positions, orders, hidden])

    def ost_observation(self, now, *, portfolio_value=25000, available_funds=10000,
                        holdings=True, positions_state="AVAILABLE"):
        position_rows = ([{
            "ticker": "ALSI", "instrument_name": "ALSI Index", "currency": "ZAR",
            "quantity": 1, "pending_quantity": 0, "unit_cost": 101500,
            "total_cost": 101500, "previous_close_or_mtm": 101250,
            "current_or_bid_price": 101300, "current_value": 101300,
            "daily_price_change": 50, "daily_change_percent": 0.05,
            "daily_pnl": 50, "total_price_change": -200,
            "total_change_percent": -0.2, "total_pnl": -200,
            "initial_margin": 5000, "portfolio_weight_percent": 4.05,
            "current_price_basis": "CURRENT_OR_BID",
        }] if holdings else [])
        return snapshot_observation({
            "ok": True, "source": "Standard Bank OST",
            "account_key": "OST-0123456789abcdef", "account_label": "FUT-JACKSON",
            "currency": "ZAR", "retrieved_at": now.isoformat(),
            "broker_valuation_at": now.isoformat(), "worksheet_restored": True,
            "summary": {
                "portfolio_value": portfolio_value, "jset_cash_balance": 1402.7,
                "total_cash": 1500.1, "available_trading_funds": available_funds,
                "derivatives_initial_margin": 5000,
                "daily_derivatives_pnl": -9.45,
                "available_before_auto_close_out": 1412.9,
            },
            "holdings": position_rows,
            "positions_state": positions_state,
            "positions_reason": None if positions_state == "AVAILABLE" else "OST_POSITIONS_EMPTY_UNCONFIRMED",
        })

    def write_ost_snapshot(self, now, **kwargs):
        observation = self.ost_observation(now, **kwargs)
        snapshot = merge_observation(
            empty_snapshot(now, source=OST_SOURCE), observation,
            attempted_at=now, source=OST_SOURCE,
        )
        return self.ost_store.write(snapshot)

    def test_scoped_labels_keep_zero_currency_negative_and_contract_units(self):
        observation = extract_portfolio_tables(
            self.fixture_page(), retrieved_at=NOW,
        )
        self.assertEqual(observation["accounts"]["state"], "AVAILABLE")
        account = observation["accounts"]["rows"][0]
        self.assertEqual(account["cash_balance"], 0)
        self.assertEqual(account["account_balance"], -1250.5)
        self.assertEqual(account["available_funds"], 10000)
        self.assertEqual(account["daily_pnl"], -25)
        self.assertEqual(account["currency"], "ZAR")
        self.assertNotEqual(account["account_id"], "0099887766")
        position = observation["positions"]["rows"][0]
        self.assertEqual(position["contract_id"], "ALSI-DEC26.EDM")
        self.assertEqual(position["quantity"], 1)
        self.assertEqual(position["unrealised_pnl"], 250)
        self.assertEqual(position["price_unit"], "index points")
        self.assertEqual(observation["working_orders"]["rows"][0]["trigger_price"], 101700)
        self.assertEqual(observation["working_orders"]["rows"][0]["order_id"], "order-1")

    def test_unrelated_label_and_invisible_tables_do_not_supply_balances(self):
        page = PortfolioPage([
            Table([["Cash balance summary", "R 99"], ["Available to invest today", "R 88"]]),
            Table([["Account Balance", "R 999"]], visible=False),
        ])
        observation = extract_portfolio_tables(page, retrieved_at=NOW)
        self.assertEqual(observation["accounts"]["state"], "UNAVAILABLE")
        self.assertEqual(observation["accounts"]["rows"], [])
        self.assertEqual(observation["positions"]["state"], "UNAVAILABLE")

    def test_selected_account_identity_must_be_unambiguous(self):
        page = PortfolioPage([Table([
            ["Account Number", "0099887766"],
            ["Account ID", "account-2"],
            ["Currency", "ZAR"],
            ["Available Funds", "R 10,000.00"],
        ])])
        observation = extract_portfolio_tables(page, retrieved_at=NOW)
        self.assertEqual(observation["accounts"]["state"], "PARTIAL")
        self.assertEqual(observation["accounts"]["reason"], "ACCOUNT_SELECTION_AMBIGUOUS")
        self.assertNotIn("account_id", observation["accounts"]["rows"][0])

    def test_explicit_account_number_takes_precedence_over_generic_account_label(self):
        page = PortfolioPage([Table([
            ["Account", "Trading account"],
            ["Account Number", "0099887766"],
            ["Currency", "ZAR"],
            ["Available Funds", "R 10,000.00"],
        ])])
        observation = extract_portfolio_tables(page, retrieved_at=NOW)
        account = observation["accounts"]["rows"][0]
        self.assertEqual(observation["accounts"]["state"], "AVAILABLE")
        self.assertTrue(account["account_id"].startswith("SB-"))
        self.assertEqual(account["account_label"], "Standard Bank account")

    def test_empty_positions_and_orders_require_explicit_confirmation(self):
        confirmed = extract_portfolio_tables(PortfolioPage([
            Table([["Account Number", "0099887766"], ["Available Funds", "R 10,000"]]),
            Table([["Instrument", "Quantity"], ["No open positions"]]),
            Table([["Order ID", "Instrument", "Status"], ["No working orders"]]),
        ]), retrieved_at=NOW)
        self.assertEqual(confirmed["positions"]["state"], "AVAILABLE")
        self.assertEqual(confirmed["positions"]["rows"], [])
        self.assertEqual(confirmed["working_orders"]["state"], "AVAILABLE")
        self.assertEqual(confirmed["working_orders"]["rows"], [])

        uncollected = extract_portfolio_tables(PortfolioPage([
            Table([["Account Number", "0099887766"], ["Available Funds", "R 10,000"]]),
            Table([["Instrument", "Quantity"]]),
        ]), retrieved_at=NOW)
        self.assertEqual(uncollected["positions"]["state"], "PARTIAL")
        self.assertEqual(uncollected["positions"]["rows"], [])

    def test_order_headers_classify_once_and_duplicate_order_ids_are_deduplicated(self):
        order = ["order-1", "ALSI", "1", "WORKING"]
        page = PortfolioPage([
            Table([["Portfolio ID", EXPECTED_PORTFOLIO], ["Cash Balance", "ZAR 0.00"]]),
            Table([["Order ID", "Instrument", "Quantity", "Status"], order, order,
                   ["order-filled", "ALMI", "1", "FILLED"]]),
            Table([["Instrument", "Quantity"], ["ALSI", "1"]], name="Trade History"),
        ])
        result = extract_portfolio_tables(page, retrieved_at=NOW,
                                          expected_portfolio_id=EXPECTED_PORTFOLIO)
        self.assertTrue(result["account_verified"])
        self.assertEqual(result["positions"]["state"], "UNAVAILABLE")
        self.assertEqual(len(result["working_orders"]["rows"]), 1)

    def test_wrong_account_never_publishes_and_switch_requires_row_or_grid_scope(self):
        wrong = PortfolioPage([
            Table([["Portfolio ID", EXPECTED_PORTFOLIO + "-OTHER"], ["Cash Balance", "R 999"]]),
        ])
        result = extract_portfolio_tables(wrong, retrieved_at=NOW,
                                          expected_portfolio_id=EXPECTED_PORTFOLIO)
        self.assertEqual(result["reason"], "PORTFOLIO_ACCOUNT_NOT_VERIFIED")
        self.assertFalse(result["account_verified"])
        self.assertEqual(result["accounts"]["rows"], [])
        page = PortfolioPage([
            Table([["Portfolio ID", EXPECTED_PORTFOLIO], ["Cash Balance", "R 100"]]),
            Table([["Instrument", "Quantity", "Account"], ["ALSI", "1", "other-account"]]),
            Table([["Instrument", "Quantity"], ["ALMI", "2"]]),
        ])
        result = extract_portfolio_tables(page, retrieved_at=NOW,
                                          expected_portfolio_id=EXPECTED_PORTFOLIO,
                                          after_account_switch=True)
        self.assertEqual(result["positions"]["state"], "PARTIAL")
        self.assertEqual(result["positions"]["rows"], [])
        self.assertEqual(result["accounts"]["rows"][0]["cash_balance"], 100)

    def test_verified_store_retains_same_account_history_only_and_rejects_legacy(self):
        def observation(account_id, position_grid=None, *, time=NOW):
            account = Table([["Portfolio ID", account_id], ["Cash Balance", "R 100"]])
            page = PortfolioPage([account] + ([position_grid] if position_grid else []))
            return extract_portfolio_tables(page, retrieved_at=time, expected_portfolio_id=account_id)

        target_path = self.path.with_name("target.json")
        target_path.write_text(json.dumps({"portfolio_id": EXPECTED_PORTFOLIO}), encoding="utf-8")
        legacy = merge_observation(empty_snapshot(NOW), extract_portfolio_tables(
            self.fixture_page(), retrieved_at=NOW))
        self.store.write(legacy)
        self.assertEqual(self.store.report_status(NOW)["reason"], "PORTFOLIO_ACCOUNT_NOT_VERIFIED")
        original = merge_observation(empty_snapshot(NOW), observation(
            EXPECTED_PORTFOLIO, Table([["Instrument", "Quantity"], ["ALSI", "1"]])))
        self.store.write(original)
        self.assertTrue(self.store.read()["account_verified"])
        later = NOW + timedelta(seconds=10)
        same = merge_observation(self.store.read(), observation(EXPECTED_PORTFOLIO, time=later))
        self.store.write(same)
        section = self.store.report_status(later)["positions"]
        self.assertEqual(section["rows"][0]["instrument_name"], "ALSI")
        self.assertEqual(section["last_successful_at"], NOW.isoformat())
        self.assertEqual(section["freshness"], "STALE")
        new_account = "1122334455.FUT-TEST-02"
        changed = merge_observation(self.store.read(), observation(new_account, time=later))
        self.assertEqual(changed["account_id"], portfolio_account_key(new_account))
        self.assertEqual(changed["positions"]["rows"], [])

    def test_ost_store_rejects_mismatched_or_cross_account_snapshot_rows(self):
        now = NOW
        snapshot = merge_observation(
            empty_snapshot(now, source=OST_SOURCE), self.ost_observation(now),
            attempted_at=now, source=OST_SOURCE,
        )
        wrong = json.loads(json.dumps(snapshot))
        wrong["accounts"]["rows"][0]["account_label"] = "OTHER-PORTFOLIO"
        with self.assertRaisesRegex(ValueError, "PORTFOLIO_ACCOUNT_NOT_VERIFIED"):
            self.ost_store.write(wrong)
        wrong = json.loads(json.dumps(snapshot))
        wrong["positions"]["rows"][0]["account_id"] = "OST-other"
        with self.assertRaisesRegex(ValueError, "PORTFOLIO_ACCOUNT_NOT_VERIFIED"):
            self.ost_store.write(wrong)
        self.assertFalse(self.ost_path.exists())

    def test_ost_composite_target_checks_number_and_label_on_write_and_restart(self):
        self.ost_target_path.write_text(
            json.dumps({"portfolio_id": "1234567.FUT-JACKSON"}), encoding="utf-8")
        observation = self.ost_observation(NOW)
        key = ost_account_key("1234567")
        observation["account_id"] = key
        for section in ("accounts", "positions"):
            observation[section]["rows"][0]["account_id"] = key
        snapshot = merge_observation(empty_snapshot(NOW, source=OST_SOURCE), observation,
                                     attempted_at=NOW, source=OST_SOURCE)
        self.ost_store.write(snapshot)
        restarted = PortfolioSnapshotStore(self.ost_path, source=OST_SOURCE)
        self.assertEqual(restarted.read()["account_id"], key)
        self.assertNotIn("1234567", self.ost_path.read_text(encoding="utf-8"))
        self.assertEqual(restarted.record_attempt(now=NOW, reason="AUTHENTICATION_REQUIRED")
                         ["freshness"], "STALE")
        original = self.ost_path.read_bytes()
        for target in ("1234568.FUT-JACKSON", "1234567.OTHER"):
            self.ost_target_path.write_text(json.dumps({"portfolio_id": target}), encoding="utf-8")
            blocked = restarted.read()
            self.assertEqual(blocked["reason"], "PORTFOLIO_ACCOUNT_NOT_VERIFIED")
            self.assertFalse(blocked["positions"]["rows"])
            with self.assertRaisesRegex(ValueError, "PORTFOLIO_ACCOUNT_NOT_VERIFIED"):
                restarted.write(snapshot)
            self.assertEqual(self.ost_path.read_bytes(), original)

    def test_ost_and_viewpoint_snapshots_remain_source_separated(self):
        now = NOW
        viewpoint = merge_observation(
            empty_snapshot(now), extract_portfolio_tables(self.fixture_page(), retrieved_at=now),
            attempted_at=now,
        )
        self.store.write(viewpoint)
        self.write_ost_snapshot(now)
        reread_viewpoint = PortfolioSnapshotStore(self.path).read()
        reread_ost = PortfolioSnapshotStore(
            self.ost_path, source=OST_SOURCE, target_path=self.ost_target_path,
        ).read()
        self.assertEqual(reread_viewpoint["source"], "Standard Bank ViewPoint")
        self.assertEqual(reread_viewpoint["accounts"]["rows"][0]["account_label"],
                         "Standard Bank account")
        self.assertEqual(reread_ost["source"], OST_SOURCE)
        self.assertEqual(reread_ost["accounts"]["rows"][0]["account_label"], "FUT-JACKSON")
        self.assertNotEqual(self.store.path, self.ost_store.path)

    def test_atomic_snapshot_partial_failure_and_last_known_rows(self):
        observed = extract_portfolio_tables(self.fixture_page(), retrieved_at=NOW)
        first = merge_observation(empty_snapshot(NOW), observed, attempted_at=NOW)
        self.store.write(first)
        reread = self.store.read()
        self.assertEqual(reread["accounts"]["rows"][0]["cash_balance"], 0)
        self.assertEqual(freshness(reread, NOW + timedelta(minutes=5)), "FRESH")
        later = NOW + timedelta(minutes=6)
        partial = {
            **extract_portfolio_tables(PortfolioPage([
                Table([["Instrument ID", "Quantity"], ["ALSI", "1"]])
            ]), retrieved_at=later),
            "account_id": first["account_id"],
            "accounts": {"state": "UNAVAILABLE", "reason": "BALANCE_PANEL_MISSING", "rows": []},
            "positions": {"state": "AVAILABLE", "rows": [{"instrument_id": "ALSI", "quantity": 1}]},
        }
        merged = merge_observation(reread, partial, attempted_at=later)
        self.assertEqual(merged["accounts"]["state"], "UNAVAILABLE")
        self.assertEqual(merged["accounts"]["rows"][0]["cash_balance"], 0)
        self.assertEqual(merged["positions"]["rows"][0]["quantity"], 1)
        self.store.write(merged)
        failed = self.store.record_attempt(now=later + timedelta(minutes=1), reason="AUTHENTICATION_REQUIRED")
        self.assertEqual(failed["freshness"], "STALE")
        self.assertEqual(failed["accounts"]["state"], "UNAVAILABLE")
        self.assertEqual(failed["positions"]["state"], "UNAVAILABLE")
        self.assertEqual(failed["accounts"]["rows"][0]["cash_balance"], 0)

    def test_invalid_or_future_timestamps_are_not_fresh(self):
        self.assertEqual(freshness({"last_successful_at": NOW.replace(tzinfo=None).isoformat()}, NOW), "UNAVAILABLE")
        self.assertEqual(freshness({"last_successful_at": (NOW + timedelta(seconds=1)).isoformat()}, NOW), "UNAVAILABLE")
        invalid = empty_snapshot(NOW)
        invalid["last_attempted_at"] = "2026-12-08T06:00:00"
        with self.assertRaises(ValueError):
            self.store.write(invalid)

    def test_repeated_read_cannot_make_an_old_broker_valuation_current(self):
        now = datetime.now(timezone.utc)
        saved = self.write_ost_snapshot(now)
        saved["accounts"]["rows"][0]["valuation_at"] = (now - timedelta(days=1)).isoformat()
        self.ost_store.write(saved)
        with patch("application.portfolio_snapshot.OST_SNAPSHOT_PATH", self.ost_path), \
                patch("connected_accounts.cached_ig_status", return_value={"state": "UNAVAILABLE"}):
            dashboard = connected_snapshot()["portfolio_snapshot"]
            report = read_portfolio_status()["data"]
        self.assertEqual(report["retrieved_at"], now.isoformat())
        self.assertEqual(report["freshness"], "STALE")
        self.assertEqual(report["positions_freshness"], "STALE")
        self.assertEqual(dashboard["freshness"], "STALE")
        self.assertEqual(dashboard["working_orders"]["freshness"], "UNAVAILABLE")

    def test_daily_email_reads_same_snapshot_and_labels_currency_and_freshness(self):
        email_now = datetime.now(timezone.utc)
        self.write_ost_snapshot(email_now)
        with patch("application.portfolio_snapshot.OST_SNAPSHOT_PATH", self.ost_path), \
                patch("connected_accounts.cached_ig_status", return_value={"state": "UNAVAILABLE"}):
            status = read_portfolio_status()
            dashboard = connected_snapshot()
        dashboard_account = next(
            row for row in dashboard["accounts"] if row["broker"] == "Standard Bank"
        )
        self.assertEqual(dashboard_account["total_portfolio_value"], status["data"]["account_value"])
        self.assertEqual(
            dashboard_account["portfolio"]["retrieved_at"], status["data"]["retrieved_at"],
        )
        cleaned = clean_portfolio_status(status)
        report = {
            "generated_at": email_now.isoformat(), "session": "2026-12-07",
            "dashboard_unreachable": False, "alerts_fired": 0,
            "monitor_available": True, "scorecard": [], "cards": [],
            "headlines": [], "headline_counts": {}, "warnings": [],
            "source_states": {}, "portfolio_status": cleaned,
        }
        _, plain, html = render_email(report)
        self.assertIn("Market report session: 2026-12-07", plain)
        self.assertIn("Portfolio value: ZAR 25,000.00", plain)
        self.assertIn("JSET cash balance: ZAR 1,402.70", plain)
        self.assertIn("Available trading funds: ZAR 10,000.00", plain)
        self.assertIn("ALSI", plain)
        self.assertIn("Working orders", plain)
        self.assertIn(
            "retrieved " + email_now.astimezone(SAST).strftime("%Y-%m-%d %H:%M:%S SAST"),
            plain,
        )
        self.assertIn(
            "Completeness: accounts AVAILABLE, positions AVAILABLE, working orders UNAVAILABLE",
            plain,
        )
        self.assertIn("Freshness FRESH", plain)
        self.assertIn("Market report session: 2026-12-07", html)
        self.assertIn("Completeness: accounts AVAILABLE", html)
        self.assertNotIn("0099887766", plain + html)
        self.assertNotIn("order-1", plain + html)

    def test_explicit_empty_is_distinct_from_unavailable_in_email(self):
        status = {
            "state": "AVAILABLE",
            "data": {
                "broker_data": True, "source_label": "FIXTURE ONLY",
                "account_currency": "ZAR", "verified": True,
                "positions_state": "AVAILABLE", "positions_freshness": "FRESH", "open_positions": [],
                "working_orders_state": "UNAVAILABLE", "working_orders": [],
            },
        }
        report = {"portfolio_status": status, "session": "2026-12-07"}
        _, plain, _ = render_email(report)
        self.assertIn("No open positions (complete broker observation).", plain)
        self.assertIn("Working orders unavailable or not collected.", plain)

    def test_queue_fairness_includes_serialized_portfolio_reads(self):
        queue = Path(self.tmp.name) / "requests"
        queue.mkdir()
        commands = (
            ("1" * 32, {"watches": []}),
            ("2" * 32, {"kind": "futures", "contract_id": "ALSI-DEC26.EDM", "interval_minutes": 5}),
            ("3" * 32, {"kind": "portfolio"}),
        )
        for name, command in commands:
            (queue / f"{name}.json").write_text(json.dumps(command), encoding="utf-8")
        self.assertEqual(next_request(queue, "equity")[2], "futures")
        self.assertEqual(next_request(queue, "futures")[2], "portfolio")
        self.assertEqual(next_request(queue, "portfolio")[2], "equity")

    def test_startup_and_0758_refresh_are_one_serialized_request(self):
        root = Path(self.tmp.name)
        queue = root / "queue"
        queue.mkdir()
        collector = ViewPointCollector(SimpleNamespace(root=root, folder=root))
        scheduled = datetime(2026, 12, 8, 7, 58, tzinfo=SAST).astimezone(timezone.utc)
        collector._schedule_portfolio(queue, scheduled)
        requests = list(queue.glob("*.json"))
        self.assertEqual(len(requests), 1)
        command = json.loads(requests[0].read_text(encoding="utf-8"))
        self.assertEqual(command["kind"], "portfolio")
        self.assertIn("MORNING_REPORT", command["priority_reason"])
        collector._schedule_portfolio(queue, scheduled)
        self.assertEqual(len(list(queue.glob("*.json"))), 1)

    def test_first_refresh_is_scheduled_immediately_without_a_snapshot(self):
        root = Path(self.tmp.name)
        queue = root / "startup-queue"
        queue.mkdir()
        collector = ViewPointCollector(SimpleNamespace(root=root, folder=root))
        startup = datetime(2026, 12, 8, 5, 0, tzinfo=SAST).astimezone(timezone.utc)
        collector._schedule_portfolio(queue, startup)
        requests = list(queue.glob("*.json"))
        self.assertEqual(len(requests), 1)
        self.assertEqual(json.loads(requests[0].read_text(encoding="utf-8"))["kind"], "portfolio")

    def test_missing_or_rejected_snapshot_cannot_invent_an_attempt_or_defer_capture(self):
        root = Path(self.tmp.name)
        path = root / "runtime/portfolio/ost-snapshot.json"
        path.parent.mkdir(parents=True)
        store = PortfolioSnapshotStore(path, source=OST_SOURCE)
        collector = ViewPointCollector(SimpleNamespace(root=root, folder=root))
        for case, content in [("missing", None), ("corrupt", "{"),
                              ("uncollected", json.dumps(empty_snapshot(NOW, source=OST_SOURCE)))]:
            with self.subTest(case=case):
                if content is not None:
                    path.write_text(content, encoding="utf-8")
                status = store.report_status(NOW)
                self.assertIsNone(status["last_attempted_at"])
                self.assertIsNone(status["retrieved_at"])
                queue = root / case
                queue.mkdir()
                collector._schedule_portfolio(queue, NOW)
                self.assertEqual(next_request(queue)[2], "portfolio")
        store.record_attempt(now=NOW, reason="OST_PAGE_UNAVAILABLE")
        self.assertEqual(store.report_status(NOW)["last_attempted_at"], NOW.isoformat())

    def test_regular_refresh_is_due_after_five_minutes(self):
        root = Path(self.tmp.name)
        queue = root / "five-minute-queue"
        queue.mkdir()
        collector = ViewPointCollector(SimpleNamespace(root=root, folder=root))
        captured_at = datetime(2026, 12, 8, 12, 0, tzinfo=SAST).astimezone(timezone.utc)
        portfolio_dir = root / "runtime/portfolio"
        portfolio_dir.mkdir(parents=True)
        target_path = portfolio_dir / "target.json"
        target_path.write_text(json.dumps({"portfolio_id": "FUT-JACKSON"}), encoding="utf-8")
        ost_store = PortfolioSnapshotStore(
            portfolio_dir / "ost-snapshot.json", source=OST_SOURCE, target_path=target_path,
        )
        snapshot = merge_observation(
            empty_snapshot(captured_at, source=OST_SOURCE), self.ost_observation(captured_at),
            attempted_at=captured_at, source=OST_SOURCE,
        )
        ost_store.write(snapshot)
        collector._schedule_portfolio(queue, captured_at + timedelta(seconds=299))
        self.assertEqual(list(queue.glob("*.json")), [])
        collector._schedule_portfolio(queue, captured_at + timedelta(seconds=300))
        requests = list(queue.glob("*.json"))
        self.assertEqual(len(requests), 1)
        self.assertEqual(json.loads(requests[0].read_text(encoding="utf-8"))["kind"], "portfolio")

    def test_corrupt_portfolio_snapshot_is_nonblocking_for_email_source(self):
        self.ost_path.write_text("{", encoding="utf-8")
        with patch("application.portfolio_snapshot.OST_SNAPSHOT_PATH", self.ost_path):
            status = read_portfolio_status()
        self.assertEqual(status["state"], "UNAVAILABLE")
        self.assertEqual(status["reason"], "SNAPSHOT_INVALID")

    def test_failed_refresh_does_not_report_fresh_account_or_confirm_empty(self):
        now = datetime.now(timezone.utc)
        self.write_ost_snapshot(now, holdings=False, positions_state="PARTIAL")
        self.ost_store.record_attempt(now=now, reason="OST_PORTFOLIO_LINK_UNVERIFIED")
        with patch("application.portfolio_snapshot.OST_SNAPSHOT_PATH", self.ost_path), \
                patch("connected_accounts.cached_ig_status", return_value={"state": "UNAVAILABLE"}):
            dashboard = connected_snapshot()
            status = read_portfolio_status()
        connection = next(row for row in dashboard["connections"] if row["broker"] == "Standard Bank")
        self.assertEqual(connection["state"], "STALE")
        self.assertEqual(status["data"]["freshness"], "STALE")
        _, plain, html = render_email({"portfolio_status": status, "session": "2026-12-08"})
        for rendered in (plain, html):
            self.assertIn("Open positions unavailable or not collected.", rendered)
            self.assertNotIn("No open positions (complete broker observation).", rendered)

    def test_anonymous_account_api_omits_all_live_snapshot_values(self):
        private_id = "private-live-account-number"
        provider = lambda: {
            "accounts": [
                {"broker": "IG", "environment": "DEMO", "account_id": "demo"},
                {"broker": "Standard Bank", "environment": "LIVE",
                 "account_id": private_id, "available_funds": 100000},
            ],
            "groups": {}, "connections": [],
            "portfolio_snapshot": {"accounts": {"rows": [{"account_id": private_id,
                                                          "account_balance": 100000}]}},
        }
        app = Flask(__name__)
        app.secret_key = "fixture"
        app.register_blueprint(create_connected_blueprint(lambda: None, provider))
        with patch("connected_portfolio_api.has_access", return_value=False):
            response = app.test_client().get("/api/portfolio/accounts")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["broker"] for row in response.json["accounts"]], ["IG"])
        self.assertNotIn("portfolio_snapshot", response.json)
        self.assertNotIn(private_id, response.get_data(as_text=True))

    def test_connected_account_projection_keeps_balance_equity_and_environments_distinct(self):
        now = datetime.now(timezone.utc)
        self.write_ost_snapshot(now, portfolio_value=25000, available_funds=10000)
        with patch("application.portfolio_snapshot.OST_SNAPSHOT_PATH", self.ost_path), \
                patch("connected_accounts.cached_ig_status", return_value={"state": "UNAVAILABLE"}):
            result = connected_snapshot()
        live = next(row for row in result["accounts"] if row["broker"] == "Standard Bank")
        self.assertEqual(live["total_portfolio_value"], 25000)
        self.assertIsNone(live["balance"])
        self.assertEqual(live["available_trading_funds"], 10000)
        self.assertEqual(live["derivatives_initial_margin"], 5000)
        self.assertEqual(live["environment"], "LIVE")
        self.assertEqual(result["groups"]["LIVE"]["by_currency"]["ZAR"], 10000)
        self.assertNotIn("DEMO", result["groups"])

    def test_morning_portfolio_request_preempts_normal_queue_once(self):
        queue = Path(self.tmp.name) / "priority-requests"
        queue.mkdir()
        (queue / f'{"1" * 32}.json').write_text(
            json.dumps({"watches": []}), encoding="utf-8",
        )
        (queue / f'{"2" * 32}.json').write_text(
            json.dumps({"kind": "futures", "contract_id": "ALSI-DEC26.EDM",
                        "interval_minutes": 5}), encoding="utf-8",
        )
        (queue / f'{"3" * 32}.json').write_text(
            json.dumps({"kind": "portfolio", "priority_reason": "MORNING_REPORT"}),
            encoding="utf-8",
        )
        self.assertEqual(next_request(queue, "equity")[2], "portfolio")


if __name__ == "__main__":
    unittest.main()
