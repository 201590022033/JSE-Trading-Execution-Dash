import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from flask import Flask

import project_b_viewpoint_replay as viewpoint
from project_b_futures_store import ProjectBFuturesStore, ingest_verified_viewpoint_contract_capture
from project_b_paper import paper_workspace
from project_b_revision_timeline import (
    ACQUISITION_AS_OF,
    LEGACY_RECOVERY_AS_OF,
    LATEST_RETAINED,
    TimelineObservation,
    _clock_fields,
    select_revision_timeline,
)


UTC = timezone.utc
START = datetime(2026, 12, 4, 10, 0, tzinfo=UTC)


def observation(
    *,
    close="100",
    capture_id=None,
    at=START + timedelta(minutes=6),
    basis="download_completed_at_utc",
    instrument="ALSI-DEC26.EDM",
    contract="ALSI-DEC26.EDM",
    start=START,
):
    legacy = at if basis == "recovered_into_audit_workspace_at" else START + timedelta(days=1)
    downloaded = at if basis == "download_completed_at_utc" else None
    acquired = at if basis == "acquired_at_utc" else None
    return TimelineObservation(
        source_id="IRESS_VIEWPOINT_NATIVE",
        instrument_id=instrument,
        contract_id=contract,
        expiry_date="2026-12-17",
        interval_start=start,
        interval_end=start + timedelta(minutes=5),
        open=Decimal("99"),
        high=max(Decimal("101"), Decimal(close)),
        low=Decimal("98"),
        close=Decimal(close),
        volume=10,
        capture_id=capture_id or hashlib.sha256(
            f"{instrument}|{contract}|{close}|{at.isoformat()}|{basis}".encode()
        ).hexdigest(),
        download_completed_at_utc=downloaded,
        acquired_at_utc=acquired,
        legacy_recovery_at_utc=legacy,
        effective_eligibility_at_utc=at,
        clock_basis=basis,
        ingested_at_utc=at + timedelta(seconds=2),
    )


