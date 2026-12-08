import csv
from datetime import datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

from flask import Flask
from intraday_data import IntradayBar, SourcePolicy, TIMEFRAMES
from intraday_instruments import DataGrade
from intraday_sessions import aggregate
from project_b_external_replay import (
    SAMPLE_URI,
    build_portara_sample_packet,
    load_portara_alsi_sample,
)
import project_b_external_replay
from project_b_paper import paper_workspace


class PortaraAlsiReplayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.sample = self.root / "ALSI2026M-1m.txt"
        self.metadata = self.sample.with_suffix(".metadata.json")
        self.rows = []
        start = datetime(2026, 6, 11, 1, 30)
        for index in range(30):
            timestamp = start + timedelta(minutes=index)
            opening = 100000 + index
            self.rows.append({
                "Date": timestamp.strftime("%Y%m%d"),
                "Time": timestamp.strftime("%H%M"),
                "Open": str(opening),
                "High": str(opening + 2),
                "Low": str(opening - 1),
                "Close": str(opening + 1),
                "Volume": "1",
            })
        self._write_rows()

    def tearDown(self):
        self.temp.cleanup()

    def _write_rows(self, missing_index=None):
        rows = [row for i, row in enumerate(self.rows) if i != missing_index]
        with self.sample.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["Date", "Time", "Open", "High", "Low", "Close", "Volume"])
            writer.writeheader()
            writer.writerows(rows)
        digest = sha256(self.sample.read_bytes()).hexdigest()
        self.metadata.write_text(json.dumps({
            "source_uri": SAMPLE_URI,
            "sha256": digest,
            "acquired_at": "2026-12-04T10:09:02+02:00",
        }), encoding="utf-8")
        return digest

    def _load(self, digest):
        with patch("project_b_external_replay.SAMPLE_SHA256", digest):
            return load_portara_alsi_sample(self.sample, self.metadata)

    def test_intraday_contract_accepts_exactly_one_minute_bars(self):
        self.assertEqual(TIMEFRAMES["1m"], 60)
        sast = ZoneInfo("Africa/Johannesburg")
        timestamp = datetime(2026, 6, 11, 8, 30, tzinfo=sast)
        source = SourcePolicy("fixture", 3, "manual_research", DataGrade.RESEARCH, 86400,
                              availability_basis="historical_publication")
        bar = IntradayBar(
            instrument_id="ALSI2026M_SAMPLE", interval_start=timestamp,
            event_time=timestamp + timedelta(minutes=1),
            available_time=timestamp + timedelta(minutes=1),
            decision_time=timestamp + timedelta(minutes=1),
            ingestion_timestamp=datetime(2026, 12, 4, 10, 9, tzinfo=sast),
            session_id="session", session_date="2026-06-11", timeframe="1m",
            source=source, open=100000, high=100002, low=99999, close=100001,
            volume=1, currency="ZAR",
        )
        self.assertEqual(bar.timeframe, "1m")

    def test_sample_timezone_and_five_minute_ohlcv_aggregation(self):
        digest = self._write_rows()
        metadata, bars, sessions = self._load(digest)
        self.assertEqual(len(bars), 30)
        self.assertEqual(metadata["source_timezone"], "America/Chicago")
        self.assertEqual(bars[0].interval_start.astimezone(ZoneInfo("Africa/Johannesburg")).isoformat(),
                         "2026-06-11T08:30:00+02:00")
        self.assertEqual(bars[0].timeframe, "1m")
        self.assertEqual(bars[0].open, 100000)

        result = aggregate(bars, sessions, "5m", bars[-1].decision_time)
        self.assertEqual(len(result.bars), 6)
        first = result.bars[0]
        self.assertEqual(first.interval_start.astimezone(ZoneInfo("Africa/Johannesburg")).isoformat(),
                         "2026-06-11T08:30:00+02:00")
        self.assertEqual(first.event_time.astimezone(ZoneInfo("Africa/Johannesburg")).isoformat(),
                         "2026-06-11T08:35:00+02:00")
        self.assertEqual((first.open, first.high, first.low, first.close, first.volume),
                         (100000.0, 100006.0, 99999.0, 100005.0, 5.0))

    def test_missing_minute_omits_only_its_incomplete_five_minute_interval(self):
        digest = self._write_rows(missing_index=7)
        _, bars, sessions = self._load(digest)
        result = aggregate(bars, sessions, "5m", bars[-1].decision_time)
        self.assertEqual(len(result.bars), 5)
        self.assertTrue(any("INCOMPLETE" in warning for warning in result.warnings))
        self.assertNotIn(datetime(2026, 6, 11, 6, 35, tzinfo=ZoneInfo("UTC")),
                         {bar.interval_start for bar in result.bars})

    def test_research_packet_keeps_source_units_and_disables_trade_workflow(self):
        digest = self._write_rows()
        with patch("project_b_external_replay.SAMPLE_SHA256", digest):
            packet = build_portara_sample_packet(
                timeframe="5m", hypothesis_id="opening_range_breakout",
                sample_path=self.sample, metadata_path=self.metadata,
            )
        self.assertEqual(packet["fixture"]["data_state"], "REPLAY_HISTORICAL_SAMPLE")
        self.assertEqual(packet["fixture"]["price_units"], "raw ALSI index points; no share-cents conversion")
        self.assertEqual(len(packet["fixture"]["bars_5m"]), 6)
        self.assertEqual(packet["fixture"]["data_grade"], "RESEARCH_DATA")
        self.assertFalse(packet["fixture"]["trade_workflow_enabled"])
        self.assertFalse(packet["instrument_terms"]["execution_ready"])
        self.assertIsNone(packet["lifecycle"])
        self.assertIsNone(packet["instrument_terms"]["initial_margin"])

    def test_historical_sample_get_is_read_only_and_cannot_be_saved_as_synthetic_trade(self):
        digest = self._write_rows()
        app = Flask(__name__)
        app.config["TESTING"] = True
        app.config["PROJECT_B_STORE_PATH"] = self.root / "must-not-be-created.sqlite3"
        app.register_blueprint(paper_workspace)
        client = app.test_client()

        with patch.multiple(project_b_external_replay, SAMPLE_PATH=self.sample, SAMPLE_SHA256=digest):
            response = client.get(
                "/api/project-b/replay?instrument=ALSI2026M_SAMPLE&timeframe=5m"
                "&hypothesis=opening_range_breakout"
            )
            self.assertEqual(response.status_code, 200)
            packet = response.get_json()
            self.assertEqual(packet["fixture"]["data_state"], "REPLAY_HISTORICAL_SAMPLE")
            result = client.post("/api/project-b/positions", json={
                "replay_id": packet["replay_id"],
                "instrument": "ALSI2026M_SAMPLE",
                "timeframe": "5m",
                "hypothesis": "opening_range_breakout",
                "opening_range_bars": 3,
                "confirm_alsi": False,
            })

        self.assertEqual(result.status_code, 409)
        self.assertIn("cannot enter the synthetic position/report workflow", result.get_json()["error"])
        self.assertFalse(Path(app.config["PROJECT_B_STORE_PATH"]).exists())


if __name__ == "__main__":
    unittest.main()
