"""Offline paper workspace and synthetic replay API for Project B."""
import hashlib
import gzip
import json
import re
from threading import Lock
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from flask import Blueprint, current_app, jsonify, render_template, request
import sqlite3
from project_b_costs import (
    provisional_ost_schedule, public_ost_reference_schedule, transition_cost,
)
from project_b_replay import build_replay_packet
from project_b_viewpoint_replay import (
    ALSI_CAPTURE_CONTRACT, VERIFIED_CAPTURE_CONTRACTS, build_viewpoint_contract_packet,
)
from project_b_futures_store import ProjectBFuturesStore, ProjectBFuturesStoreError
from project_b_revision_timeline import (
    NoEligibleTimelineObservations,
    build_revision_aware_packet,
)
from project_b_revision_timeline import (
    ACQUISITION_AS_OF,
    LEGACY_RECOVERY_AS_OF,
    LATEST_RETAINED,
)
from project_b_store import ProjectBStore, ProjectBStoreConflict, ProjectBWorkflowConflict
from project_b_manual_positions import reconcile_portfolio_snapshot
from project_b_specs import contract_reference

paper_workspace = Blueprint("project_b_paper", __name__)
_HYPOTHESIS_MATRIX_LOCK = Lock()
_HYPOTHESIS_MATRIX_CACHE_KEY = None
_HYPOTHESIS_MATRIX_CACHE = None
_HYPOTHESIS_EVIDENCE_PATH = (
    Path(__file__).resolve().parent
    / "docs" / "project_b" / "recovery"
    / "PROJECT_B_M4_FROZEN_HYPOTHESIS_EVALUATION_2026-12-08.json.gz"
)


def _restore_available_contexts(result):
    contexts = result.get("available_contexts", {})
    context_index = {
        (
            value["contract_id"], value["replay_mode"],
            value["decision_timestamp_utc"], value.get("variant", "BASE"),
        ): value
        for value in contexts.values()
    }
    for row in result["evaluations"]:
        context = context_index.get((
            row["contract_id"], row["replay_mode"], row["decision_timestamp_utc"],
            row.get("variant", "BASE"),
        ), {})
        row.setdefault(
            "available_context_record_ids", context.get("record_ids", []),
        )
        row.setdefault(
            "available_context_observation_refs", context.get("observation_refs", []),
        )


def _frozen_hypothesis_matrix():
    global _HYPOTHESIS_MATRIX_CACHE_KEY, _HYPOTHESIS_MATRIX_CACHE
    store = ProjectBFuturesStore()
    fingerprint = hashlib.sha256(store.path.read_bytes()).hexdigest()
    cache_key = (str(store.path.resolve()), fingerprint)
    with _HYPOTHESIS_MATRIX_LOCK:
        if cache_key == _HYPOTHESIS_MATRIX_CACHE_KEY:
            return _HYPOTHESIS_MATRIX_CACHE, fingerprint
        result = None
        if _HYPOTHESIS_EVIDENCE_PATH.is_file():
            with gzip.open(_HYPOTHESIS_EVIDENCE_PATH, "rt", encoding="utf-8") as evidence_file:
                evidence = json.load(evidence_file)
            integrity = evidence.get("source_store_integrity", {})
            expected_store_path = (
                Path(__file__).resolve().parent / integrity.get("path", "")
            ).resolve()
            if (
                integrity.get("unchanged") is True
                and integrity.get("sha256_after") == fingerprint
                and expected_store_path == store.path.resolve()
            ):
                result = evidence
        if result is None:
            from project_b_historical_evaluation import run_frozen_hypothesis_evaluation

            result = run_frozen_hypothesis_evaluation(store=store)
        _restore_available_contexts(result)
        if hashlib.sha256(store.path.read_bytes()).hexdigest() != fingerprint:
            raise ProjectBFuturesStoreError(
                "The retained futures store changed during read-only evaluation.")
        _HYPOTHESIS_MATRIX_CACHE_KEY = cache_key
        _HYPOTHESIS_MATRIX_CACHE = result
        return result, fingerprint


