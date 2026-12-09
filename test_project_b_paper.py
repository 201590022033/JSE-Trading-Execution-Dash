import hashlib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from flask import Flask

import project_b_paper
from project_b_paper import paper_workspace


def _matrix_fixture(context_count=0):
    evaluation_id = "a" * 64
    observation_ref = "b" * 64
    provenance = {
        "source_id": "VIEWPOINT_NATIVE",
        "instrument_id": "ALSI-DEC26.EDM",
        "contract_id": "ALSI-DEC26.EDM",
        "expiry_date": "2026-12-17",
        "interval_start_utc": "2026-12-08T06:00:00Z",
        "interval_end_utc": "2026-12-08T06:05:00Z",
        "source_version": "c" * 64,
        "selected_revision": 2,
        "revision_status": "REVISED",
        "retained_revision_count": 2,
        "selection_mode": "ACQUISITION_AS_OF",
        "source_provenance": [{
            "clock_basis": "DOWNLOAD_COMPLETION",
            "effective_eligibility_at_utc": "2026-12-08T06:07:00Z",
        }],
    }
    refs = [f"{number:064x}" for number in range(10, 10 + context_count)]
    catalog = {observation_ref: provenance}
    catalog.update({reference: provenance for reference in refs})
    row = {
        "evaluation_id": evaluation_id,
        "instrument_id": "ALSI-DEC26.EDM",
        "contract_id": "ALSI-DEC26.EDM",
        "expiry_date": "2026-12-17",
        "hypothesis_id": "opening_range_breakout",
        "hypothesis_version": "frozen-v1",
        "replay_mode": "ACQUISITION_AS_OF",
        "decision_timestamp_utc": "2026-12-08T06:05:00Z",
        "selection_cutoff_utc": "2026-12-08T06:05:00Z",
        "point_in_time_claim": False,
        "current_observation_eligible": True,
        "current_observation_ref": observation_ref,
        "available_observation_count": context_count,
        "signal_available": False,
        "signal_side": "NO_SIGNAL",
        "unavailable_reason": "INSUFFICIENT_SESSION_PREFIX",
        "input_record_ids": ["record-1"],
        "input_observation_refs": [],
        "available_context_record_ids": [f"record-{i}" for i in range(context_count)],
        "available_context_observation_refs": refs,
        "alsi_confirmation": None,
    }
    summary = {
        "instrument_id": "ALSI-DEC26.EDM",
        "contract_id": "ALSI-DEC26.EDM",
        "expiry_date": "2026-12-17",
        "hypothesis_id": "opening_range_breakout",
        "hypothesis_version": "frozen-v1",
        "replay_mode": "ACQUISITION_AS_OF",
        "evaluated_decisions": 3,
        "available_observations": context_count,
        "eligible_decisions": 0,
        "long_signals": 0,
        "short_signals": 0,
        "neutral_outcomes": 0,
        "unavailable_evaluations": 3,
        "rejection_reasons": {"INSUFFICIENT_SESSION_PREFIX": 3},
        "session_coverage_count": 1,
        "session_dates": ["2026-12-08"],
        "gap_exclusions": {},
        "cutoff_exclusion_occurrences": {},
        "unique_within_session_gap_boundaries": 0,
        "unique_missing_five_minute_slots": 0,
    }
    result = {
        "evaluation_version": "frozen-v1",
        "replay_modes": {
            "ACQUISITION_AS_OF": "Per-decision acquisition-clock selection.",
        },
        "summaries": [summary],
        "evaluations": [row],
        "observation_provenance": catalog,
    }
    return result, evaluation_id


