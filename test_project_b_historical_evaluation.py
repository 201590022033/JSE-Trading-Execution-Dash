import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch
from zoneinfo import ZoneInfo

from project_b_hypotheses import HypothesisSignal
from project_b_revision_timeline import TimelineObservation
from project_b_viewpoint_replay import VerifiedFuturesCaptureContract
from project_b_historical_evaluation import (
    evaluate_contract_observations,
    run_frozen_hypothesis_evaluation,
)


SAST = ZoneInfo("Africa/Johannesburg")
CONTRACT = VerifiedFuturesCaptureContract(
    "ALSIMN-DEC26.EDM",
    "ALSIMN-DEC26.EDM",
    "2026-12-17",
    "TEST_NATIVE_ALMI",
    "0" * 64,
)


def observation(index, *, close=100, high=101, capture_offset=0, contract=CONTRACT):
    start = datetime(2026, 12, 8, 8, 30, tzinfo=SAST) + timedelta(minutes=5 * index)
    end = start + timedelta(minutes=5)
    captured = end + timedelta(minutes=capture_offset)
    return TimelineObservation(
        source_id=contract.source_id,
        instrument_id=contract.instrument_id,
        contract_id=contract.contract_id,
        expiry_date=contract.expiry_date,
        interval_start=start,
        interval_end=end,
        open=Decimal("100"),
        high=Decimal(str(high)),
        low=Decimal("99"),
        close=Decimal(str(close)),
        volume=100,
        capture_id=f"{contract.instrument_id}-capture-{index}-{capture_offset}-{high}",
        download_completed_at_utc=captured,
        acquired_at_utc=None,
        legacy_recovery_at_utc=captured,
        effective_eligibility_at_utc=captured,
        clock_basis="download_completed_at_utc",
        ingested_at_utc=captured,
    )