def _matrix_summary_rows(result):
    latest_rows = {}
    for row in result["evaluations"]:
        key = (
            row["contract_id"], row["replay_mode"], row["hypothesis_id"],
            row.get("variant", "BASE"),
        )
        current = latest_rows.get(key)
        if current is None or row["decision_timestamp_utc"] > current["decision_timestamp_utc"]:
            latest_rows[key] = row
    summaries = []
    for summary in result["summaries"]:
        key = (
            summary["contract_id"], summary["replay_mode"], summary["hypothesis_id"],
            summary.get("variant", "BASE"),
        )
        latest = latest_rows.get(key)
        summaries.append({
            **summary,
            "latest_evaluation_id": latest["evaluation_id"] if latest else None,
            "latest_decision_timestamp_utc": (
                latest["decision_timestamp_utc"] if latest else None
            ),
        })
    return summaries


def _bounded_provenance(result, references, limit=20):
    catalog = result["observation_provenance"]
    output = []
    truncated = False
    for role, reference in references[:limit]:
        entry = catalog.get(reference)
        if entry is None:
            continue
        receipts = entry.get("source_provenance", [])
        truncated = truncated or len(receipts) > 5
        output.append({
            "role": role,
            "observation_ref": reference,
            "source_id": entry["source_id"],
            "instrument_id": entry["instrument_id"],
            "contract_id": entry["contract_id"],
            "expiry_date": entry["expiry_date"],
            "interval_start_utc": entry["interval_start_utc"],
            "interval_end_utc": entry["interval_end_utc"],
            "source_version": entry["source_version"],
            "selected_revision": entry["selected_revision"],
            "revision_status": entry["revision_status"],
            "retained_revision_count": entry["retained_revision_count"],
            "selection_mode": entry["selection_mode"],
            "source_provenance": receipts[:5],
            "receipt_count": len(receipts),
            "receipts_truncated": len(receipts) > 5,
        })
    return output, truncated or len(references) > limit


def _replay_packet_from_json(data):
    if not isinstance(data, dict):
        raise ValueError("A replay selection is required.")
    confirm = data.get("confirm_alsi", False)
    if not isinstance(confirm, bool):
        raise ValueError("ALSI confirmation must be true or false.")
    packet = build_replay_packet(
        instrument_id=data.get("instrument", "ALMI_FIXTURE"),
        timeframe=data.get("timeframe", "5m"),
        hypothesis_id=data.get("hypothesis", "opening_range_breakout"),
        confirm_alsi=confirm,
        opening_range_bars=data.get("opening_range_bars", 3),
    )
    if data.get("replay_id") != packet["replay_id"]:
        raise ProjectBStoreConflict("The replay selection changed; reload it before continuing.")
    if packet["fixture"].get("data_state") != "SYNTHETIC_REPLAY_ONLY":
        raise ProjectBStoreConflict("Historical research samples cannot enter the synthetic position/report workflow.")
    return packet


def _store_error(exc):
    if isinstance(exc, ProjectBStoreConflict):
        return jsonify(error=str(exc)), 409
    if isinstance(exc, ProjectBWorkflowConflict):
        return jsonify(error=str(exc)), 409
    if isinstance(exc, ValueError):
        return jsonify(error=str(exc)), 400
    if isinstance(exc, (OSError, sqlite3.Error)):
        current_app.logger.error("Project B isolated replay store unavailable (%s).", type(exc).__name__)
        return jsonify(error="Isolated replay storage is unavailable; no record was confirmed."), 503
    raise exc


def _configured_read_only_snapshot_path():
    if current_app.config.get("PROJECT_B_PORTFOLIO_SNAPSHOT_READ_ONLY_ENABLED") is not True:
        raise PermissionError(
            "The portfolio snapshot read requires the explicit read-only integration flag."
        )
    path = current_app.config.get("PROJECT_B_PORTFOLIO_SNAPSHOT_PATH")
    if path is None:
        return None
    configured_path = Path(path)
    if not configured_path.is_absolute():
        raise PermissionError("The configured portfolio snapshot path must be absolute.")
    return configured_path


