"""Offline paper workspace and synthetic replay API for Project B."""
from decimal import Decimal, InvalidOperation
from flask import Blueprint, current_app, jsonify, render_template, request
import sqlite3
from project_b_costs import provisional_ost_schedule, transition_cost
from project_b_replay import build_replay_packet
from project_b_viewpoint_replay import (
    ALSI_CAPTURE_CONTRACT, VERIFIED_CAPTURE_CONTRACTS, build_viewpoint_contract_packet,
)
from project_b_futures_store import ProjectBFuturesStore, ProjectBFuturesStoreError
from project_b_store import ProjectBStore, ProjectBStoreConflict, ProjectBWorkflowConflict

paper_workspace = Blueprint("project_b_paper", __name__)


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
            try:
                stored = ProjectBFuturesStore().latest_capture(
                    contract.instrument_id, contract.contract_id)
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


@paper_workspace.get("/api/project-b/alerts")
def list_replay_alerts():
    try:
        alerts = ProjectBStore().alerts()
    except (OSError, sqlite3.Error) as exc:
        return _store_error(exc)
    return jsonify(alerts=alerts, state="SYNTHETIC_REPLAY_ONLY")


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