class ProjectBPaperTests(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__)
        app.register_blueprint(paper_workspace)
        self.client = app.test_client()

    def test_page_exposes_paper_only_session_alert(self):
        response = self.client.get('/project-b/paper')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Paper session loss alert', response.data)
        self.assertIn(b'provisional brokerage', response.data)

    def test_long_paper_fill_reports_gross_and_both_provisional_fees(self):
        response = self.client.post('/project-b/paper', data={
            'side': 'long', 'quantity': '2', 'entry': '100', 'exit': '120',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'R40.00', response.data)
        self.assertIn(b'R50.00 ex VAT', response.data)

    def test_short_paper_fill_reports_positive_gross_when_price_falls(self):
        response = self.client.post('/project-b/paper', data={
            'side': 'short', 'quantity': '2', 'entry': '120', 'exit': '100',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'R40.00', response.data)

    def test_fractional_invalid_and_excessive_contract_inputs_are_rejected(self):
        for quantity in ('1.5', '-1', '100001', 'NaN'):
            with self.subTest(quantity=quantity):
                response = self.client.post('/project-b/paper', data={
                    'side': 'long', 'quantity': quantity, 'entry': '100', 'exit': '120',
                })
                self.assertEqual(response.status_code, 422)

    def test_unknown_side_nonfinite_or_out_of_range_prices_are_rejected(self):
        invalid_rows = (
            ('buy', '1', '100', '120'),
            ('long', '1', 'NaN', '120'),
            ('long', '1', '-1', '120'),
            ('long', '1', '100', '10000001'),
        )
        for side, quantity, entry, exit_price in invalid_rows:
            with self.subTest(side=side, entry=entry, exit=exit_price):
                response = self.client.post('/project-b/paper', data={
                    'side': side, 'quantity': quantity, 'entry': entry, 'exit': exit_price,
                })
                self.assertEqual(response.status_code, 422)

    def test_matrix_endpoint_returns_summary_only_and_keeps_unavailable_distinct(self):
        result, _ = _matrix_fixture()
        with patch("project_b_paper._frozen_hypothesis_matrix", return_value=(result, "d" * 64)):
            response = self.client.get(
                "/api/project-b/hypothesis-matrix?replay_mode=ACQUISITION_AS_OF"
            )
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertEqual(len(body["summaries"]), 1)
        self.assertEqual(body["summaries"][0]["unavailable_evaluations"], 3)
        self.assertEqual(body["summaries"][0]["neutral_outcomes"], 0)
        self.assertEqual(body["summaries"][0]["latest_evaluation_id"], "a" * 64)
        self.assertNotIn("evaluations", body)

    def test_matrix_detail_caps_context_and_redacts_indicator_values(self):
        result, evaluation_id = _matrix_fixture(context_count=30)
        with patch("project_b_paper._frozen_hypothesis_matrix", return_value=(result, "d" * 64)):
            response = self.client.get(
                f"/api/project-b/hypothesis-matrix/{evaluation_id}"
            )
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertEqual(body["decision_timestamp_utc"], body["selection_cutoff_utc"])
        self.assertEqual(len(body["context_record_ids"]), 20)
        self.assertTrue(body["provenance_truncated"])
        self.assertTrue(body["signal_values_redacted"])
        self.assertNotIn("signal_values", body)
        self.assertEqual(body["source_provenance"][0]["source_provenance"][0]["clock_basis"],
                         "DOWNLOAD_COMPLETION")

    def test_matrix_rejects_unknown_mode_without_loading_retained_store(self):
        with patch("project_b_paper._frozen_hypothesis_matrix") as load_matrix:
            response = self.client.get(
                "/api/project-b/hypothesis-matrix?replay_mode=UNKNOWN"
            )
        self.assertEqual(response.status_code, 400)
        load_matrix.assert_not_called()

    def test_matrix_fallback_reuses_existing_evaluator_when_no_matching_evidence(self):
        result, _ = _matrix_fixture()
        with TemporaryDirectory() as folder:
            store_path = Path(folder) / "futures.sqlite3"
            store_path.write_bytes(b"isolated test store")
            with (
                patch.object(
                    project_b_paper, "ProjectBFuturesStore",
                    return_value=SimpleNamespace(path=store_path),
                ),
                patch.object(
                    project_b_paper, "_HYPOTHESIS_EVIDENCE_PATH",
                    Path(folder) / "missing-evidence.json.gz",
                ),
                patch.object(project_b_paper, "_HYPOTHESIS_MATRIX_CACHE_KEY", None),
                patch.object(project_b_paper, "_HYPOTHESIS_MATRIX_CACHE", None),
                patch(
                    "project_b_historical_evaluation.run_frozen_hypothesis_evaluation",
                    return_value=result,
                ) as evaluate,
            ):
                loaded, fingerprint = project_b_paper._frozen_hypothesis_matrix()
        self.assertEqual(fingerprint, hashlib.sha256(b"isolated test store").hexdigest())
        self.assertIs(loaded, result)
        evaluate.assert_called_once()

    def test_archived_matrix_context_is_joined_to_its_matching_decision(self):
        result, _ = _matrix_fixture()
        row = result["evaluations"][0]
        row.pop("available_context_record_ids")
        row.pop("available_context_observation_refs")
        result["available_contexts"] = {
            "context-hash": {
                "contract_id": row["contract_id"],
                "decision_timestamp_utc": row["decision_timestamp_utc"],
                "replay_mode": row["replay_mode"],
                "variant": "BASE",
                "record_ids": ["older-record"],
                "observation_refs": ["e" * 64],
            }
        }
        project_b_paper._restore_available_contexts(result)
        self.assertEqual(row["available_context_record_ids"], ["older-record"])
        self.assertEqual(row["available_context_observation_refs"], ["e" * 64])

    def test_research_risk_endpoint_returns_unavailable_without_assumptions(self):
        response = self.client.post(
            "/api/project-b/research-risk", json={"capital_zar": "50000"},
        )
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertEqual(body["status"], "UNAVAILABLE")
        self.assertFalse(body["broker_terms_verified"])
        self.assertIn("tick_size_points", body["missing_inputs"])


if __name__ == '__main__':
    unittest.main()