@paper_workspace.get("/project-b")
def intraday_terminal():
    return render_template("project_b_terminal.html")


@paper_workspace.get("/api/project-b/replay")
def replay_fixture():
    try:
        instrument_id = request.args.get("instrument", "ALMI_FIXTURE")
        arguments = {
            "timeframe": request.args.get("timeframe", "5m"),
            "hypothesis_id": request.args.get("hypothesis", "opening_range_breakout"),
            "opening_range_bars": request.args.get("opening_range_bars", "3"),
        }
        contract = VERIFIED_CAPTURE_CONTRACTS.get(instrument_id)
        if contract is not None:
            if "replay_mode" in request.args:
                cutoff_text = request.args.get("decision_cutoff_utc")
                try:
                    cutoff = (
                        datetime.fromisoformat(cutoff_text.strip().replace("Z", "+00:00"))
                        if cutoff_text is not None else None
                    )
                    packet = build_revision_aware_packet(
                        contract,
                        store=ProjectBFuturesStore(),
                        replay_mode=request.args["replay_mode"],
                        decision_cutoff=cutoff,
                        timeframe=arguments["timeframe"],
                        hypothesis_id=arguments["hypothesis_id"],
                        opening_range_bars=arguments["opening_range_bars"],
                    )
                except (OSError, sqlite3.Error, ProjectBFuturesStoreError) as exc:
                    current_app.logger.warning(
                        "Project B retained timeline unavailable (%s).", type(exc).__name__)
                    return jsonify(
                        error="The isolated futures timeline failed its read-only integrity check."
                    ), 503
                except NoEligibleTimelineObservations as exc:
                    return jsonify(
                        error=str(exc),
                        revision_timeline=exc.timeline,
                    ), 404
                except ValueError as exc:
                    return jsonify(error=str(exc)), 400
                return jsonify(packet)
            try:
                futures_store = ProjectBFuturesStore()
                preferred_interval = 30 if arguments["timeframe"] == "30m" else 5
                stored = futures_store.latest_capture(
                    contract.instrument_id, contract.contract_id,
                    interval_minutes=preferred_interval)
                if stored is None and preferred_interval == 30:
                    # Preserve the accepted legacy 5m captures as a fallback
                    # until a native 30m capture has been retained.
                    stored = futures_store.latest_capture(
                        contract.instrument_id, contract.contract_id,
                        interval_minutes=5)
            except (OSError, sqlite3.Error, ProjectBFuturesStoreError) as exc:
                current_app.logger.warning("Project B futures capture store unavailable (%s).", type(exc).__name__)
                return jsonify(error="The isolated futures replay store failed its read-only integrity check."), 503
            if stored:
                try:
                    packet = build_viewpoint_contract_packet(
                        contract,
                        raw_bytes=stored["raw_bytes"], provenance=stored["provenance"],
                        stored_at_utc=stored["ingested_at_utc"],
                        stored_at_sast=stored["ingested_at_sast"],
                        normalized_rows=stored["normalized_rows"], **arguments)
                except ValueError as exc:
                    raise ProjectBFuturesStoreError(
                        "The stored normalized rows disagree with the pinned raw CSV.") from exc
            else:
                if contract == ALSI_CAPTURE_CONTRACT:
                    packet = build_viewpoint_contract_packet(contract, **arguments)
                else:
                    return jsonify(error="The selected native futures capture is unavailable."), 503
        else:
            packet = build_replay_packet(
                instrument_id=instrument_id,
                confirm_alsi=request.args.get("confirm_alsi", "0") == "1",
                **arguments,
            )
    except ProjectBFuturesStoreError as exc:
        current_app.logger.warning("Project B normalized futures store failed validation (%s).", type(exc).__name__)
        return jsonify(error="The isolated futures replay store failed its read-only integrity check."), 503
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except OSError as exc:
        current_app.logger.warning("Project B replay source unavailable (%s).", type(exc).__name__)
        return jsonify(error="The selected replay source is unavailable; no data was changed."), 503
    return jsonify(packet)