class RevisionTimelineSelectionTests(unittest.TestCase):
    def test_cached_versions_and_provenance_return_independent_dictionaries(self):
        item = observation()
        version = item.source_version
        with patch("project_b_revision_timeline._iso", side_effect=AssertionError("recomputed")):
            self.assertEqual(item.source_version, version)

        first = item.provenance()
        first["capture_id"] = "caller-change"
        with patch("project_b_revision_timeline._iso", side_effect=AssertionError("recomputed")):
            second = item.provenance()
        self.assertEqual(second["capture_id"], item.capture_id)
        self.assertEqual(second["source_version"], version)
        self.assertIsNot(first, second)

    def test_selects_original_before_revision_and_new_revision_after_acquisition(self):
        first = observation(close="100", at=START + timedelta(minutes=6), capture_id="first")
        revised = observation(close="101", at=START + timedelta(minutes=12), capture_id="revised")
        before = select_revision_timeline(
            (first, revised),
            replay_mode=ACQUISITION_AS_OF,
            decision_cutoff=START + timedelta(minutes=10),
        )
        after = select_revision_timeline(
            (first, revised),
            replay_mode=ACQUISITION_AS_OF,
            decision_cutoff=START + timedelta(minutes=13),
        )
        self.assertEqual(before["selected_observations"][0]["close"], Decimal("100"))
        self.assertEqual(after["selected_observations"][0]["close"], Decimal("101"))

    def test_selects_three_or_more_versions_by_the_as_of_cutoff(self):
        versions = (
            observation(close="100", at=START + timedelta(minutes=6), capture_id="v1"),
            observation(close="101", at=START + timedelta(minutes=11), capture_id="v2"),
            observation(close="102", at=START + timedelta(minutes=16), capture_id="v3"),
        )
        result = select_revision_timeline(
            versions,
            replay_mode=ACQUISITION_AS_OF,
            decision_cutoff=START + timedelta(minutes=14),
        )
        selected = result["selected_observations"][0]
        self.assertEqual(selected["close"], Decimal("101"))
        self.assertEqual(selected["retained_revision_count"], 2)
        self.assertEqual(selected["selected_revision"], 2)

    def test_identical_captures_deduplicate_values_and_preserve_distinct_provenance(self):
        first = observation(close="100", at=START + timedelta(minutes=6), capture_id="same-capture")
        duplicate = first
        repeat = observation(close="100", at=START + timedelta(minutes=8), capture_id="second-capture")
        result = select_revision_timeline(
            (first, duplicate, repeat),
            replay_mode=ACQUISITION_AS_OF,
            decision_cutoff=START + timedelta(minutes=10),
        )
        selected = result["selected_observations"][0]
        self.assertEqual(selected["retained_revision_count"], 1)
        self.assertEqual(len(selected["source_provenance"]), 2)
        self.assertEqual(
            {item["capture_id"] for item in selected["source_provenance"]},
            {"same-capture", "second-capture"},
        )

    def test_different_instruments_and_exact_contracts_remain_separate(self):
        records = (
            observation(instrument="ALSI-DEC26.EDM", contract="ALSI-DEC26.EDM"),
            observation(instrument="ALSIMN-DEC26.EDM", contract="ALSIMN-DEC26.EDM"),
            observation(instrument="ALSI-MAR27.EDM", contract="ALSI-MAR27.EDM"),
        )
        result = select_revision_timeline(records, replay_mode=LATEST_RETAINED)
        self.assertEqual(len(result["selected_observations"]), 3)
        identities = {
            (item["instrument_id"], item["contract_id"])
            for item in result["selected_observations"]
        }
        self.assertEqual(len(identities), 3)

    def test_repeated_execution_is_deterministic_for_reordered_inputs(self):
        records = (
            observation(close="100", at=START + timedelta(minutes=6), capture_id="a"),
            observation(close="101", at=START + timedelta(minutes=12), capture_id="b"),
            observation(close="102", at=START + timedelta(minutes=15), capture_id="c"),
        )
        left = select_revision_timeline(records, replay_mode=LATEST_RETAINED)
        right = select_revision_timeline(tuple(reversed(records)), replay_mode=LATEST_RETAINED)
        self.assertEqual(left, right)

    def test_equal_time_conflicting_revisions_are_reported_not_selected(self):
        at = START + timedelta(minutes=8)
        result = select_revision_timeline(
            (
                observation(close="100", at=at, capture_id="a"),
                observation(close="101", at=at, capture_id="b"),
            ),
            replay_mode=ACQUISITION_AS_OF,
            decision_cutoff=START + timedelta(minutes=10),
        )
        self.assertEqual(result["selected_observations"], [])
        self.assertEqual(result["ambiguous_candle_count"], 1)
        self.assertEqual(len(result["unresolved_ambiguities"][0]["conflicting_source_versions"]), 2)

    def test_malformed_preferred_clock_fails_closed_without_fallback(self):
        with self.assertRaisesRegex(ValueError, "download_completed_at_utc"):
            _clock_fields(
                {
                    "download_completed_at_utc": "not-a-time",
                    "acquired_at_utc": "2026-12-04T10:06:00Z",
                },
                START + timedelta(hours=1),
            )

    def test_capture_clock_hierarchy_selects_download_then_acquisition_then_recovery(self):
        recovery = START + timedelta(hours=1)
        downloaded = START + timedelta(minutes=6)
        acquired = START + timedelta(minutes=7)
        self.assertEqual(
            _clock_fields({
                "download_completed_at_utc": downloaded.isoformat(),
                "acquired_at_utc": acquired.isoformat(),
            }, recovery)[3:],
            (downloaded, "download_completed_at_utc"),
        )
        self.assertEqual(
            _clock_fields({"acquired_at_utc": acquired.isoformat()}, recovery)[3:],
            (acquired, "acquired_at_utc"),
        )
        self.assertEqual(
            _clock_fields({}, recovery)[3:],
            (recovery, "recovered_into_audit_workspace_at"),
        )

    def test_legacy_recovery_clock_is_separate_and_explicitly_limited(self):
        legacy = observation(
            close="100",
            capture_id="legacy",
            at=START + timedelta(minutes=7),
            basis="recovered_into_audit_workspace_at",
        )
        acquired = observation(
            close="101",
            capture_id="acquired",
            at=START + timedelta(minutes=8),
            basis="acquired_at_utc",
        )
        cutoff = START + timedelta(minutes=10)
        acquisition = select_revision_timeline(
            (legacy, acquired), replay_mode=ACQUISITION_AS_OF, decision_cutoff=cutoff)
        recovery = select_revision_timeline(
            (legacy, acquired), replay_mode=LEGACY_RECOVERY_AS_OF, decision_cutoff=cutoff)
        self.assertEqual(acquisition["selected_observations"][0]["close"], Decimal("101"))
        self.assertEqual(recovery["selected_observations"][0]["close"], Decimal("100"))
        self.assertIn("not evidence of historical market availability", recovery["effective_eligibility_clock"])

    def test_incomplete_candles_are_excluded_at_the_decision_cutoff(self):
        incomplete = observation(
            at=START + timedelta(minutes=4),
            capture_id="unfinished",
        )
        later = observation(
            start=START + timedelta(minutes=5),
            at=START + timedelta(minutes=11),
            capture_id="complete",
        )
        result = select_revision_timeline(
            (incomplete, later),
            replay_mode=ACQUISITION_AS_OF,
            decision_cutoff=START + timedelta(minutes=12),
        )
        self.assertEqual(len(result["selected_observations"]), 1)
        self.assertEqual(
            result["excluded_observation_counts"]["CANDLE_NOT_COMPLETE_AT_CAPTURE"], 1)

    def test_observations_after_cutoff_never_enter_selected_series(self):
        available = observation(close="100", at=START + timedelta(minutes=7), capture_id="known")
        future = observation(close="101", at=START + timedelta(minutes=15), capture_id="future")
        result = select_revision_timeline(
            (available, future),
            replay_mode=ACQUISITION_AS_OF,
            decision_cutoff=START + timedelta(minutes=10),
        )
        selected = result["selected_observations"]
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]["close"], Decimal("100"))
        self.assertLessEqual(selected[0]["effective_eligibility_at_utc"], START + timedelta(minutes=10))


class RevisionTimelineIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store_path = Path(self.temp.name) / "futures.sqlite3"
        self.store = ProjectBFuturesStore(self.store_path)
        receipt = json.loads(viewpoint.CAPTURE_RECEIPT_PATH.read_text(encoding="utf-8"))
        receipt["download_completed_at_utc"] = "2026-12-08T12:00:00Z"
        receipt_path = Path(self.temp.name) / "capture.provenance.json"
        receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
        ingest_verified_viewpoint_contract_capture(
            viewpoint.ALSI_CAPTURE_CONTRACT,
            path=viewpoint.CAPTURE_PATH,
            receipt_path=receipt_path,
            store_path=self.store_path,
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_api_chart_and_hypothesis_share_one_selected_timeline(self):
        app = Flask(__name__)
        app.config.update(
            TESTING=True,
            PROJECT_B_FUTURES_STORE_PATH=self.store_path,
        )
        app.register_blueprint(paper_workspace)
        response = app.test_client().get(
            "/api/project-b/replay?instrument=ALSI-DEC26.EDM"
            "&timeframe=5m&hypothesis=impulse_long&replay_mode=LATEST_RETAINED"
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        packet = response.get_json()
        fixture = packet["fixture"]
        timeline = fixture["revision_timeline"]
        self.assertEqual(fixture["data_state"], "REPLAY_NATIVE_VIEWPOINT_TIMELINE")
        self.assertEqual(timeline["replay_mode"], LATEST_RETAINED)
        self.assertEqual(len(fixture["bars_5m"]), timeline["selected_observation_count"])
        chart_ids = {bar["record_id"] for bar in fixture["bars_5m"]}
        self.assertTrue(set(packet["hypothesis"]["signal"]["input_record_ids"]) <= chart_ids)
        cutoff = datetime.fromisoformat(timeline["decision_cutoff_utc"].replace("Z", "+00:00"))
        self.assertTrue(all(
            datetime.fromisoformat(bar["event_time"].replace("Z", "+00:00")) <= cutoff
            and datetime.fromisoformat(bar["available_time"].replace("Z", "+00:00")) <= cutoff
            for bar in fixture["bars_5m"]
        ))
        self.assertTrue(timeline["read_only"])

    def test_as_of_api_requires_a_cutoff_and_does_not_change_store_bytes(self):
        before = hashlib.sha256(self.store_path.read_bytes()).hexdigest()
        app = Flask(__name__)
        app.config.update(TESTING=True, PROJECT_B_FUTURES_STORE_PATH=self.store_path)
        app.register_blueprint(paper_workspace)
        client = app.test_client()
        missing_cutoff = client.get(
            "/api/project-b/replay?instrument=ALSI-DEC26.EDM"
            "&replay_mode=ACQUISITION_AS_OF"
        )
        self.assertEqual(missing_cutoff.status_code, 400)
        cutoff = "2026-12-09T00:00:00Z"
        response = client.get(
            "/api/project-b/replay?instrument=ALSI-DEC26.EDM"
            f"&replay_mode=ACQUISITION_AS_OF&decision_cutoff_utc={cutoff}"
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        no_legacy_almi = client.get(
            "/api/project-b/replay?instrument=ALSIMN-DEC26.EDM"
            "&replay_mode=LEGACY_RECOVERY_AS_OF&decision_cutoff_utc=2026-12-09T00%3A00%3A00Z"
        )
        self.assertEqual(no_legacy_almi.status_code, 404)
        self.assertEqual(
            no_legacy_almi.get_json()["revision_timeline"]["selected_observation_count"], 0)
        after = hashlib.sha256(self.store_path.read_bytes()).hexdigest()
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
