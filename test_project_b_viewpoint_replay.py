import json
import hashlib
import csv
import io
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

from flask import Flask

import project_b_viewpoint_replay as viewpoint
from project_b_paper import paper_workspace
from project_b_test_fixtures import synthetic_capture
from project_b_futures_store import (ProjectBFuturesStore, ProjectBFuturesStoreError,
                                     ingest_verified_viewpoint_alsi_capture,
                                     ingest_verified_viewpoint_contract_capture)
from ingest_project_b_viewpoint_alsi import ingest_available


class ViewPointAlsiCaptureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        folder = Path(self.temp.name)
        self.alsi_path, self.alsi_sha256 = synthetic_capture(folder)
        self.almi_path, self.almi_sha256 = synthetic_capture(folder, viewpoint.ALMI_CAPTURE_CONTRACT)
        self.store = Path(self.temp.name) / "should-not-be-created.sqlite3"
        self.futures_store = Path(self.temp.name) / "futures.sqlite3"
        self.app = Flask(__name__)
        self.app.config.update(
            TESTING=True,
            PROJECT_B_STORE_PATH=self.store,
            PROJECT_B_FUTURES_STORE_PATH=self.futures_store,
        )
        self.app.register_blueprint(paper_workspace)
        self.client = self.app.test_client()

    def _require_native_pair(self, label, path, contract):
        receipt = Path(str(path) + ".provenance.json")
        if not path.exists() and not receipt.exists():
            self.skipTest(f"Private {label} CSV and provenance receipt are absent")
        self.assertTrue(path.is_file() and receipt.is_file(), f"Incomplete private {label} pair")
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), contract.reviewed_sha256)

    def test_native_only_pinned_alsi_export_and_default_replay(self):
        self._require_native_pair("4 December ALSI", viewpoint.CAPTURE_PATH,
                                  viewpoint.ALSI_CAPTURE_CONTRACT)
        self._assert_alsi_rows(None, viewpoint.CAPTURE_SHA256,
                               (101522.0, 101552.0, 101488.0, 101501.0, 48.0))
        self._assert_alsi_chart(None, 101501.0)
        self._assert_read_only_endpoint(viewpoint.CAPTURE_SHA256)
        self.assertFalse(self.futures_store.exists())

    def test_native_only_pinned_almi_export_and_legacy_receipt(self):
        contract = viewpoint.ALMI_CAPTURE_CONTRACT
        self._require_native_pair("ALMI", viewpoint.ALMI_CAPTURE_PATH, contract)
        self._assert_almi_ingestion(viewpoint.ALMI_CAPTURE_PATH, contract.reviewed_sha256)

    def test_synthetic_capture_cannot_stand_in_for_reviewed_default(self):
        with patch.object(viewpoint, "CAPTURE_PATH", self.alsi_path):
            with self.assertRaisesRegex(ValueError, "hash differs from the reviewed evidence"):
                viewpoint.load_viewpoint_alsi_capture()

    def test_synthetic_csv_preserves_session_bounds_and_futures_units(self):
        self._assert_alsi_rows(self.alsi_path, self.alsi_sha256,
                               (50153.0, 50156.0, 50151.0, 50154.0, 163.0))

    def _assert_alsi_rows(self, path, digest, expected):
        metadata, bars, sessions = viewpoint.load_viewpoint_alsi_capture(path)
        self.assertEqual(metadata["sha256"], digest)
        self.assertEqual(metadata["source_rows"], 154)
        self.assertEqual(len(bars), 153)
        self.assertEqual(metadata["outside_session_rows"], 1)
        self.assertEqual(metadata["same_session_gaps"], [])
        self.assertEqual(metadata["eligibility_clock_basis"],
                         "recovered_into_audit_workspace_at")
        self.assertEqual(len(sessions), 2)
        sample = next(bar for bar in bars if bar.interval_start.isoformat() == "2026-12-04T10:45:00+00:00")
        self.assertEqual((sample.open, sample.high, sample.low, sample.close, sample.volume), expected)
        self.assertEqual(sample.interval_start.astimezone(ZoneInfo("Africa/Johannesburg")).isoformat(),
                         "2026-12-04T12:45:00+02:00")
        self.assertIsNone(sample.currency)
        self.assertEqual(sample.source.data_grade.value, "RESEARCH_DATA")
        self.assertEqual(sample.market_state, "OPEN")
        self.assertFalse(metadata["execution_ready"])

    def test_synthetic_capture_packet_supports_chart_and_historical_hypothesis(self):
        self._assert_alsi_chart(self.alsi_path, 50154.0)

    def _assert_alsi_chart(self, path, closing_price):
        packet = viewpoint.build_viewpoint_alsi_packet(
            capture_path=path, timeframe="5m", hypothesis_id="opening_range_breakout")
        self.assertEqual(packet["fixture"]["data_state"], "REPLAY_NATIVE_VIEWPOINT_CAPTURE")
        self.assertEqual(packet["fixture"]["contract_id"], "ALSI-DEC26.EDM")
        self.assertEqual(packet["fixture"]["expiry_date"], "2026-12-17")
        self.assertEqual(len(packet["fixture"]["display_bars"]), 153)
        self.assertFalse(packet["fixture"]["execution_ready"])
        self.assertFalse(packet["fixture"]["trade_workflow_enabled"])
        self.assertIsNone(packet["instrument_terms"]["contract_multiplier"])
        self.assertIsNone(packet["instrument_terms"]["initial_margin"])
        self.assertEqual(packet["fixture"]["display_bars"][-1]["close"], closing_price)
        self.assertEqual(packet["hypothesis"]["signal"]["instrument_id"], "ALSI-DEC26.EDM")
        self.assertEqual(
            packet["hypothesis"]["timeframe_compatibility"]["evaluation_timeframe_minutes"],
            5,
        )

    def test_aggregated_thirty_minute_chart_keeps_frozen_five_minute_signal_basis(self):
        packet = viewpoint.build_viewpoint_alsi_packet(
            capture_path=self.alsi_path, timeframe="30m", hypothesis_id="opening_range_breakout")

        self.assertEqual(packet["fixture"]["source_interval_minutes"], 5)
        self.assertEqual(packet["fixture"]["display_bar_basis"], "AGGREGATED_FROM_NATIVE_5M")
        self.assertEqual(packet["fixture"]["display_timeframe"], "30m")
        compatibility = packet["hypothesis"]["timeframe_compatibility"]
        self.assertEqual(compatibility["evaluation_timeframe_minutes"], 5)
        self.assertEqual(compatibility["display_timeframe_minutes"], 30)
        self.assertEqual(
            compatibility["status"],
            "FROZEN_5M_RULES_EVALUATED_ON_NATIVE_5M_BARS",
        )

    def test_native_thirty_minute_csv_is_retained_as_thirty_minute_bars(self):
        contract = viewpoint.ALMI_CAPTURE_CONTRACT
        raw = (
            b'"Date","Open","High","Low","Close","% Change",'
            b'"% Change vs Average","Volume"\n'
            b'"2026-12-10T06:30:00Z","100","102","99","101","1","0","10"\n'
            b'"2026-12-10T07:00:00Z","101","103","100","102","1","0","11"\n'
        )
        acquired_at = "2026-12-10T07:31:00Z"
        receipt = {
            "sha256": hashlib.sha256(raw).hexdigest(),
            "byte_count": len(raw),
            "instrument_id": contract.instrument_id,
            "contract_id": contract.contract_id,
            "displayed_expiry": contract.expiry_date,
            "source_id": contract.source_id,
            "interval_minutes": 30,
            "download_completed_at_utc": acquired_at,
            "acquired_at_utc": acquired_at,
            "recovered_into_audit_workspace_at": acquired_at,
        }
        metadata, bars, _ = viewpoint.load_viewpoint_contract_capture(
            contract, raw_bytes=raw, provenance=receipt)
        self.assertEqual(metadata["interval_minutes"], 30)
        self.assertEqual(len(bars), 2)
        self.assertTrue(all(bar.timeframe == "30m" for bar in bars))
        self.assertEqual(bars[0].interval_start.isoformat(), "2026-12-10T06:30:00+00:00")
        self.assertEqual(bars[0].event_time.isoformat(), "2026-12-10T07:00:00+00:00")

        packet = viewpoint.build_viewpoint_contract_packet(
            contract, timeframe="30m", hypothesis_id="opening_range_breakout",
            raw_bytes=raw, provenance=receipt)
        fixture = packet["fixture"]
        self.assertEqual(fixture["source_interval_minutes"], 30)
        self.assertEqual(fixture["base_timeframe"], "30m")
        self.assertEqual(fixture["bars_5m"], [])
        self.assertEqual(len(fixture["bars_30m"]), 2)
        self.assertEqual(fixture["display_bars"], fixture["bars_30m"])
        self.assertFalse(fixture["execution_ready"])
        self.assertEqual(fixture["display_bar_basis"], "NATIVE")
        self.assertEqual(
            packet["hypothesis"]["signal"]["reason"],
            "FROZEN_PROJECT_B_HYPOTHESES_REQUIRE_NATIVE_5M_INPUTS",
        )
        self.assertEqual(
            packet["hypothesis"]["timeframe_compatibility"]["status"],
            "UNAVAILABLE_NO_FROZEN_NATIVE_30M_RULESET",
        )
        with self.assertRaisesRegex(ValueError, "Native 30m"):
            viewpoint.build_viewpoint_contract_packet(
                contract, timeframe="5m", hypothesis_id="opening_range_breakout",
                raw_bytes=raw, provenance=receipt)

    def test_native_thirty_minute_store_and_timeline_api_preserve_interval_identity(self):
        contract = viewpoint.ALMI_CAPTURE_CONTRACT
        raw = (
            b'"Date","Open","High","Low","Close","% Change",'
            b'"% Change vs Average","Volume"\n'
            b'"2026-12-10T06:30:00Z","100","102","99","101","1","0","10"\n'
            b'"2026-12-10T07:00:00Z","101","103","100","102","1","0","11"\n'
        )
        acquired_at = "2026-12-10T07:31:00Z"
        receipt = {
            "sha256": hashlib.sha256(raw).hexdigest(),
            "byte_count": len(raw),
            "instrument_id": contract.instrument_id,
            "contract_id": contract.contract_id,
            "displayed_expiry": contract.expiry_date,
            "source_id": contract.source_id,
            "interval_minutes": 30,
            "download_completed_at_utc": acquired_at,
            "acquired_at_utc": acquired_at,
            "recovered_into_audit_workspace_at": acquired_at,
        }
        metadata, _, _ = viewpoint.load_viewpoint_contract_capture(
            contract, raw_bytes=raw, provenance=receipt)
        rows = [
            {**row, "source_row_number": index}
            for index, row in enumerate(metadata["raw_rows"], start=2)
        ]
        ProjectBFuturesStore(self.futures_store).ingest_capture(
            raw_bytes=raw, provenance=receipt, metadata=metadata,
            rows=rows)
        response = self.client.get(
            "/api/project-b/replay?instrument=ALSIMN-DEC26.EDM&timeframe=30m"
            "&hypothesis=opening_range_breakout&replay_mode=LATEST_RETAINED")
        self.assertEqual(response.status_code, 200)
        timeline_packet = response.get_json()
        fixture = timeline_packet["fixture"]
        self.assertEqual(fixture["source_interval_minutes"], 30)
        self.assertEqual(fixture["display_bar_basis"], "NATIVE")
        self.assertEqual(len(fixture["bars_native"]), 2)
        self.assertEqual(len(fixture["display_bars"]), 2)
        self.assertEqual(fixture["display_bars"][0]["interval_start"],
                         "2026-12-10T06:30:00+00:00")
        self.assertEqual(fixture["display_bars"][0]["event_time"],
                         "2026-12-10T07:00:00+00:00")
        self.assertEqual(
            timeline_packet["hypothesis"]["signal"]["reason"],
            "FROZEN_PROJECT_B_HYPOTHESES_REQUIRE_NATIVE_5M_INPUTS",
        )
        self.assertEqual(
            timeline_packet["hypothesis"]["timeframe_compatibility"]["status"],
            "UNAVAILABLE_NO_FROZEN_NATIVE_30M_RULESET",
        )
        latest_capture_response = self.client.get(
            "/api/project-b/replay?instrument=ALSIMN-DEC26.EDM&timeframe=30m"
            "&hypothesis=opening_range_breakout")
        self.assertEqual(latest_capture_response.status_code, 200)
        latest_fixture = latest_capture_response.get_json()["fixture"]
        self.assertEqual(latest_fixture["source_interval_minutes"], 30)
        self.assertEqual(latest_fixture["display_bars"], latest_fixture["bars_30m"])

    def test_unverified_volume_semantics_block_vwap_without_disabling_other_hypotheses(self):
        packet = viewpoint.build_viewpoint_alsi_packet(
            capture_path=self.alsi_path, timeframe="5m", hypothesis_id="vwap_trend_continuation")
        self.assertFalse(packet["hypothesis"]["signal"]["available"])
        self.assertEqual(packet["hypothesis"]["signal"]["reason"],
                         "SOURCE_VWAP_OR_VOLUME_UNAVAILABLE")
        other = viewpoint.build_viewpoint_alsi_packet(
            capture_path=self.alsi_path, timeframe="5m", hypothesis_id="impulse_long")
        self.assertEqual(other["fixture"]["data_state"], "REPLAY_NATIVE_VIEWPOINT_CAPTURE")

    def test_incomplete_latest_candle_is_excluded_from_chart_and_hypothesis(self):
        raw = self.alsi_path.read_bytes()
        receipt = {
            "sha256": self.alsi_sha256, "byte_count": len(raw),
            "instrument_id": viewpoint.INSTRUMENT_ID, "interval_minutes": 5,
            "recovered_into_audit_workspace_at": "2026-12-04T10:47:00+00:00",
        }
        evaluator = viewpoint.evaluate_hypothesis
        with patch.object(viewpoint, "evaluate_hypothesis", wraps=evaluator) as evaluated:
            packet = viewpoint.build_viewpoint_alsi_packet(
                timeframe="5m", hypothesis_id="opening_range_breakout",
                raw_bytes=raw, provenance=receipt)
        self.assertEqual(packet["fixture"]["eligible_bars_5m_count"], 152)
        self.assertEqual(packet["fixture"]["display_bars"][-1]["interval_start"],
                         "2026-12-04T10:40:00+00:00")
        inputs = evaluated.call_args.args[2]
        self.assertEqual(inputs[-1].interval_start.isoformat(),
                         "2026-12-04T10:40:00+00:00")
        self.assertTrue(all(bar.event_time <= datetime.fromisoformat(
            "2026-12-04T10:47:00+00:00") for bar in inputs))

    def test_download_completion_clock_bounds_replay_after_later_audit_recovery(self):
        raw = self.alsi_path.read_bytes()
        receipt = {
            "sha256": self.alsi_sha256,
            "byte_count": len(raw),
            "instrument_id": viewpoint.INSTRUMENT_ID,
            "interval_minutes": 5,
            "download_event_observed_at_utc": "2026-12-04T10:46:50+00:00",
            "download_completed_at_utc": "2026-12-04T10:46:55+00:00",
            "acquired_at_utc": "2026-12-04T10:47:30+00:00",
            "raw_read_at_utc": "2026-12-04T10:47:30+00:00",
            "recovered_into_audit_workspace_at": "2026-12-08T14:00:00+00:00",
        }
        metadata, bars, _ = viewpoint.load_viewpoint_alsi_capture(
            raw_bytes=raw, provenance=receipt)
        self.assertEqual(len(bars), 152)
        self.assertEqual(metadata["incomplete_rows"], 1)
        self.assertEqual(metadata["eligibility_clock_basis"], "download_completed_at_utc")
        self.assertTrue(metadata["raw_rows"][-1]["incomplete_at_acquisition"])

        capture = Path(self.temp.name) / "clock-bounded.csv"
        capture.write_bytes(raw)
        receipt_path = Path(str(capture) + ".provenance.json")
        receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
        ingest_verified_viewpoint_alsi_capture(
            path=capture, receipt_path=receipt_path, store_path=self.futures_store)
        db = sqlite3.connect(
            f"file:{self.futures_store.as_posix()}?mode=ro", uri=True)
        try:
            db.execute("PRAGMA query_only=ON")
            latest = db.execute(
                "SELECT eligible_for_replay, completion_state FROM futures_source_bars "
                "WHERE source_sha256=? ORDER BY source_row_number DESC LIMIT 1",
                (self.alsi_sha256,),
            ).fetchone()
            stored_metadata = db.execute(
                "SELECT source_metadata_json FROM futures_source_captures WHERE source_sha256=?",
                (self.alsi_sha256,),
            ).fetchone()
        finally:
            db.close()
        self.assertEqual(latest, (0, "INCOMPLETE_AT_ACQUISITION"))
        self.assertEqual(json.loads(stored_metadata[0])["eligibility_clock_basis"],
                         "download_completed_at_utc")

    def test_invalid_download_completion_clock_does_not_fall_back_to_recovery_time(self):
        raw = self.alsi_path.read_bytes()
        receipt = {
            "sha256": self.alsi_sha256,
            "byte_count": len(raw),
            "instrument_id": viewpoint.INSTRUMENT_ID,
            "interval_minutes": 5,
            "download_completed_at_utc": "2026-12-04T10:46:55",
            "recovered_into_audit_workspace_at": "2026-12-08T14:00:00+00:00",
        }
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            viewpoint.load_viewpoint_alsi_capture(raw_bytes=raw, provenance=receipt)

    def test_acquisition_and_legacy_recovery_clock_fallbacks_are_explicit(self):
        raw = self.alsi_path.read_bytes()
        common = {
            "sha256": self.alsi_sha256,
            "byte_count": len(raw),
            "instrument_id": viewpoint.INSTRUMENT_ID,
            "interval_minutes": 5,
        }
        cases = (
            ({
                **common,
                "acquired_at_utc": "2026-12-04T10:46:55+00:00",
                "recovered_into_audit_workspace_at": "2026-12-08T14:00:00+00:00",
            }, "acquired_at_utc"),
            ({
                **common,
                "recovered_into_audit_workspace_at": "2026-12-04T10:46:55+00:00",
            }, "recovered_into_audit_workspace_at"),
        )
        for receipt, expected_basis in cases:
            with self.subTest(clock=expected_basis):
                metadata, bars, _ = viewpoint.load_viewpoint_alsi_capture(
                    raw_bytes=raw, provenance=receipt)
                self.assertEqual(metadata["eligibility_clock_basis"], expected_basis)
                self.assertEqual(metadata["eligibility_cutoff_utc"],
                                 "2026-12-04T10:46:55.000000Z")
                self.assertEqual(len(bars), 152)
                self.assertEqual(metadata["incomplete_rows"], 1)

        malformed_acquisition = {
            **common,
            "acquired_at_utc": "2026-12-04T10:46:55",
            "recovered_into_audit_workspace_at": "2026-12-08T14:00:00+00:00",
        }
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            viewpoint.load_viewpoint_alsi_capture(
                raw_bytes=raw, provenance=malformed_acquisition)

    def test_shifted_five_minute_grid_and_weekend_rows_cannot_become_eligible(self):
        original = self.alsi_path.read_bytes().decode("utf-8-sig")
        for shift, expected in ((timedelta(minutes=1), "clock boundary"),
                                (timedelta(days=2), "no rows within")):
            rows = list(csv.DictReader(io.StringIO(original)))
            for row in rows:
                stamp = datetime.fromisoformat(row["Date"].replace("Z", "+00:00")) + shift
                row["Date"] = stamp.isoformat(timespec="milliseconds").replace("+00:00", "Z")
            buffer = io.StringIO()
            writer = csv.DictWriter(buffer, fieldnames=viewpoint.REQUIRED_HEADERS)
            writer.writeheader()
            writer.writerows(rows)
            raw = buffer.getvalue().encode()
            receipt = {
                "sha256": hashlib.sha256(raw).hexdigest(), "byte_count": len(raw),
                "instrument_id": viewpoint.INSTRUMENT_ID, "interval_minutes": 5,
                "recovered_into_audit_workspace_at": "2026-12-06T12:00:00+00:00",
            }
            with self.assertRaisesRegex(ValueError, expected):
                viewpoint.load_viewpoint_alsi_capture(raw_bytes=raw, provenance=receipt)

    def test_missing_source_interval_is_reported_without_filling_a_candle(self):
        rows = list(csv.DictReader(io.StringIO(self.alsi_path.read_text(encoding="utf-8-sig"))))
        removed = rows.pop(12)
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=viewpoint.REQUIRED_HEADERS)
        writer.writeheader()
        writer.writerows(rows)
        raw = buffer.getvalue().encode()
        receipt = {
            "sha256": hashlib.sha256(raw).hexdigest(), "byte_count": len(raw),
            "instrument_id": viewpoint.INSTRUMENT_ID, "interval_minutes": 5,
            "recovered_into_audit_workspace_at": "2026-12-04T12:00:00+00:00",
        }
        metadata, bars, _ = viewpoint.load_viewpoint_alsi_capture(raw_bytes=raw, provenance=receipt)
        self.assertEqual(len(metadata["same_session_gaps"]), 1)
        self.assertNotIn(removed["Date"], [bar.interval_start.isoformat() for bar in bars])
        packet = viewpoint.build_viewpoint_alsi_packet(
            timeframe="15m", hypothesis_id="opening_range_breakout",
            raw_bytes=raw, provenance=receipt)
        self.assertIn("SAME_SESSION_GAPS:1", packet["fixture"]["aggregate_warnings"])

    def test_new_local_receipt_does_not_make_old_native_rows_live(self):
        raw = self.alsi_path.read_bytes()
        receipt = {
            "sha256": self.alsi_sha256, "byte_count": len(raw),
            "instrument_id": viewpoint.INSTRUMENT_ID, "interval_minutes": 5,
            "recovered_into_audit_workspace_at": "2026-12-05T08:00:00+00:00",
        }
        packet = viewpoint.build_viewpoint_alsi_packet(
            timeframe="5m", hypothesis_id="opening_range_breakout",
            raw_bytes=raw, provenance=receipt)
        fixture = packet["fixture"]
        self.assertEqual(fixture["data_state"], "REPLAY_NATIVE_VIEWPOINT_CAPTURE")
        self.assertIn("live versus delayed status unknown", fixture["market_data_status"])
        self.assertFalse(fixture["trade_workflow_enabled"])
        self.assertFalse(fixture["execution_ready"])
        self.assertEqual(fixture["display_bars"][-1]["interval_start"],
                         "2026-12-04T10:45:00+00:00")

    def test_same_raw_hash_cannot_be_relabelled_as_another_contract_or_expiry(self):
        ingest_verified_viewpoint_alsi_capture(
            path=self.alsi_path, store_path=self.futures_store)
        raw, digest, receipt, _ = viewpoint._read_capture(self.alsi_path)
        metadata, _, _ = viewpoint.load_viewpoint_alsi_capture(self.alsi_path)
        rows = metadata["raw_rows"]
        for index, row in enumerate(rows, start=2):
            row["source_row_number"] = index
        receipt = {key: value for key, value in receipt.items() if key != "contract_id"}
        for changed in ({"contract_id": "ALSIMN-DEC26.EDM"},
                        {"expiry_date": "2026-12-18"}):
            with self.assertRaisesRegex(ProjectBFuturesStoreError, "conflicting content or identity"):
                ProjectBFuturesStore(self.futures_store).ingest_capture(
                    raw_bytes=raw, provenance=receipt,
                    metadata={**metadata, **changed, "sha256": digest}, rows=rows)

    def test_store_rejects_off_grid_rows_before_creating_a_capture(self):
        raw, _, receipt, _ = viewpoint._read_capture(self.alsi_path)
        metadata, _, _ = viewpoint.load_viewpoint_alsi_capture(self.alsi_path)
        rows = [{**row, "source_row_number": number}
                for number, row in enumerate(metadata["raw_rows"], start=2)]
        rows[0] = {**rows[0], "start": rows[0]["start"] + timedelta(minutes=1),
                   "end": rows[0]["end"] + timedelta(minutes=1)}
        with self.assertRaisesRegex(ValueError, "ordered, complete"):
            ProjectBFuturesStore(self.futures_store).ingest_capture(
                raw_bytes=raw, provenance=receipt, metadata=metadata, rows=rows)
        self.assertFalse(self.futures_store.exists())

    def test_synthetic_legacy_almi_capture_flows_through_isolated_store_and_api(self):
        self._assert_almi_ingestion(self.almi_path, self.almi_sha256)

    def _assert_almi_ingestion(self, path, digest):
        contract = viewpoint.ALMI_CAPTURE_CONTRACT
        self.assertIs(viewpoint.VERIFIED_CAPTURE_CONTRACTS[contract.contract_id], contract)
        first = ingest_verified_viewpoint_contract_capture(
            contract, path=path,
            store_path=self.futures_store)
        self.assertEqual((first["source_rows"], first["eligible_rows"]), (13, 11))
        self.assertEqual(first["source_sha256"], digest)
        original = json.loads(Path(str(path) + ".provenance.json").read_text(encoding="utf-8"))
        self.assertIsNone(original["displayed_expiry"])
        stored = ProjectBFuturesStore(self.futures_store).latest_capture(
            contract.instrument_id, contract.contract_id)
        self.assertEqual(stored["provenance"]["displayed_expiry"], "2026-12-17")
        self.assertTrue(stored["provenance"]["accepted_original_receipt_sha256"])
        response = self.client.get(
            "/api/project-b/replay?instrument=ALSIMN-DEC26.EDM&timeframe=5m")
        self.assertEqual(response.status_code, 200)
        packet = response.get_json()
        self.assertEqual(packet["fixture"]["contract_id"], contract.contract_id)
        self.assertEqual(packet["fixture"]["source_rows_count"], 13)
        self.assertEqual(packet["fixture"]["eligible_bars_5m_count"], 11)
        self.assertEqual(packet["fixture"]["sha256"], digest)
        self.assertEqual(packet["fixture"]["eligibility_clock_basis"],
                         "download_completed_at_utc")
        self.assertEqual(packet["fixture"]["display_bars"],
                         packet["fixture"]["bars_5m"])
        self.assertFalse(packet["fixture"]["execution_ready"])
        self.assertTrue(ingest_verified_viewpoint_contract_capture(
            contract, path=path,
            store_path=self.futures_store)["duplicate"])

    def test_synthetic_api_chart_and_hypothesis_share_clock_bounded_rows(self):
        captures = (
            (viewpoint.ALSI_CAPTURE_CONTRACT, self.alsi_path,
             self.alsi_path.with_suffix(".csv.provenance.json")),
            (viewpoint.ALMI_CAPTURE_CONTRACT, self.almi_path,
             Path(str(self.almi_path) + ".provenance.json")),
        )
        for contract, path, receipt_path in captures:
            with self.subTest(contract=contract.contract_id):
                ingest_verified_viewpoint_contract_capture(
                    contract, path=path, receipt_path=receipt_path,
                    store_path=self.futures_store)
                response = self.client.get(
                    "/api/project-b/replay"
                    f"?instrument={contract.instrument_id}&timeframe=5m"
                    "&hypothesis=impulse_long")
                self.assertEqual(response.status_code, 200)
                packet = response.get_json()
                metadata, bars, _ = viewpoint.load_viewpoint_contract_capture(
                    contract, path, receipt_path)
                fixture = packet["fixture"]
                self.assertEqual(fixture["contract_id"], contract.contract_id)
                self.assertEqual(fixture["sha256"], metadata["sha256"])
                self.assertEqual(fixture["eligibility_cutoff_utc"],
                                 metadata["eligibility_cutoff_utc"])
                self.assertEqual(fixture["eligibility_clock_basis"],
                                 metadata["eligibility_clock_basis"])
                self.assertEqual(len(fixture["bars_5m"]), len(bars))
                self.assertEqual(len(fixture["display_bars"]), len(bars))
                for source_bar, api_bar, chart_bar in zip(
                        bars, fixture["bars_5m"], fixture["display_bars"]):
                    expected = (
                        source_bar.interval_start.isoformat(), source_bar.open,
                        source_bar.high, source_bar.low, source_bar.close,
                        source_bar.volume,
                    )
                    for represented in (api_bar, chart_bar):
                        self.assertEqual((
                            represented["interval_start"], represented["open"],
                            represented["high"], represented["low"],
                            represented["close"], represented["volume"],
                        ), expected)
                        self.assertEqual(represented["instrument_id"],
                                         contract.instrument_id)
                signal = packet["hypothesis"]["signal"]
                bar_by_id = {bar.record_id: bar for bar in bars}
                decision_time = datetime.fromisoformat(signal["decision_time"])
                self.assertLessEqual(datetime.fromisoformat(signal["event_time"]),
                                     decision_time)
                self.assertTrue(all(
                    record_id in bar_by_id
                    and bar_by_id[record_id].event_time <= decision_time
                    for record_id in signal["input_record_ids"]))

    def test_capture_watcher_ingests_two_isolated_futures_pairs_once(self):
        from contextlib import redirect_stdout
        capture_folder = self.almi_path.parent
        seen = {}
        with io.StringIO() as output, redirect_stdout(output):
            ingest_available(capture_folder, self.futures_store, seen)
            first_lines = output.getvalue().splitlines()
            ingest_available(capture_folder, self.futures_store, seen)
            self.assertEqual(output.getvalue().splitlines(), first_lines)
        self.assertEqual(len(first_lines), 2)
        self.assertTrue(all(entry[1] == 'ok' for entry in seen.values()))
        store = ProjectBFuturesStore(self.futures_store)
        self.assertIsNotNone(store.latest_capture(
            viewpoint.ALSI_CAPTURE_CONTRACT.instrument_id,
            viewpoint.ALSI_CAPTURE_CONTRACT.contract_id))
        self.assertIsNotNone(store.latest_capture(
            viewpoint.ALMI_CAPTURE_CONTRACT.instrument_id,
            viewpoint.ALMI_CAPTURE_CONTRACT.contract_id))

    def test_legacy_almi_receipt_accepts_later_hash_only_with_exact_attribution(self):
        source = self.almi_path
        raw = source.read_bytes().replace(b'"80,000"', b'"79,999"', 1)
        self.assertNotEqual(raw, source.read_bytes())
        capture = Path(self.temp.name) / ('b' * 32 + '.csv')
        capture.write_bytes(raw)
        receipt = json.loads(Path(str(source) + '.provenance.json').read_text())
        receipt.update(sha256=hashlib.sha256(raw).hexdigest(), byte_count=len(raw),
                       request_id='b' * 32)
        receipt_path = Path(str(capture) + '.provenance.json')
        receipt_path.write_text(json.dumps(receipt))
        ingested = ingest_verified_viewpoint_contract_capture(
            viewpoint.ALMI_CAPTURE_CONTRACT, path=capture,
            receipt_path=receipt_path, store_path=self.futures_store)
        self.assertEqual(ingested['source_sha256'], receipt['sha256'])
        receipt['worksheet_name'] = 'COLLECTOR'
        receipt_path.write_text(json.dumps(receipt))
        with self.assertRaisesRegex(ValueError, 'audit receipt is invalid'):
            ingest_verified_viewpoint_contract_capture(
                viewpoint.ALMI_CAPTURE_CONTRACT, path=capture,
                receipt_path=receipt_path, store_path=self.futures_store)

    def test_mismatched_contract_receipt_still_rejected(self):
        test_contract = viewpoint.VerifiedFuturesCaptureContract(
            "TEST_FUTURE", "TEST-DEC26", "2026-12-17", "TEST_ONLY",
            self.alsi_sha256)
        _, _, receipt, _ = viewpoint._read_capture(self.alsi_path)
        with self.assertRaisesRegex(ValueError, "audit receipt is invalid"):
            viewpoint.load_viewpoint_contract_capture(
                test_contract, raw_bytes=self.alsi_path.read_bytes(),
                provenance=receipt)

    def test_get_endpoint_is_read_only_and_native_capture_cannot_enter_paper_store(self):
        ingest_verified_viewpoint_alsi_capture(
            path=self.alsi_path, store_path=self.futures_store)
        before = self.futures_store.read_bytes()
        self._assert_read_only_endpoint(self.alsi_sha256)
        self.assertEqual(self.futures_store.read_bytes(), before)

    def _assert_read_only_endpoint(self, digest):
        response = self.client.get(
            "/api/project-b/replay?instrument=ALSI-DEC26.EDM&timeframe=5m"
            "&hypothesis=opening_range_breakout")
        self.assertEqual(response.status_code, 200)
        packet = response.get_json()
        self.assertEqual(packet["fixture"]["data_state"], "REPLAY_NATIVE_VIEWPOINT_CAPTURE")
        self.assertEqual(packet["fixture"]["sha256"], digest)
        rejected = self.client.post("/api/project-b/positions", json={
            "replay_id": packet["replay_id"], "instrument": "ALSI-DEC26.EDM",
            "timeframe": "5m", "hypothesis": "opening_range_breakout",
        })
        self.assertNotEqual(rejected.status_code, 201)
        self.assertFalse(self.store.exists())

    def test_missing_capture_returns_localized_unavailable_response(self):
        missing = Path(self.temp.name) / "missing.csv"
        with patch.object(viewpoint, "CAPTURE_PATH", missing):
            response = self.client.get(
                "/api/project-b/replay?instrument=ALSI-DEC26.EDM&timeframe=5m")
        self.assertEqual(response.status_code, 503)
        self.assertIn("selected replay source is unavailable", response.get_json()["error"])

    def test_explicit_native_ingestion_is_idempotent_and_get_reads_persisted_bytes(self):
        first = ingest_verified_viewpoint_alsi_capture(
            path=self.alsi_path, store_path=self.futures_store)
        self.assertFalse(first["duplicate"])
        self.assertEqual(first["source_rows"], 154)
        self.assertEqual(first["eligible_rows"], 153)
        self.assertEqual(first["source_sha256"], self.alsi_sha256)

        before_get = self.futures_store.stat().st_mtime_ns
        response = self.client.get(
            "/api/project-b/replay?instrument=ALSI-DEC26.EDM&timeframe=5m"
            "&hypothesis=opening_range_breakout")
        self.assertEqual(response.status_code, 200)
        packet = response.get_json()
        self.assertEqual(packet["fixture"]["persistence_state"], "PERSISTED_LOCAL_CAPTURE")
        self.assertEqual(packet["fixture"]["persistence_validation"], "RAW_CSV_AND_NORMALIZED_ROWS_EQUAL")
        self.assertEqual(packet["fixture"]["persisted_at_utc"], first["ingested_at_utc"])
        self.assertEqual(packet["fixture"]["sha256"], self.alsi_sha256)
        self.assertEqual(packet["fixture"]["display_bars"][-1]["close"], 50154.0)
        self.assertEqual(self.futures_store.stat().st_mtime_ns, before_get)

        second = ingest_verified_viewpoint_alsi_capture(
            path=self.alsi_path, store_path=self.futures_store)
        self.assertTrue(second["duplicate"])
        self.assertEqual(second["ingested_at_utc"], first["ingested_at_utc"])
        stored = ProjectBFuturesStore(self.futures_store).capture_summary(self.alsi_sha256)
        self.assertEqual(stored["source_rows"], 154)
        self.assertEqual(stored["eligible_rows"], 153)
        self.assertEqual(stored["excluded_rows"], 1)
        loaded = ProjectBFuturesStore(self.futures_store).latest_capture(
            "ALSI-DEC26.EDM", "ALSI-DEC26.EDM")
        self.assertEqual(hashlib.sha256(loaded["raw_bytes"]).hexdigest(), self.alsi_sha256)
        self.assertEqual(loaded["provenance"]["sha256"], self.alsi_sha256)

    def test_corrupt_normalized_store_fails_locally_without_falling_back_to_audit_file(self):
        ingest_verified_viewpoint_alsi_capture(
            path=self.alsi_path, store_path=self.futures_store)
        connection = sqlite3.connect(self.futures_store)
        try:
            connection.execute(
                "UPDATE futures_source_bars SET close_source_units='1' "
                "WHERE source_sha256=? AND source_row_number=2", (self.alsi_sha256,))
            connection.commit()
        finally:
            connection.close()
        response = self.client.get(
            "/api/project-b/replay?instrument=ALSI-DEC26.EDM&timeframe=5m"
            "&hypothesis=opening_range_breakout")
        self.assertEqual(response.status_code, 503)
        self.assertIn("integrity check", response.get_json()["error"])

    def test_store_retains_same_timestamp_source_revisions(self):
        path = Path(self.temp.name) / "revision-test.sqlite3"
        store = ProjectBFuturesStore(path)
        start = datetime(2026, 12, 4, 10, 45, tzinfo=timezone.utc)
        common = {
            "instrument_id": "TEST_FUTURE", "contract_id": "TEST-DEC26",
            "expiry_date": "2026-12-17", "source_id": "TEST_FIXTURE_ONLY",
            "interval_minutes": 5, "market_data_status": "TEST_ONLY",
            "source_rows": 1, "eligible_rows": 1,
        }
        def import_revision(raw, close):
            digest = hashlib.sha256(raw).hexdigest()
            metadata = {**common, "sha256": digest, "byte_count": len(raw)}
            row = {
                "source_row_number": 2, "start": start,
                "end": datetime(2026, 12, 4, 10, 50, tzinfo=timezone.utc),
                "prices": {"open": Decimal("100"), "high": Decimal("102"),
                           "low": Decimal("99"), "close": Decimal(str(close))},
                "volume": 10, "eligible": True,
                "raw": {"Date": "test-only", "Close": str(close)},
            }
            return store.ingest_capture(
                raw_bytes=raw,
                provenance={"recovered_into_audit_workspace_at": "test-only"},
                metadata=metadata, rows=[row])

        import_revision(b"test-only source revision 1", 101)
        import_revision(b"test-only source revision 2", 100)
        connection = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
        try:
            connection.execute("PRAGMA query_only=ON")
            revisions = connection.execute(
                "SELECT close_source_units FROM futures_source_bars "
                "WHERE instrument_id='TEST_FUTURE' AND interval_start_utc=? ORDER BY close_source_units",
                ("2026-12-04T10:45:00.000000Z",)).fetchall()
        finally:
            connection.close()
        self.assertEqual(revisions, [("100",), ("101",)])

    def test_later_imported_backfill_cannot_replace_newer_source_bars(self):
        store = ProjectBFuturesStore(self.futures_store)
        def add_capture(label, source_start):
            raw = label.encode()
            digest = hashlib.sha256(raw).hexdigest()
            end = source_start + timedelta(minutes=5)
            return store.ingest_capture(
                raw_bytes=raw,
                provenance={"sha256": digest, "instrument_id": "TEST_FUTURE",
                            "contract_id": "TEST-DEC26"},
                metadata={"sha256": digest, "byte_count": len(raw),
                          "instrument_id": "TEST_FUTURE", "contract_id": "TEST-DEC26",
                          "expiry_date": "2026-12-17", "source_id": "TEST_FIXTURE_ONLY",
                          "interval_minutes": 5, "market_data_status": "TEST_ONLY",
                          "source_rows": 1, "eligible_rows": 1},
                rows=[{"source_row_number": 2, "start": source_start, "end": end,
                       "prices": {name: Decimal("101") for name in
                                  ("open", "high", "low", "close")},
                       "volume": 1, "eligible": True,
                       "raw": {"fixture": label}}])
        newer = datetime(2026, 12, 4, 15, 25, tzinfo=timezone.utc)
        add_capture("newer source", newer)
        add_capture("older backfill imported later", newer - timedelta(hours=2))
        selected = store.latest_capture("TEST_FUTURE", "TEST-DEC26")
        self.assertEqual(selected["source_sha256"], hashlib.sha256(b"newer source").hexdigest())

    def test_contract_rollover_and_three_clocks_remain_separate(self):
        path = Path(self.temp.name) / "rollover-test.sqlite3"
        store = ProjectBFuturesStore(path)
        source_start = datetime(2026, 12, 4, 10, 45, tzinfo=timezone.utc)
        acquisition = "2026-12-04T11:00:00+00:00"
        receipts = {}
        for contract_id, expiry, close in (
                ("TEST-DEC26", "2026-12-17", "101"),
                ("TEST-MAR27", "2027-03-18", "202")):
            raw = f"test-only {contract_id}".encode()
            digest = hashlib.sha256(raw).hexdigest()
            row = {
                "source_row_number": 2, "start": source_start,
                "end": source_start + timedelta(minutes=5),
                "prices": {"open": Decimal(close), "high": Decimal(close),
                           "low": Decimal(close), "close": Decimal(close)},
                "volume": 1, "eligible": True, "raw": {"contract": contract_id},
            }
            receipts[contract_id] = store.ingest_capture(
                raw_bytes=raw,
                provenance={"recovered_into_audit_workspace_at": acquisition,
                            "sha256": digest, "contract_id": contract_id},
                metadata={"instrument_id": "TEST_FUTURE", "contract_id": contract_id,
                          "expiry_date": expiry, "source_id": "TEST_FIXTURE_ONLY",
                          "interval_minutes": 5, "market_data_status": "TEST_ONLY",
                          "source_rows": 1, "eligible_rows": 1,
                          "sha256": digest, "byte_count": len(raw)},
                rows=[row])
        for contract_id, expiry, close in (
                ("TEST-DEC26", "2026-12-17", "101"),
                ("TEST-MAR27", "2027-03-18", "202")):
            loaded = store.latest_capture("TEST_FUTURE", contract_id)
            self.assertEqual(loaded["metadata"]["expiry_date"], expiry)
            self.assertEqual(loaded["normalized_rows"][0]["close_source_units"], close)
            self.assertEqual(loaded["provenance"]["recovered_into_audit_workspace_at"], acquisition)
            self.assertLess(source_start, datetime.fromisoformat(acquisition))
            self.assertLess(datetime.fromisoformat(acquisition),
                            datetime.fromisoformat(loaded["ingested_at_utc"].replace("Z", "+00:00")))
            self.assertEqual(loaded["ingested_at_utc"], receipts[contract_id]["ingested_at_utc"])
        self.assertIsNone(store.latest_capture("TEST_FUTURE", "TEST-UNKNOWN"))
        with self.assertRaises(TypeError):
            store.latest_capture("TEST_FUTURE")


if __name__ == "__main__":
    unittest.main()