@paper_workspace.get("/api/project-b/hypothesis-matrix")
def frozen_hypothesis_matrix():
    replay_mode = request.args.get("replay_mode", LATEST_RETAINED)
    instrument_id = request.args.get("instrument_id", "ALL")
    if replay_mode not in {
        LATEST_RETAINED, ACQUISITION_AS_OF, LEGACY_RECOVERY_AS_OF,
    }:
        return jsonify(error="Select one of the three supported historical replay modes."), 400
    if instrument_id not in {"ALL", "ALSI-DEC26.EDM", "ALSIMN-DEC26.EDM"}:
        return jsonify(error="Select ALL or a retained ALSI/ALMI contract."), 400
    try:
        result, fingerprint = _frozen_hypothesis_matrix()
    except (OSError, sqlite3.Error, ProjectBFuturesStoreError, ValueError) as exc:
        current_app.logger.warning(
            "Project B frozen hypothesis matrix unavailable (%s).", type(exc).__name__)
        return jsonify(
            error="The read-only frozen evaluation could not be verified against the retained store."
        ), 503
    rows = [
        row for row in _matrix_summary_rows(result)
        if row["replay_mode"] == replay_mode
        and (instrument_id == "ALL" or row["instrument_id"] == instrument_id)
    ]
    return jsonify(
        state="READ_ONLY_FROZEN_HYPOTHESIS_MATRIX",
        evaluation_version=result["evaluation_version"],
        replay_mode=replay_mode,
        replay_mode_description=result["replay_modes"][replay_mode],
        point_in_time_claim=False,
        research_performance_claim=False,
        instrument_filter=instrument_id,
        source_store_sha256=fingerprint,
        summaries=rows,
    )


@paper_workspace.get("/api/project-b/hypothesis-matrix/<evaluation_id>")
def frozen_hypothesis_detail(evaluation_id):
    if not re.fullmatch(r"[a-f0-9]{64}", evaluation_id):
        return jsonify(error="A valid evaluation identifier is required."), 400
    try:
        result, fingerprint = _frozen_hypothesis_matrix()
    except (OSError, sqlite3.Error, ProjectBFuturesStoreError, ValueError) as exc:
        current_app.logger.warning(
            "Project B frozen evaluation detail unavailable (%s).", type(exc).__name__)
        return jsonify(
            error="The read-only frozen evaluation could not be verified against the retained store."
        ), 503
    row = next(
        (item for item in result["evaluations"] if item["evaluation_id"] == evaluation_id),
        None,
    )
    if row is None:
        return jsonify(error="No retained frozen evaluation matches that identifier."), 404

    references = []
    seen = set()
    for role, field in (
        ("CURRENT_DECISION", "current_observation_ref"),
        ("HYPOTHESIS_INPUT", "input_observation_refs"),
        ("AVAILABLE_CONTEXT", "available_context_observation_refs"),
    ):
        values = row.get(field)
        if not isinstance(values, list):
            values = [values] if values else []
        for value in values:
            if value and value not in seen:
                references.append((role, value))
                seen.add(value)
    provenance, truncated = _bounded_provenance(result, references)
    summary = next(
        item for item in result["summaries"]
        if item["contract_id"] == row["contract_id"]
        and item["replay_mode"] == row["replay_mode"]
        and item["hypothesis_id"] == row["hypothesis_id"]
        and item.get("variant", "BASE") == row.get("variant", "BASE")
    )
    return jsonify(
        state="READ_ONLY_FROZEN_EVALUATION_DETAIL",
        evaluation_id=row["evaluation_id"],
        instrument_id=row["instrument_id"],
        contract_id=row["contract_id"],
        expiry_date=row["expiry_date"],
        hypothesis_id=row["hypothesis_id"],
        hypothesis_version=row["hypothesis_version"],
        variant=row.get("variant", "BASE"),
        replay_mode=row["replay_mode"],
        decision_timestamp_utc=row["decision_timestamp_utc"],
        selection_cutoff_utc=row["selection_cutoff_utc"],
        point_in_time_claim=False,
        signal_available=row["signal_available"],
        signal_side=row["signal_side"],
        unavailable_reason=row["unavailable_reason"],
        eligible_decisions=summary["eligible_decisions"],
        unavailable_evaluations=summary["unavailable_evaluations"],
        neutral_outcomes=summary["neutral_outcomes"],
        rejection_reasons=summary["rejection_reasons"],
        available_observation_count=row["available_observation_count"],
        context_record_count=len(row["available_context_record_ids"]),
        context_record_ids=row["available_context_record_ids"][:20],
        input_record_ids=row["input_record_ids"],
        input_observation_refs=row["input_observation_refs"],
        source_provenance=provenance,
        provenance_truncated=truncated,
        source_store_sha256=fingerprint,
        signal_values_redacted=True,
    )


