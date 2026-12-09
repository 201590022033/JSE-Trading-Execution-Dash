import sqlite3
import tempfile
import unittest
from pathlib import Path

from flask import Flask

from project_b_paper import paper_workspace
from project_b_replay import build_replay_packet


class ProjectBReplayTests(unittest.TestCase):
    def setUp(self):
        self.store_dir = tempfile.TemporaryDirectory()
        app = Flask(__name__)
        app.config["PROJECT_B_STORE_PATH"] = Path(self.store_dir.name) / "project-b.sqlite3"
        app.config["TESTING"] = True
        app.register_blueprint(paper_workspace)
        self.app = app
        self.client = app.test_client()

    def tearDown(self):
        self.store_dir.cleanup()

    def test_terminal_is_a_distinct_research_workspace(self):
        response = self.client.get("/project-b")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"ALMI / ALSI Intraday Terminal", response.data)
        self.assertIn(b"SIMULATED REPLAY ONLY", response.data)
        self.assertIn(b"Return to swing dashboard", response.data)
        self.assertIn(b"Legacy manual paper fills", response.data)
        self.assertIn(b"Local alerts and advisory events", response.data)

    def test_replay_api_calls_existing_causal_opening_range_engine(self):
        response = self.client.get(
            "/api/project-b/replay?instrument=ALMI_FIXTURE&timeframe=5m"
            "&hypothesis=opening_range_breakout"
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["fixture"]["data_state"], "SYNTHETIC_REPLAY_ONLY")
        self.assertEqual(data["fixture"]["data_grade"], "SYNTHETIC_REPLAY_FIXTURE")
        self.assertEqual(len(data["fixture"]["bars_5m"]), 23)
        self.assertEqual(data["hypothesis"]["signal"]["side"], "LONG")
        self.assertGreater(len(data["hypothesis"]["signal"]["input_record_ids"]), 0)
        self.assertFalse(data["instrument_terms"]["execution_ready"])
        self.assertEqual(data["instrument_terms"]["contract_id"], None)

    def test_replay_identity_is_stable_and_changes_with_selection(self):
        first = self.client.get(
            "/api/project-b/replay?instrument=ALMI_FIXTURE&timeframe=5m&hypothesis=opening_range_breakout"
        ).get_json()
        same = self.client.get(
            "/api/project-b/replay?instrument=ALMI_FIXTURE&timeframe=5m&hypothesis=opening_range_breakout"
        ).get_json()
        other = self.client.get(
            "/api/project-b/replay?instrument=ALMI_FIXTURE&timeframe=5m&hypothesis=impulse_long"
        ).get_json()
        self.assertEqual(first["replay_id"], same["replay_id"])
        self.assertNotEqual(first["replay_id"], other["replay_id"])

    def test_aggregate_intervals_are_complete_and_derived_from_fixture_bars(self):
        packet = build_replay_packet(
            instrument_id="ALMI_FIXTURE",
            timeframe="15m",
            hypothesis_id="opening_range_breakout",
        )
        self.assertEqual(len(packet["fixture"]["display_bars"]), 7)
        self.assertEqual(packet["fixture"]["display_bars"][0]["timeframe"], "15m")
        self.assertTrue(all(bar["data_grade"] == "SYNTHETIC_REPLAY_FIXTURE"
                            for bar in packet["fixture"]["bars_5m"]))
        self.assertNotIn("LIVE", packet["fixture"]["data_state"])

    def test_exact_time_alsi_confirmation_is_exposed_as_research_only(self):
        packet = build_replay_packet(
            instrument_id="ALMI_FIXTURE",
            timeframe="5m",
            hypothesis_id="opening_range_breakout",
            confirm_alsi=True,
        )
        self.assertEqual(packet["hypothesis"]["signal"]["side"], "LONG")
        self.assertEqual(packet["hypothesis"]["signal"]["values"]["alsi_confirmed"], True)
        self.assertEqual(packet["hypothesis"]["alsi_confirmation"]["side"], "LONG")

    def test_replay_lifecycle_moves_trailing_stop_and_exits_at_target(self):
        packet = build_replay_packet(
            instrument_id="ALMI_FIXTURE",
            timeframe="5m",
            hypothesis_id="opening_range_breakout",
        )
        lifecycle = packet["lifecycle"]
        self.assertEqual(lifecycle["status"], "CLOSED")
        self.assertEqual(lifecycle["exit_reason"], "PROFIT_TARGET")
        self.assertGreater(lifecycle["final_stop"], lifecycle["initial_stop"])
        signal = packet["hypothesis"]["signal"]
        entry_event = lifecycle["events"][0]
        entry_bar = packet["fixture"]["bars_5m"][20]
        self.assertEqual(lifecycle["entry"], entry_bar["close"])
        self.assertEqual(lifecycle["entry_time"], entry_bar["available_time"])
        self.assertEqual(entry_event["fill_basis"], "NEXT_BAR_CLOSE_AFTER_COMPLETION")
        self.assertGreater(entry_event["time"], signal["decision_time"])
        self.assertEqual(entry_event["bar_record_id"], entry_bar["record_id"])
        self.assertIsNone(lifecycle["monetary_risk"])
        self.assertEqual(packet["costs"]["known_brokerage_subtotal"], 25.0)
        self.assertIn("broker_vat_rate", packet["costs"]["missing_components"])
        self.assertIn("spread_bps", packet["costs"]["missing_components"])

    def test_replay_api_rejects_unknown_instrument_strategy_and_interval(self):
        for query in (
            "instrument=SOL_CASH&timeframe=5m&hypothesis=opening_range_breakout",
            "instrument=ALMI_FIXTURE&timeframe=1m&hypothesis=opening_range_breakout",
            "instrument=ALMI_FIXTURE&timeframe=5m&hypothesis=not_a_hypothesis",
            "instrument=ALMI_FIXTURE&timeframe=5m&hypothesis=opening_range_breakout&opening_range_bars=99",
        ):
            with self.subTest(query=query):
                response = self.client.get("/api/project-b/replay?" + query)
                self.assertEqual(response.status_code, 400)

    def test_replay_workflow_persists_position_requires_review_and_is_idempotent(self):
        selection = {
            "instrument": "ALMI_FIXTURE", "timeframe": "5m",
            "hypothesis": "opening_range_breakout", "opening_range_bars": 3,
            "confirm_alsi": False,
        }
        packet = self.client.get(
            "/api/project-b/replay?instrument=ALMI_FIXTURE&timeframe=5m&hypothesis=opening_range_breakout"
        ).get_json()
        selection["replay_id"] = packet["replay_id"]

        self.assertEqual(self.client.get("/api/project-b/reports").get_json()["reports"], [])
        self.assertFalse(Path(self.app.config["PROJECT_B_STORE_PATH"]).exists())
        self.assertEqual(self.client.post("/api/project-b/reports", json=selection).status_code, 409)
        self.assertEqual(self.client.post(
            f"/api/project-b/positions/{packet['replay_id']}/review",
            json={"replay_id": packet["replay_id"], "review_acknowledged": True},
        ).status_code, 409)

        saved = self.client.post("/api/project-b/positions", json=selection)
        self.assertEqual(saved.status_code, 201)
        self.assertEqual(saved.get_json()["state"], "SYNTHETIC_REPLAY_ONLY")
        self.assertEqual(saved.get_json()["lifecycle"]["status"], "CLOSED")
        duplicate = self.client.post("/api/project-b/positions", json=selection)
        self.assertEqual(duplicate.status_code, 200)
        self.assertTrue(duplicate.get_json()["duplicate"])

        before_review = self.client.post("/api/project-b/reports", json=selection)
        self.assertEqual(before_review.status_code, 409)
        review = self.client.post(
            f"/api/project-b/positions/{packet['replay_id']}/review",
            json={"replay_id": packet["replay_id"], "review_acknowledged": True},
        )
        self.assertEqual(review.status_code, 200)
        self.assertTrue(review.get_json()["reviewed_at"])

        report = self.client.post("/api/project-b/reports", json=selection)
        self.assertEqual(report.status_code, 201)
        self.assertEqual(report.get_json()["state"], "SYNTHETIC_REPLAY_ONLY")
        self.assertEqual(self.client.post("/api/project-b/reports", json=selection).status_code, 200)
        self.assertTrue(self.client.post("/api/project-b/reports", json=selection).get_json()["duplicate"])

        reports = self.client.get("/api/project-b/reports").get_json()["reports"]
        self.assertEqual(len(reports), 1)
        self.assertTrue(reports[0]["synthetic_only"])
        self.assertEqual(reports[0]["replay_id"], packet["replay_id"])
        self.assertEqual(self.client.get(f"/api/project-b/positions/{packet['replay_id']}").get_json()["reviewed_at"], review.get_json()["reviewed_at"])

        restarted = Flask(__name__)
        restarted.config["PROJECT_B_STORE_PATH"] = self.app.config["PROJECT_B_STORE_PATH"]
        restarted.register_blueprint(paper_workspace)
        after_restart = restarted.test_client().get("/api/project-b/reports").get_json()["reports"]
        self.assertEqual(after_restart, reports)

    def test_reports_read_empty_store_during_schema_initialization(self):
        path = Path(self.app.config["PROJECT_B_STORE_PATH"])
        path.touch()

        response = self.client.get("/api/project-b/reports")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["reports"], [])
        self.assertEqual(path.stat().st_size, 0)

    def test_reports_read_fails_closed_for_partial_store_schema(self):
        path = Path(self.app.config["PROJECT_B_STORE_PATH"])
        connection = sqlite3.connect(path)
        try:
            connection.execute("CREATE TABLE project_b_positions (replay_id TEXT PRIMARY KEY)")
        finally:
            connection.close()

        response = self.client.get("/api/project-b/reports")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.get_json()["error"],
            "Isolated replay storage is unavailable; no record was confirmed.",
        )

    def test_replay_store_rejects_changed_selection_under_stale_identity(self):
        packet = self.client.get(
            "/api/project-b/replay?instrument=ALMI_FIXTURE&timeframe=5m&hypothesis=opening_range_breakout"
        ).get_json()
        body = {
            "replay_id": packet["replay_id"], "instrument": "ALMI_FIXTURE", "timeframe": "15m",
            "hypothesis": "opening_range_breakout", "opening_range_bars": 3, "confirm_alsi": False,
        }
        response = self.client.post("/api/project-b/positions", json=body)
        self.assertEqual(response.status_code, 409)
        self.assertFalse(Path(self.app.config["PROJECT_B_STORE_PATH"]).exists())

    def test_replay_candidate_notice_is_isolated_idempotent_and_readable(self):
        packet = self.client.get(
            "/api/project-b/replay?instrument=ALMI_FIXTURE&timeframe=5m&hypothesis=opening_range_breakout"
        ).get_json()
        selection = {
            "replay_id": packet["replay_id"], "instrument": "ALMI_FIXTURE", "timeframe": "5m",
            "hypothesis": "opening_range_breakout", "opening_range_bars": 3, "confirm_alsi": False,
        }
        self.assertEqual(self.client.get("/api/project-b/alerts").get_json()["alerts"], [])
        self.assertFalse(Path(self.app.config["PROJECT_B_STORE_PATH"]).exists())

        first = self.client.post("/api/project-b/alerts", json=selection)
        self.assertEqual(first.status_code, 201)
        self.assertEqual(first.get_json()["state"], "SYNTHETIC_REPLAY_ONLY")
        self.assertFalse(first.get_json()["payload"]["external_notification_sent"])
        self.assertFalse(first.get_json()["payload"]["broker_action"])

        duplicate = self.client.post("/api/project-b/alerts", json=selection)
        self.assertEqual(duplicate.status_code, 200)
        self.assertTrue(duplicate.get_json()["duplicate"])
        self.assertEqual(duplicate.get_json()["recorded_at"], first.get_json()["recorded_at"])

        alerts = self.client.get("/api/project-b/alerts").get_json()["alerts"]
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]["payload"]["signal_side"], "LONG")
        self.assertEqual(alerts[0]["payload"]["delivery"], "IN_APP_ONLY")
        self.assertEqual(alerts[0]["payload_sha256"], first.get_json()["payload_sha256"])

    def test_replay_without_directional_signal_cannot_create_notice(self):
        packet = build_replay_packet(
            instrument_id="ALMI_FIXTURE", timeframe="5m", hypothesis_id="impulse_short"
        )
        self.assertEqual(packet["hypothesis"]["signal"]["side"], "NO_SIGNAL")
        body = {
            "replay_id": packet["replay_id"], "instrument": "ALMI_FIXTURE", "timeframe": "5m",
            "hypothesis": "impulse_short", "opening_range_bars": 3, "confirm_alsi": False,
        }
        response = self.client.post("/api/project-b/alerts", json=body)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.client.get("/api/project-b/alerts").get_json()["alerts"], [])
        self.assertFalse(Path(self.app.config["PROJECT_B_STORE_PATH"]).exists())


if __name__ == "__main__":
    unittest.main()
