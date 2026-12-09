import json
import sqlite3
import tempfile
from contextlib import closing
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from flask import Flask

import project_b_paper
from application.portfolio_snapshot import PortfolioSnapshotStore, empty_snapshot, merge_observation
from project_b_manual_positions import compare_owner_positions_with_broker
from project_b_paper import paper_workspace
from project_b_store import ProjectBStore


def _stamp(minutes=0):
    return (datetime.now(timezone.utc) + timedelta(minutes=minutes)).isoformat().replace("+00:00", "Z")


def _entry(**changes):
    value = {
        "instrument_id": "ALSI-DEC26.EDM",
        "contract_id": "ALSI-DEC26.EDM",
        "account_ref": "account-stable-ref",
        "side": "LONG",
        "quantity": 2,
        "intended_entry_price": "100",
        "executed_entry_price": "101",
        "execution_timestamp": _stamp(-5),
        "broker_fill_reference": "fill-entry-1",
        "hypothesis_id": "impulse_long",
        "signal_reference": "test-signal-reference",
        "intended_stop_loss": "95",
        "target_price": "110",
        "actual_transaction_costs_zar": "5",
        "notes": "Test-only owner-entered fill",
    }
    value.update(changes)
    return value


def _risk_assumptions():
    return {
        "contract_id": "ALSI-DEC26.EDM",
        "expiry_date": "2026-12-17",
        "assumption_label": "unit-test only",
        "currency": "ZAR",
        "capital_zar": "10000",
        "risk_percent": "1",
        "point_value_zar_per_point": "10",
        "tick_size_points": "0.25",
        "margin_zar_per_contract": "1000",
        "round_trip_cost_zar_per_contract": "4",
        "slippage_ticks": "1",
        "daily_risk_limit_zar": "100",
        "daily_risk_used_zar": "0",
    }


class ProjectBManualPositionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.store_path = Path(self.temporary.name) / "project-b-test.sqlite3"
        self.app = Flask(__name__)
        self.snapshot_path = Path(self.temporary.name) / "portfolio-snapshot.json"
        self.app.config.update(
            TESTING=True,
            PROJECT_B_STORE_PATH=self.store_path,
            PROJECT_B_PORTFOLIO_SNAPSHOT_PATH=self.snapshot_path,
            PROJECT_B_PORTFOLIO_SNAPSHOT_READ_ONLY_ENABLED=True,
        )
        self.app.register_blueprint(paper_workspace)
        self.client = self.app.test_client()

    def tearDown(self):
        self.temporary.cleanup()

    def _create_position(self, **changes):
        response = self.client.post("/api/project-b/manual-positions", json=_entry(**changes))
        self.assertEqual(response.status_code, 201, response.get_json())
        return response.get_json()

    def test_external_portfolio_snapshot_path_requires_explicit_read_only_enablement(self):
        self.app.config["PROJECT_B_PORTFOLIO_SNAPSHOT_READ_ONLY_ENABLED"] = False
        response = self.client.get("/api/project-b/portfolio-reconciliation")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.get_json()["state"], "UNAVAILABLE")
        self.assertIn("read-only integration flag", response.get_json()["error"])

    def test_default_portfolio_snapshot_requires_explicit_read_only_enablement(self):
        self.app.config.pop("PROJECT_B_PORTFOLIO_SNAPSHOT_PATH")
        self.app.config.pop("PROJECT_B_PORTFOLIO_SNAPSHOT_READ_ONLY_ENABLED")

        response = self.client.get("/api/project-b/portfolio-reconciliation")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.get_json()["state"], "UNAVAILABLE")
        self.assertIn("read-only integration flag", response.get_json()["error"])

    def test_relative_portfolio_snapshot_path_is_rejected(self):
        self.app.config["PROJECT_B_PORTFOLIO_SNAPSHOT_PATH"] = Path("relative-snapshot.json")

        response = self.client.get("/api/project-b/portfolio-reconciliation")

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.get_json()["state"], "UNAVAILABLE")
        self.assertIn("absolute", response.get_json()["error"])

    def test_position_lookup_on_new_empty_store_is_an_empty_read(self):
        sqlite3.connect(self.store_path).close()

        response = self.client.get("/api/project-b/positions/" + "a" * 64)

        self.assertEqual(response.status_code, 404)
        with closing(sqlite3.connect(self.store_path)) as connection:
            tables = connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        self.assertEqual(tables, [])

    def test_contract_reference_exposes_partial_public_cost_without_account_sizing(self):
        response = self.client.get(
            "/api/project-b/contract-reference",
            query_string={
                "contract_id": "ALSIMN-DEC26.EDM",
                "contracts": "2",
                "reference_price": "25000",
            },
        )
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertEqual(body["execution_use"], "DISABLED")
        self.assertEqual(body["actual_account_sizing_use"], "DISABLED")
        self.assertEqual(body["terms"]["contract_multiplier_zar_per_index_point"]["value"], "1")
        self.assertAlmostEqual(
            body["cost_estimate"]["known_public_brokerage_vat_subtotal_zar"], 57.5,
        )
        self.assertIsNone(body["cost_estimate"]["all_in_round_trip_zar"])
        self.assertIn("clearing_fee_per_contract", body["cost_estimate"]["missing_components"])

    def test_unknown_contract_does_not_get_an_inferred_cost_schedule(self):
        response = self.client.get(
            "/api/project-b/contract-reference",
            query_string={"contract_id": "ALSI-MAR27.EDM"},
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["state"], "UNAVAILABLE")

    def _write_snapshot(self, *, position_state="AVAILABLE", positions=(),
                        order_state="AVAILABLE", orders=(), account_ids=(),
                        retrieved_at=None):
        now = datetime.now(timezone.utc)
        stamp = retrieved_at or now.isoformat().replace("+00:00", "Z")
        observed = {
            "retrieved_at": stamp,
            "connection_state": "AVAILABLE",
            "accounts": {
                "state": "AVAILABLE" if account_ids else "PARTIAL",
                "rows": [{"account_id": account_id} for account_id in account_ids],
            },
            "positions": {"state": position_state, "rows": list(positions)},
            "working_orders": {"state": order_state, "rows": list(orders)},
        }
        snapshot = merge_observation(
            empty_snapshot(now), observed, attempted_at=now,
        )
        return PortfolioSnapshotStore(self.snapshot_path).write(snapshot)

    def test_owner_entry_is_idempotent_persistent_and_never_broker_verified(self):
        payload = _entry()
        first = self.client.post("/api/project-b/manual-positions", json=payload)
        duplicate = self.client.post("/api/project-b/manual-positions", json=payload)
        self.assertEqual(first.status_code, 201)
        self.assertEqual(duplicate.status_code, 200)
        self.assertEqual(first.get_json()["position_id"], duplicate.get_json()["position_id"])
        self.assertTrue(duplicate.get_json()["duplicate"])
        self.assertEqual(first.get_json()["position"]["source_class"], "OWNER_ENTERED")
        self.assertEqual(
            first.get_json()["position"]["broker_confirmation"],
            "NOT_INDEPENDENTLY_VERIFIED",
        )

        reopened = ProjectBStore(self.store_path).manual_positions()
        self.assertEqual(len(reopened), 1)
        self.assertEqual(reopened[0]["remaining_quantity"], 2)
        self.assertEqual(reopened[0]["entry_fill"]["price"], "101")

    def test_short_entry_and_whole_contract_validation(self):
        short = self._create_position(
            instrument_id="ALSIMN-DEC26.EDM",
            contract_id="ALSIMN-DEC26.EDM",
            side="SHORT",
            intended_entry_price="100",
            executed_entry_price="99",
            intended_stop_loss="105",
            target_price="90",
        )
        self.assertEqual(short["position"]["side"], "SHORT")
        for quantity in ("1.5", "-1", "100001"):
            response = self.client.post(
                "/api/project-b/manual-positions", json=_entry(quantity=quantity),
            )
            self.assertEqual(response.status_code, 400)
        future = self.client.post(
            "/api/project-b/manual-positions", json=_entry(execution_timestamp=_stamp(1)),
        )
        self.assertEqual(future.status_code, 400)
        unsupported = self.client.post(
            "/api/project-b/manual-positions", json=_entry(contract_id="ALSI-UNKNOWN"),
        )
        self.assertEqual(unsupported.status_code, 400)

    def test_risk_estimates_and_partial_then_full_manual_exit(self):
        created = self._create_position()
        position_id = created["position_id"]
        risk = self.client.post(
            f"/api/project-b/manual-positions/{position_id}/risk",
            json=_risk_assumptions(),
        )
        self.assertEqual(risk.status_code, 200)
        result = risk.get_json()["result"]
        self.assertEqual(result["status"], "CALCULATED_RESEARCH_ESTIMATE")
        self.assertEqual(result["entry_slippage_points"], "1")
        self.assertEqual(result["intended_initial_risk_estimate_zar"], "113.00")
        self.assertEqual(result["actual_initial_risk_estimate_zar"], "133.00")
        self.assertEqual(result["estimated_margin_usage_zar"], "2000")
        self.assertFalse(result["broker_terms_verified"])

        first_close = {
            "quantity": 1,
            "executed_exit_price": "110",
            "execution_timestamp": _stamp(-3),
            "broker_fill_reference": "fill-exit-1",
            "actual_transaction_costs_zar": "2",
            "exit_reason": "TARGET_EXECUTED_MANUALLY",
            "notes": "One contract closed manually",
        }
        partial = self.client.post(
            f"/api/project-b/manual-positions/{position_id}/closing-fills",
            json=first_close,
        )
        self.assertEqual(partial.status_code, 201)
        self.assertEqual(partial.get_json()["position"]["remaining_quantity"], 1)
        duplicate = self.client.post(
            f"/api/project-b/manual-positions/{position_id}/closing-fills",
            json=first_close,
        )
        self.assertEqual(duplicate.status_code, 200)
        self.assertEqual(duplicate.get_json()["position"]["remaining_quantity"], 1)

        final_close = {
            **first_close,
            "executed_exit_price": "98",
            "execution_timestamp": _stamp(-2),
            "broker_fill_reference": "fill-exit-2",
            "actual_transaction_costs_zar": "2",
            "exit_reason": "MANUAL",
            "notes": "Remaining contract closed manually",
        }
        final = self.client.post(
            f"/api/project-b/manual-positions/{position_id}/closing-fills",
            json=final_close,
        )
        self.assertEqual(final.status_code, 201)
        position = final.get_json()["position"]
        self.assertEqual(position["status"], "CLOSED")
        self.assertEqual(position["remaining_quantity"], 0)
        self.assertEqual(position["realised_gross_pnl_zar"], "60")
        self.assertEqual(position["realised_net_pnl_zar"], "51")
        self.assertEqual(position["final_journal_entry"]["exit_reason"], "MANUAL")
        self.assertEqual(position["final_journal_entry"]["broker_confirmation"], "NOT_INDEPENDENTLY_VERIFIED")

    def test_overclose_and_reused_broker_reference_are_rejected_without_overwrite(self):
        created = self._create_position()
        position_id = created["position_id"]
        closing = {
            "quantity": 1,
            "executed_exit_price": "102",
            "execution_timestamp": _stamp(-3),
            "broker_fill_reference": "shared-ref",
        }
        first = self.client.post(
            f"/api/project-b/manual-positions/{position_id}/closing-fills", json=closing,
        )
        self.assertEqual(first.status_code, 201)
        conflicting_ref = self.client.post(
            "/api/project-b/manual-positions",
            json=_entry(
                side="SHORT", intended_entry_price="100", executed_entry_price="99",
                intended_stop_loss="105", target_price="90", broker_fill_reference="shared-ref",
            ),
        )
        self.assertEqual(conflicting_ref.status_code, 409)
        overclose = self.client.post(
            f"/api/project-b/manual-positions/{position_id}/closing-fills",
            json={**closing, "quantity": 2, "broker_fill_reference": "overclose-ref"},
        )
        self.assertEqual(overclose.status_code, 400)
        state = ProjectBStore(self.store_path).manual_position(position_id)
        self.assertEqual(state["remaining_quantity"], 1)

    def test_advisory_stop_is_monotonic_and_never_changes_broker_order(self):
        created = self._create_position()
        position_id = created["position_id"]
        advisory = self.client.post(
            f"/api/project-b/manual-positions/{position_id}/advisory-stops",
            json={"stop_price": "97", "notes": "Test-only advisory"},
        )
        self.assertEqual(advisory.status_code, 201)
        self.assertFalse(advisory.get_json()["broker_order_changed"])
        self.assertEqual(advisory.get_json()["position"]["latest_advisory_stop"], "97")
        rejected = self.client.post(
            f"/api/project-b/manual-positions/{position_id}/advisory-stops",
            json={"stop_price": "96"},
        )
        self.assertEqual(rejected.status_code, 400)
        self.assertEqual(
            ProjectBStore(self.store_path).manual_position(position_id)["latest_advisory_stop"],
            "97",
        )

    def test_missing_terms_and_retained_price_never_produce_current_unrealised_pnl(self):
        created = self._create_position()
        position_id = created["position_id"]
        missing = self.client.post(
            f"/api/project-b/manual-positions/{position_id}/risk", json={},
        ).get_json()
        self.assertFalse(missing["saved"])
        self.assertIn("point_value_zar_per_point", missing["result"]["missing_inputs"])

        capture = {
            "normalized_rows": [{
                "eligible_for_replay": 1,
                "interval_end_utc": "2026-12-08T12:15:00Z",
                "close_source_units": "12345.5",
            }],
            "ingested_at_utc": "2026-12-08T12:16:00Z",
            "metadata": {"source_id": "TEST_RETAINED_CAPTURE"},
            "source_sha256": "a" * 64,
        }
        with patch.object(
            project_b_paper, "ProjectBFuturesStore",
            return_value=SimpleNamespace(latest_capture=lambda instrument, contract: capture),
        ):
            response = self.client.get("/api/project-b/manual-positions")
        position = response.get_json()["positions"][0]
        self.assertEqual(position["latest_retained_price"]["status"], "STALE_HISTORICAL_NOT_LIVE")
        self.assertFalse(position["latest_retained_price"]["is_current"])
        self.assertFalse(position["latest_retained_price"]["unrealised_pnl_available"])
        self.assertIsNone(position["unrealised_pnl_zar"])

    def test_pb01_snapshot_matching_is_read_only_and_conflicts_do_not_overwrite(self):
        owner = {
            "position_id": "owner-position-id",
            "account_ref": "account-stable-ref",
            "contract_id": "ALSI-DEC26.EDM",
            "side": "LONG",
            "execution_timestamp": _stamp(-5),
            "quantity": 2,
            "remaining_quantity": 1,
            "executed_entry_price": "101",
        }
        exact = {
            "position_id": owner["position_id"],
            "account_id": owner["account_ref"],
            "contract_id": owner["contract_id"],
            "direction": "LONG",
            "quantity": 1,
            "entry_price": "101",
        }
        before = json.dumps(owner, sort_keys=True)
        matched = compare_owner_positions_with_broker([owner], [exact])[0]
        self.assertEqual(matched["status"], "MATCHED")
        self.assertTrue(matched["duplicate_prevented"])
        self.assertFalse(matched["automatic_import"])
        conflict = compare_owner_positions_with_broker(
            [owner], [{**exact, "quantity": 2}],
        )[0]
        self.assertEqual(conflict["status"], "CONFLICT")
        self.assertIn("quantity", conflict["conflicting_fields"])
        self.assertFalse(conflict["automatic_overwrite"])
        self.assertEqual(json.dumps(owner, sort_keys=True), before)
        snapshot_match = compare_owner_positions_with_broker(
            [owner],
            [{
                "position_id": "broker-position-id",
                "account_id": owner["account_ref"],
                "contract_id": owner["contract_id"],
                "instrument_id": owner["contract_id"],
                "direction": owner["side"],
                "opened_at": owner["execution_timestamp"],
                "quantity": 1,
                "entry_price": "101",
                "current_price": "102",
                "unrealised_pnl": "10",
                "realised_pnl": "0",
            }],
            [{
                "order_id": "broker-order-id",
                "position_id": "broker-position-id",
                "account_id": owner["account_ref"],
                "instrument_id": owner["contract_id"],
                "order_type": "STOP",
                "quantity": 1,
                "trigger_price": "97",
                "status": "WORKING",
            }],
        )[0]
        self.assertEqual(snapshot_match["status"], "MATCHED")
        self.assertEqual(snapshot_match["match_basis"], "ACCOUNT_CONTRACT_SIDE_AND_OPEN_TIME")
        self.assertEqual(snapshot_match["broker_reported"]["unrealised_pnl"], "10")
        self.assertEqual(len(snapshot_match["broker_working_orders"]), 1)

    def test_snapshot_matches_exact_identity_and_protective_orders_read_only(self):
        opened_at = _stamp(-5)
        created = self._create_position(execution_timestamp=opened_at)
        broker_position = {
            "position_id": "broker-position-1",
            "account_id": "account-stable-ref",
            "instrument_id": "ALSI-DEC26.EDM",
            "contract_id": "ALSI-DEC26.EDM",
            "direction": "BUY",
            "quantity": 2.0,
            "entry_price": 101.0,
            "current_price": 102.0,
            "unrealised_pnl": 20.0,
            "notional_exposure": 2040.0,
            "margin_allocated": 500.0,
            "opened_at": opened_at,
            "valuation_at": _stamp(0),
        }
        orders = [
            {
                "order_id": "broker-stop-1",
                "account_id": "account-stable-ref",
                "instrument_id": "ALSI-DEC26.EDM",
                "position_id": "broker-position-1",
                "order_type": "STOP LOSS",
                "direction": "SELL",
                "quantity": 2,
                "trigger_price": 95.0,
                "status": "WORKING",
            },
            {
                "order_id": "broker-target-1",
                "account_id": "account-stable-ref",
                "instrument_id": "ALSI-DEC26.EDM",
                "position_id": "broker-position-1",
                "order_type": "LIMIT",
                "direction": "SELL",
                "quantity": 2,
                "limit_price": 110.0,
                "status": "WORKING",
            },
        ]
        self._write_snapshot(
            positions=[broker_position], orders=orders,
            account_ids=["account-stable-ref"],
        )
        before = self.snapshot_path.read_bytes()
        response = self.client.get("/api/project-b/portfolio-reconciliation")
        self.assertEqual(response.status_code, 200, response.get_json())
        payload = response.get_json()
        row = payload["owner_positions"][0]
        self.assertEqual(row["owner_position_id"], created["position_id"])
        self.assertEqual(row["status"], "MATCHED")
        self.assertTrue(row["account_scope_verified"])
        self.assertEqual(row["match_basis"], "ACCOUNT_CONTRACT_SIDE_AND_OPEN_TIME")
        self.assertEqual(row["broker_reported"]["current_price"], 102.0)
        self.assertEqual(row["broker_reported"]["unrealised_pnl"], 20.0)
        self.assertEqual(row["broker_reported"]["price_and_pnl_freshness"], "FRESH")
        self.assertEqual(row["protective_levels"]["stop"]["status"], "MATCHED")
        self.assertEqual(row["protective_levels"]["target"]["status"], "MATCHED")
        self.assertFalse(payload["broker_action_available"])
        self.assertEqual(self.snapshot_path.read_bytes(), before)

    def test_partial_closure_compares_remaining_quantity_without_overwrite(self):
        opened_at = _stamp(-5)
        created = self._create_position(execution_timestamp=opened_at)
        position_id = created["position_id"]
        close = self.client.post(
            f"/api/project-b/manual-positions/{position_id}/closing-fills",
            json={
                "quantity": 1,
                "executed_exit_price": "102",
                "execution_timestamp": _stamp(-3),
                "broker_fill_reference": "partial-recon-close",
            },
        )
        self.assertEqual(close.status_code, 201)
        broker = {
            "position_id": "broker-position-2",
            "account_id": "account-stable-ref",
            "instrument_id": "ALSI-DEC26.EDM",
            "contract_id": "ALSI-DEC26.EDM",
            "direction": "LONG",
            "quantity": 1,
            "entry_price": 101,
            "opened_at": opened_at,
        }
        self._write_snapshot(positions=[broker], account_ids=["account-stable-ref"])
        matched = self.client.get("/api/project-b/portfolio-reconciliation").get_json()
        self.assertEqual(matched["owner_positions"][0]["status"], "MATCHED")
        self.assertEqual(matched["owner_positions"][0]["owner_position"]["remaining_quantity"], 1)

        self._write_snapshot(positions=[{**broker, "quantity": 2}], account_ids=["account-stable-ref"])
        conflict = self.client.get("/api/project-b/portfolio-reconciliation").get_json()
        row = conflict["owner_positions"][0]
        self.assertEqual(row["status"], "CONFLICT")
        self.assertEqual(row["conflicting_fields"]["quantity"], "CONFLICT")
        persisted = ProjectBStore(self.store_path).manual_position(position_id)
        self.assertEqual(persisted["remaining_quantity"], 1)
        self.assertFalse(row["automatic_overwrite"])

    def test_exact_position_id_exposes_account_contract_direction_and_entry_conflicts(self):
        created = self._create_position()
        owner_id = created["position_id"]
        broker = {
            "position_id": owner_id,
            "account_id": "wrong-account",
            "instrument_id": "ALSIMN-DEC26.EDM",
            "contract_id": "ALSIMN-DEC26.EDM",
            "direction": "SHORT",
            "quantity": 9,
            "entry_price": 99,
        }
        result = compare_owner_positions_with_broker([created["position"]], [broker])[0]
        self.assertEqual(result["status"], "CONFLICT")
        self.assertEqual(set(result["conflicting_fields"]), {
            "account_id", "contract_id", "direction", "quantity", "entry_price",
        })

    def test_ambiguous_fallback_match_is_not_imported(self):
        opened_at = _stamp(-5)
        first = self._create_position(execution_timestamp=opened_at)["position"]
        second = self._create_position(
            execution_timestamp=_stamp(-4), broker_fill_reference="second-entry-fill",
        )["position"]
        broker = {
            "position_id": "ambiguous-broker-position",
            "account_id": "account-stable-ref",
            "contract_id": "ALSI-DEC26.EDM",
            "direction": "LONG",
            "quantity": 2,
            "entry_price": 101,
        }
        self._write_snapshot(positions=[broker], account_ids=["account-stable-ref"])
        payload = self.client.get("/api/project-b/portfolio-reconciliation").get_json()
        self.assertEqual(
            {row["status"] for row in payload["owner_positions"]},
            {"AMBIGUOUS"},
        )
        self.assertEqual(
            set(payload["broker_positions"][0]["candidate_owner_position_ids"]),
            {first["position_id"], second["position_id"]},
        )
        self.assertFalse(payload["broker_positions"][0]["automatic_import"])

    def test_confirmed_empty_positions_differ_from_stale_or_unavailable_snapshot(self):
        created = self._create_position()
        self._write_snapshot(
            positions=[], orders=[], account_ids=["account-stable-ref"],
        )
        payload = self.client.get("/api/project-b/portfolio-reconciliation").get_json()
        self.assertEqual(payload["positions_collection"]["freshness"], "FRESH")
        self.assertTrue(payload["positions_collection"]["complete"])
        self.assertEqual(payload["owner_positions"][0]["status"], "OWNER_NOT_IN_COMPLETE_SNAPSHOT")
        self.assertEqual(
            ProjectBStore(self.store_path).manual_position(created["position_id"])["status"],
            "OPEN",
        )
        self.assertTrue(any(
            alert["payload"]["category"] == "OWNER_POSITION_NOT_IN_COMPLETE_SNAPSHOT"
            for alert in payload["alerts"]
        ))

        stale_at = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat().replace("+00:00", "Z")
        self._write_snapshot(positions=[], retrieved_at=stale_at, account_ids=["account-stable-ref"])
        stale = self.client.get("/api/project-b/portfolio-reconciliation").get_json()
        self.assertEqual(stale["positions_collection"]["freshness"], "STALE")
        self.assertEqual(stale["owner_positions"][0]["status"], "NOT_VERIFIED_STALE")
        self.assertFalse(any(
            alert["payload"]["category"] == "OWNER_POSITION_NOT_IN_COMPLETE_SNAPSHOT"
            for alert in stale["alerts"]
        ))

        self._write_snapshot(position_state="UNAVAILABLE", positions=[], account_ids=[])
        unavailable = self.client.get("/api/project-b/portfolio-reconciliation").get_json()
        self.assertEqual(unavailable["positions_collection"]["freshness"], "UNAVAILABLE")
        self.assertEqual(
            unavailable["owner_positions"][0]["status"],
            "NOT_VERIFIED_UNAVAILABLE",
        )
        self.assertEqual(ProjectBStore(self.store_path).manual_position(created["position_id"])["status"], "OPEN")
        self.assertNotEqual(self.snapshot_path.read_bytes(), b"")

    def test_partial_snapshot_does_not_assert_missing_position_or_protection(self):
        self._create_position()
        self._write_snapshot(
            position_state="PARTIAL", positions=[],
            order_state="PARTIAL", orders=[], account_ids=["account-stable-ref"],
        )
        payload = self.client.get("/api/project-b/portfolio-reconciliation").get_json()
        row = payload["owner_positions"][0]
        self.assertEqual(row["status"], "NOT_VERIFIED_INCOMPLETE_COLLECTION")
        self.assertEqual(row["protective_levels"]["stop"]["status"], "UNCOLLECTED_OR_PARTIAL")
        self.assertFalse(any(
            alert["payload"]["category"] in {
                "OWNER_POSITION_NOT_IN_COMPLETE_SNAPSHOT",
                "CONFIRMED_MISSING_PROTECTIVE_ORDER",
            }
            for alert in payload["alerts"]
        ))

    def test_confirmed_empty_orders_and_uncollected_orders_are_distinct(self):
        opened_at = _stamp(-5)
        self._create_position(execution_timestamp=opened_at)
        broker = {
            "position_id": "broker-position-stop",
            "account_id": "account-stable-ref",
            "instrument_id": "ALSI-DEC26.EDM",
            "contract_id": "ALSI-DEC26.EDM",
            "direction": "LONG",
            "quantity": 2,
            "entry_price": 101,
            "opened_at": opened_at,
        }
        self._write_snapshot(
            positions=[broker], orders=[], account_ids=["account-stable-ref"],
        )
        confirmed_empty = self.client.get("/api/project-b/portfolio-reconciliation").get_json()
        row = confirmed_empty["owner_positions"][0]
        self.assertTrue(confirmed_empty["working_orders_collection"]["complete"])
        self.assertEqual(row["protective_levels"]["stop"]["status"], "MISSING_CONFIRMED")
        self.assertTrue(any(
            alert["payload"]["category"] == "CONFIRMED_MISSING_PROTECTIVE_ORDER"
            for alert in confirmed_empty["alerts"]
        ))

        self._write_snapshot(
            positions=[broker], order_state="UNAVAILABLE", orders=[],
            account_ids=["account-stable-ref"],
        )
        unavailable = self.client.get("/api/project-b/portfolio-reconciliation").get_json()
        self.assertEqual(
            unavailable["owner_positions"][0]["protective_levels"]["stop"]["status"],
            "UNAVAILABLE",
        )
        self.assertFalse(any(
            alert["payload"]["category"] == "CONFIRMED_MISSING_PROTECTIVE_ORDER"
            for alert in unavailable["alerts"]
        ))

    def test_conflicting_order_price_and_quantity_are_advisory_discrepancies(self):
        opened_at = _stamp(-5)
        self._create_position(execution_timestamp=opened_at)
        broker_position = {
            "position_id": "broker-position-order-conflict",
            "account_id": "account-stable-ref",
            "instrument_id": "ALSI-DEC26.EDM",
            "contract_id": "ALSI-DEC26.EDM",
            "direction": "LONG",
            "quantity": 2,
            "entry_price": 101,
            "opened_at": opened_at,
        }
        orders = [{
            "order_id": "broker-stop-conflict",
            "position_id": "broker-position-order-conflict",
            "account_id": "account-stable-ref",
            "instrument_id": "ALSI-DEC26.EDM",
            "order_type": "STOP LOSS",
            "direction": "SELL",
            "quantity": 1,
            "trigger_price": 94,
            "status": "WORKING",
        }]
        self._write_snapshot(
            positions=[broker_position], orders=orders,
            account_ids=["account-stable-ref"],
        )
        payload = self.client.get("/api/project-b/portfolio-reconciliation").get_json()
        stop = payload["owner_positions"][0]["protective_levels"]["stop"]
        self.assertEqual(stop["status"], "CONFLICT")
        self.assertFalse(stop["matches_intended"])
        self.assertFalse(stop["quantity_matches_remaining"])
        self.assertTrue(any(
            alert["payload"]["category"] == "PROTECTIVE_ORDER_CONFLICT"
            for alert in payload["alerts"]
        ))

    def test_stale_snapshot_orders_are_not_confirmed_missing(self):
        opened_at = _stamp(-15)
        self._create_position(execution_timestamp=opened_at)
        broker_position = {
            "position_id": "stale-broker-position",
            "account_id": "account-stable-ref",
            "instrument_id": "ALSI-DEC26.EDM",
            "contract_id": "ALSI-DEC26.EDM",
            "direction": "LONG",
            "quantity": 2,
            "entry_price": 101,
            "opened_at": opened_at,
        }
        stale_at = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat().replace("+00:00", "Z")
        self._write_snapshot(
            positions=[broker_position], orders=[], account_ids=["account-stable-ref"],
            retrieved_at=stale_at,
        )
        payload = self.client.get("/api/project-b/portfolio-reconciliation").get_json()
        self.assertEqual(payload["positions_collection"]["freshness"], "STALE")
        self.assertEqual(payload["working_orders_collection"]["freshness"], "STALE")
        self.assertEqual(payload["owner_positions"][0]["status"], "STALE_MATCHED")
        self.assertEqual(payload["owner_positions"][0]["protective_levels"]["stop"]["status"], "STALE")
        self.assertFalse(any(
            alert["payload"]["category"] == "CONFIRMED_MISSING_PROTECTIVE_ORDER"
            for alert in payload["alerts"]
        ))

    def test_broker_only_position_is_visible_without_import(self):
        broker = {
            "position_id": "broker-only-position",
            "account_id": "account-stable-ref",
            "instrument_id": "ALSIMN-DEC26.EDM",
            "contract_id": "ALSIMN-DEC26.EDM",
            "direction": "SHORT",
            "quantity": 1,
            "entry_price": 101,
        }
        self._write_snapshot(positions=[broker], account_ids=["account-stable-ref"])
        payload = self.client.get("/api/project-b/portfolio-reconciliation").get_json()
        self.assertEqual(payload["owner_positions"], [])
        self.assertEqual(payload["broker_positions"][0]["status"], "BROKER_ONLY")
        self.assertFalse(payload["broker_positions"][0]["automatic_import"])
        broker_only_alerts = [
            alert["payload"] for alert in payload["alerts"]
            if alert["payload"]["category"] == "BROKER_POSITION_WITHOUT_OWNER_RECORD"
        ]
        self.assertEqual(len(broker_only_alerts), 1)
        self.assertEqual(broker_only_alerts[0]["subject_id"], "broker-only-position")
        self.assertEqual(ProjectBStore(self.store_path).manual_positions(), [])

    def test_local_reconciliation_alerts_are_deduplicated_and_never_external(self):
        created = self._create_position()
        self._write_snapshot(positions=[], account_ids=["account-stable-ref"])
        first = self.client.get("/api/project-b/portfolio-reconciliation").get_json()
        second = self.client.get("/api/project-b/portfolio-reconciliation").get_json()
        first_notice = next(
            alert for alert in first["alerts"]
            if alert["payload"]["category"] == "OWNER_POSITION_NOT_IN_COMPLETE_SNAPSHOT"
        )
        second_notice = next(
            alert for alert in second["alerts"]
            if alert["payload"]["category"] == "OWNER_POSITION_NOT_IN_COMPLETE_SNAPSHOT"
        )
        self.assertFalse(first_notice["duplicate"])
        self.assertTrue(second_notice["duplicate"])
        self.assertEqual(first_notice["alert_id"], second_notice["alert_id"])
        self.assertFalse(first_notice["payload"]["external_delivery"])
        self.assertFalse(first_notice["payload"]["broker_action"])
        self.assertEqual(
            {alert["alert_id"] for alert in first["alerts"]},
            {alert["alert_id"] for alert in second["alerts"]},
        )
        self.assertTrue(all(not alert["duplicate"] for alert in first["alerts"]))
        self.assertTrue(all(alert["duplicate"] for alert in second["alerts"]))
        self.assertEqual(
            len(ProjectBStore(self.store_path).portfolio_alerts()),
            len(first["alerts"]),
        )
        self.assertEqual(ProjectBStore(self.store_path).manual_position(created["position_id"])["status"], "OPEN")

    def test_manual_reconciliation_review_is_append_only_idempotent_and_non_mutating(self):
        created = self._create_position()
        self._write_snapshot(positions=[], account_ids=["account-stable-ref"])
        reconciliation = self.client.get("/api/project-b/portfolio-reconciliation").get_json()
        alert = next(
            item for item in reconciliation["alerts"]
            if item["payload"]["category"] == "OWNER_POSITION_NOT_IN_COMPLETE_SNAPSHOT"
        )
        snapshot_before = self.snapshot_path.read_bytes()
        review = {
            "subject_type": "OWNER_POSITION",
            "subject_id": created["position_id"],
            "alert_ids": [alert["alert_id"]],
            "notes": "Reviewed against the manual execution record; no broker change made.",
        }
        first = self.client.post("/api/project-b/reconciliation-reviews", json=review)
        duplicate = self.client.post("/api/project-b/reconciliation-reviews", json=review)
        self.assertEqual(first.status_code, 201, first.get_json())
        self.assertEqual(duplicate.status_code, 200, duplicate.get_json())
        self.assertTrue(duplicate.get_json()["acknowledgement_only"])
        self.assertFalse(duplicate.get_json()["broker_action"])
        self.assertEqual(first.get_json()["review_id"], duplicate.get_json()["review_id"])
        refreshed = self.client.get("/api/project-b/portfolio-reconciliation").get_json()
        owner_row = refreshed["owner_positions"][0]
        self.assertEqual(len(owner_row["review_receipts"]), 1)
        self.assertEqual(
            owner_row["review_receipts"][0]["payload"]["source_class"],
            "OWNER_ENTERED_LOCAL_REVIEW",
        )
        self.assertEqual(owner_row["status"], "OWNER_NOT_IN_COMPLETE_SNAPSHOT")
        self.assertEqual(ProjectBStore(self.store_path).manual_position(created["position_id"])["status"], "OPEN")
        self.assertEqual(self.snapshot_path.read_bytes(), snapshot_before)

        invalid = self.client.post(
            "/api/project-b/reconciliation-reviews",
            json={**review, "subject_id": "different-owner-position"},
        )
        self.assertEqual(invalid.status_code, 409)

    def test_broker_position_review_receipt_follows_later_owner_match(self):
        entry = _entry()
        broker = {
            "position_id": "broker-position-review-transfer",
            "account_id": entry["account_ref"],
            "instrument_id": entry["contract_id"],
            "contract_id": entry["contract_id"],
            "direction": entry["side"],
            "quantity": entry["quantity"],
            "entry_price": entry["executed_entry_price"],
            "opened_at": entry["execution_timestamp"],
        }
        self._write_snapshot(
            positions=[broker], account_ids=[entry["account_ref"]],
        )
        before = self.client.get("/api/project-b/portfolio-reconciliation").get_json()
        alert = next(
            item for item in before["alerts"]
            if item["payload"]["category"] == "BROKER_POSITION_WITHOUT_OWNER_RECORD"
        )
        self.assertEqual(alert["payload"]["subject_id"], broker["position_id"])
        review = self.client.post(
            "/api/project-b/reconciliation-reviews",
            json={
                "subject_type": "BROKER_POSITION",
                "subject_id": broker["position_id"],
                "alert_ids": [alert["alert_id"]],
                "notes": "Reviewed broker-only record before later owner association.",
            },
        )
        self.assertEqual(review.status_code, 201, review.get_json())

        self._create_position(**entry)
        after = self.client.get("/api/project-b/portfolio-reconciliation").get_json()
        owner_row = after["owner_positions"][0]
        self.assertEqual(owner_row["status"], "MATCHED")
        self.assertEqual(len(owner_row["review_receipts"]), 1)
        self.assertEqual(
            owner_row["review_receipts"][0]["payload"]["notes"],
            "Reviewed broker-only record before later owner association.",
        )

    def test_manual_endpoints_do_not_expose_broker_order_actions(self):
        paths = {rule.rule for rule in self.app.url_map.iter_rules()}
        self.assertIn("/api/project-b/manual-positions", paths)
        self.assertIn("/api/project-b/portfolio-reconciliation", paths)
        self.assertIn("/api/project-b/reconciliation-reviews", paths)
        self.assertFalse(any(
            "orders" in path or "submit" in path or "cancel" in path or "amend" in path
            for path in paths if path.startswith("/api/project-b/")
        ))


if __name__ == "__main__":
    unittest.main()