@paper_workspace.post("/api/project-b/positions")
def save_replay_position():
    try:
        packet = _replay_packet_from_json(request.get_json(silent=True))
        receipt = ProjectBStore().save_position(packet)
    except (ValueError, OSError, sqlite3.Error) as exc:
        return _store_error(exc)
    return jsonify(**receipt, lifecycle=packet["lifecycle"], state="SYNTHETIC_REPLAY_ONLY"), 200 if receipt["duplicate"] else 201


@paper_workspace.get("/api/project-b/positions/<replay_id>")
def get_replay_position(replay_id):
    try:
        position = ProjectBStore().position(replay_id)
    except (OSError, sqlite3.Error) as exc:
        return _store_error(exc)
    if position is None:
        return jsonify(error="No saved synthetic replay position exists."), 404
    return jsonify(**position, state="SYNTHETIC_REPLAY_ONLY")


@paper_workspace.post("/api/project-b/positions/<replay_id>/review")
def review_replay_position(replay_id):
    try:
        data = request.get_json(silent=True) or {}
        if data.get("replay_id") != replay_id or data.get("review_acknowledged") is not True:
            raise ValueError("A simulation-only review acknowledgement is required.")
        receipt = ProjectBStore().acknowledge_review(replay_id)
    except (ValueError, OSError, sqlite3.Error) as exc:
        return _store_error(exc)
    return jsonify(**receipt, state="SYNTHETIC_REPLAY_ONLY")


@paper_workspace.get("/api/project-b/reports")
def list_replay_reports():
    try:
        reports = ProjectBStore().reports()
    except (OSError, sqlite3.Error) as exc:
        return _store_error(exc)
    return jsonify(reports=reports, state="SYNTHETIC_REPLAY_ONLY")


@paper_workspace.post("/api/project-b/reports")
def save_replay_report():
    try:
        packet = _replay_packet_from_json(request.get_json(silent=True))
        receipt = ProjectBStore().save_report(packet)
    except (ValueError, OSError, sqlite3.Error) as exc:
        return _store_error(exc)
    return jsonify(**receipt, state="SYNTHETIC_REPLAY_ONLY"), 200 if receipt["duplicate"] else 201


@paper_workspace.post("/api/project-b/research-risk")
def research_risk_scenario():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="A research scenario object is required."), 400
    from project_b_research_risk import calculate_research_position_size

    try:
        result = calculate_research_position_size(data)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    return jsonify(result)