class FrozenHypothesisEvaluationTests(unittest.TestCase):
    def test_acquisition_reselects_revisions_at_each_decision_timestamp(self):
        source = [
            observation(0),
            observation(1),
            observation(2),
            observation(3, close=102, high=103),
            observation(4, close=102, high=103),
            observation(0, high=104, capture_offset=20),
        ]
        result = evaluate_contract_observations(
            CONTRACT,
            source,
            {"capture_count": 6, "read_only": True},
        )
        acquisition_rows = {
            row["decision_timestamp_utc"]: row
            for row in result["evaluations"]
            if row["replay_mode"] == "ACQUISITION_AS_OF"
            and row["hypothesis_id"] == "opening_range_breakout"
        }
        before_revision = datetime(2026, 12, 8, 8, 50, tzinfo=SAST).astimezone(
            timezone.utc
        ).isoformat(timespec="microseconds").replace("+00:00", "Z")
        after_revision = datetime(2026, 12, 8, 8, 55, tzinfo=SAST).astimezone(
            timezone.utc
        ).isoformat(timespec="microseconds").replace("+00:00", "Z")

        before = acquisition_rows[before_revision]
        after = acquisition_rows[after_revision]
        self.assertEqual(before["signal_side"], "LONG")
        self.assertEqual(after["signal_side"], "NO_SIGNAL")
        before_versions = {
            result["provenance_catalog"][ref]["source_version"]
            for ref in before["input_observation_refs"]
        }
        after_versions = {
            result["provenance_catalog"][ref]["source_version"]
            for ref in after["input_observation_refs"]
        }
        self.assertNotEqual(before_versions, after_versions)
        for ref in before["input_observation_refs"]:
            provenance = result["provenance_catalog"][ref]["source_provenance"]
            self.assertTrue(all(
                item["effective_eligibility_at_utc"] <= before_revision
                for item in provenance
            ))
        self.assertFalse(before["point_in_time_claim"])

    def test_latest_retained_is_marked_diagnostic_not_point_in_time(self):
        source = [
            observation(0),
            observation(1),
            observation(2),
            observation(3, close=102, high=103),
            observation(4, close=102, high=103),
            observation(0, high=104, capture_offset=20),
        ]
        result = evaluate_contract_observations(
            CONTRACT,
            source,
            {"capture_count": 6, "read_only": True},
        )
        rows = [
            row for row in result["evaluations"]
            if row["replay_mode"] == "LATEST_RETAINED"
            and row["hypothesis_id"] == "opening_range_breakout"
        ]
        self.assertTrue(rows)
        self.assertTrue(all(not row["point_in_time_claim"] for row in rows))
        self.assertEqual(rows[3]["signal_side"], "NO_SIGNAL")

    def test_matrix_has_every_frozen_hypothesis_and_reports_unavailable_reasons(self):
        result = evaluate_contract_observations(
            CONTRACT,
            [observation(0), observation(1), observation(2), observation(3)],
            {"capture_count": 4, "read_only": True},
        )
        self.assertEqual(
            {row["hypothesis_id"] for row in result["summaries"]},
            {
                "opening_range_breakout",
                "vwap_trend_continuation",
                "impulse_long",
                "impulse_short",
            },
        )
        self.assertEqual(len(result["summaries"]), 12)
        vwap = next(
            row for row in result["summaries"]
            if row["replay_mode"] == "LATEST_RETAINED"
            and row["hypothesis_id"] == "vwap_trend_continuation"
        )
        self.assertEqual(
            sum(vwap["rejection_reasons"].values()),
            vwap["unavailable_evaluations"],
        )
        self.assertIn(
            "SOURCE_VWAP_OR_VOLUME_UNAVAILABLE",
            vwap["rejection_reasons"],
        )
        self.assertIn("source-reported VWAP", vwap["requirements"])

    def test_candidate_rows_retain_observation_identifiers_and_receipt_provenance(self):
        result = evaluate_contract_observations(
            CONTRACT,
            [observation(i) for i in range(4)],
            {"capture_count": 4, "read_only": True},
        )
        row = next(
            item for item in result["evaluations"]
            if item["replay_mode"] == "ACQUISITION_AS_OF"
            and item["hypothesis_id"] == "opening_range_breakout"
            and item["current_observation_eligible"]
        )
        self.assertTrue(row["input_record_ids"])
        self.assertTrue(row["input_observation_refs"])
        provenance = result["provenance_catalog"][row["current_observation_ref"]]
        self.assertEqual(provenance["contract_id"], CONTRACT.contract_id)
        self.assertEqual(
            provenance["source_provenance"][0]["clock_basis"],
            "download_completed_at_utc",
        )

    def test_unavailable_decisions_keep_older_context_provenance_separate_from_inputs(self):
        result = evaluate_contract_observations(
            CONTRACT,
            [
                observation(0, capture_offset=5),
                observation(1, capture_offset=10),
            ],
            {"capture_count": 2, "read_only": True},
        )
        decision_time = datetime(2026, 12, 8, 8, 40, tzinfo=SAST).astimezone(
            timezone.utc
        ).isoformat(timespec="microseconds").replace("+00:00", "Z")
        row = next(
            item for item in result["evaluations"]
            if item["replay_mode"] == "ACQUISITION_AS_OF"
            and item["hypothesis_id"] == "opening_range_breakout"
            and item["decision_timestamp_utc"] == decision_time
        )

        self.assertFalse(row["current_observation_eligible"])
        self.assertEqual(row["unavailable_reason"], "NO_ELIGIBLE_CANDLE_AT_DECISION_TIME")
        self.assertEqual(row["available_observation_count"], 1)
        self.assertEqual(row["input_record_ids"], [])
        self.assertEqual(row["input_observation_refs"], [])
        self.assertEqual(len(row["available_context_record_ids"]), 1)
        self.assertEqual(len(row["available_context_observation_refs"]), 1)
        provenance = result["provenance_catalog"][
            row["available_context_observation_refs"][0]
        ]["source_provenance"][0]
        self.assertEqual(
            provenance["clock_basis"],
            "download_completed_at_utc",
        )
        self.assertLessEqual(
            provenance["effective_eligibility_at_utc"],
            decision_time,
        )

    def test_confirmation_rows_keep_both_instruments_available_context(self):
        alsi_contract = VerifiedFuturesCaptureContract(
            "ALSI-DEC26.EDM",
            "ALSI-DEC26.EDM",
            "2026-12-17",
            "TEST_NATIVE_ALSI",
            "1" * 64,
        )

        def load_observations(contract, _store):
            return (
                [
                    observation(0, capture_offset=5, contract=contract),
                    observation(1, capture_offset=10, contract=contract),
                ],
                {"capture_count": 2, "read_only": True},
            )

        with patch(
            "project_b_revision_timeline.load_retained_observations",
            side_effect=load_observations,
        ):
            result = run_frozen_hypothesis_evaluation(
                store=object(),
                contracts=(CONTRACT, alsi_contract),
            )

        decision_time = datetime(2026, 12, 8, 8, 40, tzinfo=SAST).astimezone(
            timezone.utc
        ).isoformat(timespec="microseconds").replace("+00:00", "Z")
        row = next(
            item for item in result["evaluations"]
            if item.get("variant") == "EXACT_TIME_ALSI_CONFIRMATION"
            and item["replay_mode"] == "ACQUISITION_AS_OF"
            and item["hypothesis_id"] == "opening_range_breakout"
            and item["decision_timestamp_utc"] == decision_time
        )

        self.assertEqual(row["input_observation_refs"], [])
        self.assertEqual(len(row["available_context_record_ids"]), 2)
        self.assertEqual(len(row["available_context_observation_refs"]), 2)
        self.assertEqual(
            {result["observation_provenance"][ref]["instrument_id"]
             for ref in row["available_context_observation_refs"]},
            {"ALSIMN-DEC26.EDM", "ALSI-DEC26.EDM"},
        )