def _retained_manual_position_price(instrument_id, contract_id):
    try:
        capture = ProjectBFuturesStore().latest_capture(instrument_id, contract_id)
    except (OSError, sqlite3.Error, ProjectBFuturesStoreError) as exc:
        current_app.logger.warning(
            "Project B retained price unavailable (%s).", type(exc).__name__,
        )
        return {
            "status": "UNAVAILABLE",
            "reason": "RETAINED_PRICE_SOURCE_UNAVAILABLE",
            "is_current": False,
            "unrealised_pnl_available": False,
        }
    if capture is None:
        return {
            "status": "UNAVAILABLE",
            "reason": "NO_RETAINED_PRICE_FOR_EXACT_CONTRACT",
            "is_current": False,
            "unrealised_pnl_available": False,
        }
    rows = [
        row for row in capture["normalized_rows"]
        if row.get("eligible_for_replay") and row.get("close_source_units") is not None
    ]
    if not rows:
        return {
            "status": "UNAVAILABLE",
            "reason": "NO_ELIGIBLE_RETAINED_PRICE_FOR_EXACT_CONTRACT",
            "is_current": False,
            "unrealised_pnl_available": False,
        }
    latest = max(rows, key=lambda row: row["interval_end_utc"])
    return {
        "status": "STALE_HISTORICAL_NOT_LIVE",
        "price": latest["close_source_units"],
        "price_unit": "retained source units; futures index-point meaning not independently verified",
        "event_timestamp": latest["interval_end_utc"],
        "retrieved_timestamp": capture["ingested_at_utc"],
        "source_id": capture["metadata"].get("source_id"),
        "source_sha256": capture["source_sha256"],
        "is_current": False,
        "unrealised_pnl_available": False,
        "reason": "Offline retained historical close only; no authenticated current-price source is connected.",
    }


@paper_workspace.get("/api/project-b/manual-positions")
def list_owner_entered_positions():
    try:
        positions = ProjectBStore().manual_positions()
        for position in positions:
            retained_price = _retained_manual_position_price(
                position["instrument_id"], position["contract_id"],
            )
            position["latest_retained_price"] = retained_price
            price_value = retained_price.get("price")
            stop_value = position.get("latest_advisory_stop") or position.get("intended_stop_loss")
            target_value = position.get("target_price")
            if price_value is None:
                position["distance_from_latest_retained_close"] = {
                    "status": "UNAVAILABLE",
                    "basis": "No retained close; no distance is inferred.",
                }
            else:
                try:
                    close = Decimal(str(price_value))
                    direction = Decimal("1") if position["side"] == "LONG" else Decimal("-1")
                    position["distance_from_latest_retained_close"] = {
                        "status": "STALE_HISTORICAL_REFERENCE",
                        "to_stop": (
                            str(direction * (close - Decimal(stop_value)))
                            if stop_value is not None else None
                        ),
                        "to_target": (
                            str(direction * (Decimal(target_value) - close))
                            if target_value is not None else None
                        ),
                        "basis": "Signed source-price units from a stale retained close, not current market distance.",
                    }
                except (InvalidOperation, ValueError):
                    position["distance_from_latest_retained_close"] = {
                        "status": "UNAVAILABLE",
                        "basis": "Retained price or stop/target could not be compared.",
                    }
    except (OSError, sqlite3.Error) as exc:
        return _store_error(exc)
    return jsonify(
        positions=positions,
        state="OWNER_ENTERED_MANUAL_ONLY",
        broker_confirmation="NOT_INDEPENDENTLY_VERIFIED",
        broker_actions_available=False,
    )


@paper_workspace.get("/api/project-b/portfolio-reconciliation")
def read_portfolio_reconciliation():
    from application.portfolio_snapshot import PortfolioSnapshotStore

    try:
        project_b_store = ProjectBStore()
        snapshot_path = _configured_read_only_snapshot_path()
        snapshot_store = PortfolioSnapshotStore(path=snapshot_path)
        snapshot = snapshot_store.report_status()
        reconciliation = reconcile_portfolio_snapshot(
            project_b_store.manual_positions(), snapshot,
        )
        reconciliation["alerts"] = project_b_store.record_portfolio_alerts(
            reconciliation["alerts"],
        )
        subject_ids = {
            str(row.get("owner_position_id")) for row in reconciliation["owner_positions"]
            if row.get("owner_position_id")
        } | {
            str(row.get("broker_position", {}).get("position_id"))
            for row in reconciliation["broker_positions"]
            if row.get("broker_position", {}).get("position_id")
        }
        reconciliation["reviews"] = project_b_store.reconciliation_reviews(
            sorted(subject_ids),
        )
        for row in reconciliation["owner_positions"]:
            subject_id = str(row.get("owner_position_id"))
            broker_id = str(row.get("broker_position_id") or "")
            row["review_receipts"] = [
                review for review in reconciliation["reviews"]
                if review["subject_id"] in {subject_id, broker_id}
            ]
        for row in reconciliation["broker_positions"]:
            broker_id = str(row.get("broker_position", {}).get("position_id") or "")
            row["review_receipts"] = [
                review for review in reconciliation["reviews"]
                if review["subject_id"] == broker_id
            ]
    except PermissionError as exc:
        current_app.logger.warning(
            "Project B portfolio snapshot read is disabled or misconfigured."
        )
        return jsonify(error=str(exc), state="UNAVAILABLE"), 403
    except (OSError, sqlite3.Error) as exc:
        return _store_error(exc)
    reconciliation["state"] = (
        "AVAILABLE" if reconciliation["positions_collection"]["freshness"] in {
            "FRESH", "STALE", "PARTIAL",
        } or reconciliation["working_orders_collection"]["freshness"] in {
            "FRESH", "STALE", "PARTIAL",
        } else "UNAVAILABLE"
    )
    reconciliation["alert_delivery"] = "ISOLATED_IN_APP_ONLY"
    return jsonify(reconciliation)


@paper_workspace.get("/api/project-b/contract-reference")
def read_contract_reference():
    contract_id = request.args.get("contract_id", "").strip()
    if not contract_id or len(contract_id) > 80:
        return jsonify(error="Provide an exact supported contract identity."), 400
    terms = contract_reference(contract_id)
    if terms is None:
        return jsonify(
            state="UNAVAILABLE",
            contract_id=contract_id,
            message="No exact dated public reference is retained for this contract.",
            execution_use="DISABLED",
            actual_account_sizing_use="DISABLED",
        ), 404
    try:
        quantity = int(request.args.get("contracts", "1"))
        price = Decimal(request.args.get("reference_price", "1"))
    except (TypeError, ValueError, InvalidOperation):
        return jsonify(error="Contract count and reference price must be numeric."), 400
    if not 1 <= quantity <= 100000 or not price.is_finite() or not 0 < price <= 10000000:
        return jsonify(error="Contract count or reference price is outside supported bounds."), 400
    schedule = public_ost_reference_schedule(contract_id)
    entry = transition_cost(schedule, 0, quantity, float(price))
    exit_ = transition_cost(schedule, quantity, 0, float(price))
    return jsonify(
        state="PUBLIC_REFERENCE_ONLY",
        terms=terms,
        cost_estimate={
            "status": "PARTIAL",
            "quantity_contracts": quantity,
            "known_public_brokerage_vat_subtotal_zar": (
                entry.known_subtotal + exit_.known_subtotal
            ),
            "all_in_round_trip_zar": None,
            "missing_components": sorted(set(
                entry.missing_components + exit_.missing_components,
            )),
            "schedule_id": schedule.schedule_id,
            "source_name": schedule.source_name,
            "source_url": schedule.source_url,
            "checked_at": schedule.checked_at,
            "warning": (
                "Known public brokerage plus VAT only; exchange, clearing, spread, "
                "slippage and account-specific charges are unavailable. This is not "
                "an all-in cost or actual-account estimate."
            ),
        },
        actual_account_sizing_use="DISABLED",
        execution_use="DISABLED",
    )


@paper_workspace.post("/api/project-b/reconciliation-reviews")
def record_portfolio_reconciliation_review():
    try:
        receipt = ProjectBStore().record_reconciliation_review(request.get_json(silent=True))
    except (ValueError, OSError, sqlite3.Error) as exc:
        return _store_error(exc)
    return jsonify(**receipt, broker_action=False, acknowledgement_only=True), (
        200 if receipt["duplicate"] else 201
    )