class FuturesConfirmationIdentityTests(unittest.TestCase):
    def test_explicit_december_contract_pair_can_be_confirmed_without_price_mixing(self):
        instant = datetime(2026, 12, 8, 9, 0, tzinfo=SAST)
        primary = HypothesisSignal(
            hypothesis_id="opening_range_breakout",
            instrument_id="ALSIMN-DEC26.EDM",
            session_id="JSE-EDM-2026-12-08",
            session_date="2026-12-08",
            event_time=instant,
            decision_time=instant,
            side=1,
            available=True,
            reason=None,
            values={"close": 100},
            input_record_ids=("almi-record",),
        )
        companion = HypothesisSignal(
            hypothesis_id="opening_range_breakout",
            instrument_id="ALSI-DEC26.EDM",
            session_id="JSE-EDM-2026-12-08",
            session_date="2026-12-08",
            event_time=instant,
            decision_time=instant,
            side=1,
            available=True,
            reason=None,
            values={"close": 200},
            input_record_ids=("alsi-record",),
        )
        from project_b_hypotheses import apply_alsi_confirmation

        confirmed = apply_alsi_confirmation(
            primary,
            companion,
            expected_primary_instrument_id="ALSIMN-DEC26.EDM",
            expected_alsi_instrument_id="ALSI-DEC26.EDM",
        )
        self.assertTrue(confirmed.available)
        self.assertEqual(confirmed.side, 1)
        self.assertEqual(confirmed.input_record_ids, ("almi-record", "alsi-record"))

        wrong_pair = apply_alsi_confirmation(
            primary,
            companion,
            expected_primary_instrument_id="ALSIMN-DEC26.EDM",
            expected_alsi_instrument_id="ALSI-MAR27.EDM",
        )
        self.assertFalse(wrong_pair.available)
        self.assertEqual(wrong_pair.reason, "ALSI_CONFIRMATION_NOT_TIME_ALIGNED")


if __name__ == "__main__":
    unittest.main()