@paper_workspace.post("/api/project-b/manual-positions")
def record_owner_entered_position():
    try:
        receipt = ProjectBStore().record_owner_entry(request.get_json(silent=True))
    except (ValueError, OSError, sqlite3.Error) as exc:
        return _store_error(exc)
    return jsonify(**receipt), 200 if receipt["duplicate"] else 201


@paper_workspace.post("/api/project-b/manual-positions/<position_id>/closing-fills")
def record_owner_closing_fill(position_id):
    try:
        receipt = ProjectBStore().record_manual_closing_fill(
            position_id, request.get_json(silent=True),
        )
    except (ValueError, OSError, sqlite3.Error) as exc:
        return _store_error(exc)
    return jsonify(**receipt), 200 if receipt["duplicate"] else 201


@paper_workspace.post("/api/project-b/manual-positions/<position_id>/advisory-stops")
def record_advisory_trailing_stop(position_id):
    try:
        receipt = ProjectBStore().record_advisory_stop(
            position_id, request.get_json(silent=True),
        )
    except (ValueError, OSError, sqlite3.Error) as exc:
        return _store_error(exc)
    return jsonify(**receipt), 201


@paper_workspace.post("/api/project-b/manual-positions/<position_id>/risk")
def assess_owner_entered_position_risk(position_id):
    try:
        receipt = ProjectBStore().record_manual_risk_scenario(
            position_id, request.get_json(silent=True),
        )
    except (ValueError, OSError, sqlite3.Error) as exc:
        return _store_error(exc)
    return jsonify(**receipt), 200


@paper_workspace.get("/api/project-b/alerts")
def list_replay_alerts():
    try:
        alerts = ProjectBStore().alerts()
        workflow_alerts = ProjectBStore().workflow_alerts()
        conditions = ProjectBStore().workflow_conditions()
    except (OSError, sqlite3.Error) as exc:
        return _store_error(exc)
    return jsonify(
        alerts=alerts,
        workflow_alerts=workflow_alerts,
        conditions=conditions,
        delivery="ISOLATED_IN_APP_ONLY",
    )


@paper_workspace.post("/api/project-b/workflow-alerts")
def record_workflow_alert():
    try:
        receipt = ProjectBStore().record_workflow_condition(
            request.get_json(silent=True),
        )
    except (ValueError, OSError, sqlite3.Error) as exc:
        return _store_error(exc)
    return jsonify(
        **receipt,
        external_notification_sent=False,
        broker_action=False,
    ), 200 if receipt["duplicate"] or not receipt["active"] else 201


@paper_workspace.post("/api/project-b/alerts")
def record_replay_alert():
    try:
        packet = _replay_packet_from_json(request.get_json(silent=True))
        receipt = ProjectBStore().record_replay_alert(packet)
    except (ValueError, OSError, sqlite3.Error) as exc:
        return _store_error(exc)
    return jsonify(**receipt, state="SYNTHETIC_REPLAY_ONLY"), 200 if receipt["duplicate"] else 201


@paper_workspace.route("/project-b/paper", methods=["GET", "POST"])
def paper_fill():
    result = error = None
    if request.method == "POST":
        try:
            data = request.form
            side = {"long": 1, "short": -1}[data["side"]]
            quantity = int(data["quantity"])
            entry, exit_price = (Decimal(data[key]) for key in ("entry", "exit"))
            if not 1 <= quantity <= 100000 or any(
                not price.is_finite() or not Decimal("0") < price <= 10000000
                for price in (entry, exit_price)
            ):
                raise ValueError
            schedule = provisional_ost_schedule("ALMI_DEC26")
            legs = (transition_cost(schedule, 0, quantity, float(entry)),
                    transition_cost(schedule, quantity, 0, float(exit_price)))
            result = dict(gross=side * quantity * (exit_price - entry),
                          brokerage=sum(leg.known_subtotal for leg in legs))
        except (KeyError, ValueError, InvalidOperation):
            error = "Enter a direction, whole contracts and positive paper fill prices within the displayed limits."
    return render_template("project_b_paper.html", result=result, error=error), 422 if error else 200
