"""Frozen-hypothesis evaluation over the read-only Project B timeline."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
from zoneinfo import ZoneInfo

from intraday_data import IntradayBar, SourcePolicy
from intraday_instruments import DataGrade
from intraday_sessions import SessionWindow
from project_b_hypotheses import (
    HYPOTHESES,
    VERSION as HYPOTHESIS_VERSION,
    HypothesisConfig,
    HypothesisSignal,
    apply_alsi_confirmation,
    evaluate_hypothesis,
)
from project_b_revision_timeline import (
    ACQUISITION_AS_OF,
    LEGACY_RECOVERY_AS_OF,
    LATEST_RETAINED,
    select_revision_timeline,
)


UTC = timezone.utc
SAST = ZoneInfo("Africa/Johannesburg")
EVALUATION_VERSION = "project-b-frozen-hypothesis-evaluation-v1"
REPLAY_MODES = (LATEST_RETAINED, ACQUISITION_AS_OF, LEGACY_RECOVERY_AS_OF)

HYPOTHESIS_REQUIREMENTS = {
    "opening_range_breakout": (
        "Completed 5-minute OHLC bars from the session open through the decision; "
        "complete opening range and prior/current close; no session-prefix gaps."
    ),
    "vwap_trend_continuation": (
        "Complete same-session 5-minute prefix, source-reported VWAP and verified "
        "volume semantics; no typical-price VWAP substitution."
    ),
    "impulse_long": (
        "Complete recent 5-minute OHLC window, 14 prior true-range bars and "
        "three-bar close move; no gap in the impulse window."
    ),
    "impulse_short": (
        "Complete recent 5-minute OHLC window, 14 prior true-range bars and "
        "three-bar close move; no gap in the impulse window."
    ),
}


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _digest(value: dict) -> str:
    return hashlib.sha256(json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode("utf-8")).hexdigest()


def _session_for(day: str) -> SessionWindow:
    from datetime import date, time

    session_date = date.fromisoformat(day)
    return SessionWindow(
        session_id=f"JSE-EDM-{day}",
        session_date=day,
        open_time=datetime.combine(session_date, time(8, 30), tzinfo=SAST),
        close_time=datetime.combine(session_date, time(17, 30), tzinfo=SAST),
        calendar_version="JSE_EQUITY_DERIVATIVES_HOURS_2025_DIRECTIVE",
    )


def _session_date(item: dict) -> str:
    return item["interval_start"].astimezone(SAST).date().isoformat()


def _observation_ref(contract, replay_mode: str, item: dict) -> str:
    return _digest({
        "contract_id": contract.contract_id,
        "replay_mode": replay_mode,
        "source_version": item["source_version"],
        "source_provenance": item["source_provenance"],
        "selected_revision": item["selected_revision"],
        "revision_status": item["revision_status"],
        "retained_revision_count": item["retained_revision_count"],
    })


def _catalog_entry(contract, replay_mode: str, item: dict) -> dict:
    return {
        "source_id": item["source_id"],
        "instrument_id": item["instrument_id"],
        "contract_id": item["contract_id"],
        "expiry_date": item["expiry_date"],
        "interval_start_utc": _iso(item["interval_start"]),
        "interval_end_utc": _iso(item["interval_end"]),
        "source_version": item["source_version"],
        "selected_revision": item["selected_revision"],
        "revision_status": item["revision_status"],
        "retained_revision_count": item["retained_revision_count"],
        "selection_mode": replay_mode,
        "source_provenance": item["source_provenance"],
    }


def _to_bars(contract, replay_mode: str, observations: list[dict],
             decision_time: datetime) -> tuple[tuple[IntradayBar, ...], dict[str, dict]]:
    source = SourcePolicy(
        source_id=contract.source_id,
        authority_tier=3,
        access_mode="manual_research",
        data_grade=DataGrade.RESEARCH,
        max_age_seconds=315360000,
        availability_basis="capture_clock",
        status=(
            "LATEST_RETAINED_DIAGNOSTIC_NOT_POINT_IN_TIME"
            if replay_mode == LATEST_RETAINED
            else "RECORDED_CAPTURE_CLOCK_PROVIDER_PUBLICATION_UNKNOWN"
        ),
    )
    bars = []
    item_by_record_id = {}
    for item in observations:
        event_time = item["interval_end"]
        availability = (
            event_time if replay_mode == LATEST_RETAINED
            else item["effective_eligibility_at_utc"]
        )
        bar = IntradayBar(
            instrument_id=item["instrument_id"],
            interval_start=item["interval_start"],
            event_time=event_time,
            available_time=availability,
            decision_time=decision_time,
            ingestion_timestamp=max(event_time, item["ingested_at_utc"]),
            session_id=f"JSE-EDM-{_session_date(item)}",
            session_date=_session_date(item),
            timeframe="5m",
            source=source,
            open=float(item["open"]),
            high=float(item["high"]),
            low=float(item["low"]),
            close=float(item["close"]),
            volume=float(item["volume"]),
            currency="ZAR",
            market_state="OPEN",
        )
        bars.append(bar)
        item_by_record_id[bar.record_id] = item
    return tuple(bars), item_by_record_id


def _input_references(contract, replay_mode, signal, item_by_record_id, catalog):
    refs = []
    ids = []
    for record_id in signal.input_record_ids:
        item = item_by_record_id.get(record_id)
        if item is None:
            ids.append(record_id)
            continue
        ref = _observation_ref(contract, replay_mode, item)
        catalog.setdefault(ref, _catalog_entry(contract, replay_mode, item))
        ids.append(record_id)
        if ref not in refs:
            refs.append(ref)
    return ids, refs


def _available_context_references(contract, replay_mode, item_by_record_id, catalog):
    ids = []
    refs = []
    for record_id, item in sorted(item_by_record_id.items()):
        ref = _observation_ref(contract, replay_mode, item)
        catalog.setdefault(ref, _catalog_entry(contract, replay_mode, item))
        ids.append(record_id)
        if ref not in refs:
            refs.append(ref)
    return ids, refs


def _unavailable_row(contract, replay_mode, hypothesis_id, decision_time,
                     reason, *, timeline, current=None, session_items=(),
                     item_by_record_id=None, catalog=None):
    current_ref = None
    available_context_record_ids, available_context_refs = (
        _available_context_references(
            contract, replay_mode, item_by_record_id or {}, catalog,
        )
    )
    if current is not None:
        current_ref = _observation_ref(contract, replay_mode, current)
        catalog.setdefault(current_ref, _catalog_entry(contract, replay_mode, current))
    return {
        "evaluation_id": _digest({
            "contract_id": contract.contract_id,
            "replay_mode": replay_mode,
            "hypothesis_id": hypothesis_id,
            "decision_time_utc": _iso(decision_time),
        }),
        "instrument_id": contract.instrument_id,
        "contract_id": contract.contract_id,
        "expiry_date": contract.expiry_date,
        "hypothesis_id": hypothesis_id,
        "hypothesis_version": HYPOTHESIS_VERSION,
        "replay_mode": replay_mode,
        "decision_timestamp_utc": _iso(decision_time),
        "selection_cutoff_utc": (
            timeline.get("decision_cutoff_utc") if replay_mode == LATEST_RETAINED
            else _iso(decision_time)
        ),
        "point_in_time_claim": False,
        "current_observation_eligible": current is not None,
        "current_observation_ref": current_ref,
        "available_observation_count": len(session_items),
        "signal_available": False,
        "signal_side": "NO_SIGNAL",
        "signal_side_value": 0,
        "unavailable_reason": reason,
        "signal_values": {},
        "input_record_ids": [],
        "input_observation_refs": [],
        "available_context_record_ids": available_context_record_ids,
        "available_context_observation_refs": available_context_refs,
        "alsi_confirmation": None,
    }


def _timeline_gaps(observations: list[dict]) -> list[dict]:
    grouped = defaultdict(list)
    for item in observations:
        grouped[_session_date(item)].append(item)
    gaps = []
    for day, items in sorted(grouped.items()):
        items.sort(key=lambda item: item["interval_start"])
        for previous, following in zip(items, items[1:]):
            missing = int(
                (following["interval_start"] - previous["interval_start"]).total_seconds()
                // 300
            ) - 1
            if missing > 0:
                gaps.append({
                    "session_date": day,
                    "after_interval_end_utc": _iso(previous["interval_end"]),
                    "before_interval_start_utc": _iso(following["interval_start"]),
                    "missing_five_minute_slots": missing,
                })
    return gaps


def evaluate_contract_observations(contract, observations, audit, *,
                                   config=HypothesisConfig()):
    """Evaluate every retained candle decision independently for each replay mode."""
    observations = tuple(observations)
    candidate_times = sorted({item.interval_end for item in observations})
    latest_timeline = select_revision_timeline(
        observations,
        replay_mode=LATEST_RETAINED,
        audit=audit,
    )
    latest_selected = latest_timeline["selected_observations"]
    ambiguous_times_by_mode = {}
    summaries = []
    evaluations = []
    signal_lookup = {}
    context_lookup = {}
    catalog = {}

    for replay_mode in REPLAY_MODES:
        summary_by_hypothesis = {
            hypothesis_id: {
                "instrument_id": contract.instrument_id,
                "contract_id": contract.contract_id,
                "expiry_date": contract.expiry_date,
                "hypothesis_id": hypothesis_id,
                "hypothesis_version": HYPOTHESIS_VERSION,
                "configuration_version": config.version,
                "replay_mode": replay_mode,
                "evaluated_decisions": len(candidate_times),
                "available_observations": set(),
                "decisions_with_current_observation": 0,
                "eligible_decisions": 0,
                "long_signals": 0,
                "short_signals": 0,
                "neutral_outcomes": 0,
                "unavailable_evaluations": 0,
                "rejection_reasons": Counter(),
                "session_dates": set(),
                "gap_exclusions": Counter(),
                "cutoff_exclusion_occurrences": Counter(),
            }
            for hypothesis_id in sorted(HYPOTHESES)
        }
        selected_union = {}
        ambiguous_times = set()

        for decision_time in candidate_times:
            if replay_mode == LATEST_RETAINED:
                timeline = latest_timeline
            else:
                timeline = select_revision_timeline(
                    observations,
                    replay_mode=replay_mode,
                    decision_cutoff=decision_time,
                    audit=audit,
                )
            selected = timeline["selected_observations"]
            matching_conflicts = {
                conflict["interval_end_utc"]
                for conflict in timeline["unresolved_ambiguities"]
            }
            session_date = decision_time.astimezone(SAST).date().isoformat()
            session = _session_for(session_date)
            session_items = [
                item for item in selected
                if _session_date(item) == session_date
                and item["interval_end"] <= decision_time
            ]
            selected_union.update({
                (item["interval_start"], item["source_version"]): item
                for item in session_items
            })
            current = next(
                (item for item in session_items if item["interval_end"] == decision_time),
                None,
            )
            if not current:
                if _iso(decision_time) in matching_conflicts:
                    ambiguous_times.add(_iso(decision_time))

            bars, item_by_record_id = _to_bars(
                contract, replay_mode, session_items, decision_time,
            )
            context_key = (contract.contract_id, replay_mode, _iso(decision_time))
            context_lookup[context_key] = {
                "timeline": timeline,
                "session_items": session_items,
                "current": current,
                "bars": bars,
                "item_by_record_id": item_by_record_id,
                "session": session,
            }

            for hypothesis_id in sorted(HYPOTHESES):
                summary = summary_by_hypothesis[hypothesis_id]
                summary["available_observations"].update(
                    (item["interval_start"], item["source_version"])
                    for item in session_items
                )
                summary["cutoff_exclusion_occurrences"].update(
                    timeline["excluded_observation_counts"]
                )
                if current is None:
                    reason = (
                        "AMBIGUOUS_CURRENT_REVISION"
                        if _iso(decision_time) in matching_conflicts
                        else "NO_ELIGIBLE_CANDLE_AT_DECISION_TIME"
                    )
                    row = _unavailable_row(
                        contract, replay_mode, hypothesis_id, decision_time,
                        reason, timeline=timeline, session_items=session_items,
                        item_by_record_id=item_by_record_id, catalog=catalog,
                    )
                    signal = None
                else:
                    result = evaluate_hypothesis(
                        hypothesis_id,
                        contract.instrument_id,
                        bars,
                        decision_time,
                        session,
                        config,
                    )
                    input_ids, input_refs = _input_references(
                        contract, replay_mode, result, item_by_record_id, catalog,
                    )
                    current_ref = _observation_ref(contract, replay_mode, current)
                    catalog.setdefault(
                        current_ref, _catalog_entry(contract, replay_mode, current),
                    )
                    available_context_record_ids, available_context_refs = (
                        _available_context_references(
                            contract, replay_mode, item_by_record_id, catalog,
                        )
                    )
                    row = {
                        "evaluation_id": _digest({
                            "contract_id": contract.contract_id,
                            "replay_mode": replay_mode,
                            "hypothesis_id": hypothesis_id,
                            "decision_time_utc": _iso(decision_time),
                        }),
                        "instrument_id": contract.instrument_id,
                        "contract_id": contract.contract_id,
                        "expiry_date": contract.expiry_date,
                        "hypothesis_id": hypothesis_id,
                        "hypothesis_version": result.version,
                        "configuration_version": config.version,
                        "replay_mode": replay_mode,
                        "decision_timestamp_utc": _iso(decision_time),
                        "selection_cutoff_utc": (
                            timeline.get("decision_cutoff_utc")
                            if replay_mode == LATEST_RETAINED
                            else _iso(decision_time)
                        ),
                        "point_in_time_claim": False,
                        "current_observation_eligible": True,
                        "current_observation_ref": current_ref,
                        "available_observation_count": len(session_items),
                        "signal_available": result.available,
                        "signal_side": (
                            "LONG" if result.side == 1
                            else "SHORT" if result.side == -1
                            else "NO_SIGNAL"
                        ),
                        "signal_side_value": result.side,
                        "unavailable_reason": result.reason,
                        "signal_values": result.values,
                        "input_record_ids": input_ids,
                        "input_observation_refs": input_refs,
                        "available_context_record_ids": available_context_record_ids,
                        "available_context_observation_refs": available_context_refs,
                        "alsi_confirmation": None,
                    }
                    signal = result

                evaluations.append(row)
                signal_lookup[(
                    contract.contract_id, replay_mode, _iso(decision_time), hypothesis_id,
                )] = signal
                context_lookup[context_key]["hypothesis_rows"] = (
                    context_lookup[context_key].get("hypothesis_rows", {})
                )
                context_lookup[context_key]["hypothesis_rows"][hypothesis_id] = row
                if current is not None:
                    summary["decisions_with_current_observation"] += 1
                    summary["session_dates"].add(session_date)
                if signal is None or not signal.available:
                    summary["unavailable_evaluations"] += 1
                    summary["rejection_reasons"][row["unavailable_reason"] or "UNAVAILABLE"] += 1
                    if row["unavailable_reason"] in {
                        "SESSION_PREFIX_HAS_GAP", "IMPULSE_WINDOW_HAS_GAP",
                        "SESSION_PREFIX_INCOMPLETE",
                    }:
                        summary["gap_exclusions"][row["unavailable_reason"]] += 1
                else:
                    summary["eligible_decisions"] += 1
                    if signal.side == 1:
                        summary["long_signals"] += 1
                    elif signal.side == -1:
                        summary["short_signals"] += 1
                    else:
                        summary["neutral_outcomes"] += 1

        selected_unique = list(selected_union.values())
        gaps = _timeline_gaps(selected_unique)
        ambiguous_times_by_mode[replay_mode] = sorted(ambiguous_times)
        for hypothesis_id, summary in summary_by_hypothesis.items():
            summary["available_observations"] = len(summary["available_observations"])
            summary["session_dates"] = sorted(summary["session_dates"])
            summary["session_coverage_count"] = len(summary["session_dates"])
            summary["gap_exclusions"] = dict(sorted(summary["gap_exclusions"].items()))
            summary["rejection_reasons"] = dict(sorted(summary["rejection_reasons"].items()))
            summary["unique_within_session_gap_boundaries"] = len(gaps)
            summary["unique_missing_five_minute_slots"] = sum(
                gap["missing_five_minute_slots"] for gap in gaps
            )
            summary["cutoff_exclusion_occurrences"] = dict(
                sorted(summary["cutoff_exclusion_occurrences"].items())
            )
            summary["requirements"] = HYPOTHESIS_REQUIREMENTS[hypothesis_id]
            summary["frozen_configuration"] = {
                "opening_range_bars": config.opening_range_bars,
                "vwap_slope_bars": config.vwap_slope_bars,
                "impulse_lookback_bars": config.impulse_lookback_bars,
                "atr_period": config.atr_period,
                "impulse_atr_multiple": config.impulse_atr_multiple,
                "minimum_vwap_slope_bps": config.minimum_vwap_slope_bps,
            }
            summaries.append(summary)

    return {
        "instrument_id": contract.instrument_id,
        "contract_id": contract.contract_id,
        "expiry_date": contract.expiry_date,
        "source_id": contract.source_id,
        "audit": audit,
        "decision_timestamps_utc": [_iso(value) for value in candidate_times],
        "latest_retained_selection_count": len(latest_selected),
        "ambiguous_decision_timestamps_by_mode": ambiguous_times_by_mode,
        "summaries": summaries,
        "evaluations": evaluations,
        "context_lookup": context_lookup,
        "signal_lookup": signal_lookup,
        "provenance_catalog": catalog,
    }


def _confirmation_evaluation_id(contract_id, replay_mode, hypothesis_id, decision_time):
    return _digest({
        "contract_id": contract_id,
        "replay_mode": replay_mode,
        "hypothesis_id": hypothesis_id,
        "decision_time_utc": decision_time,
        "variant": "EXACT_TIME_ALSI_CONFIRMATION",
    })


def run_frozen_hypothesis_evaluation(*, store, contracts=None,
                                     config=HypothesisConfig()):
    """Run isolated retained-data comparisons without writing to either store."""
    if contracts is None:
        from project_b_viewpoint_replay import VERIFIED_CAPTURE_CONTRACTS

        contracts = tuple(VERIFIED_CAPTURE_CONTRACTS.values())
    contracts = tuple(sorted(contracts, key=lambda item: item.instrument_id))
    results = {}
    all_summaries = []
    all_evaluations = []
    provenance_catalog = {}

    from project_b_revision_timeline import load_retained_observations

    for contract in contracts:
        observations, audit = load_retained_observations(contract, store)
        result = evaluate_contract_observations(
            contract, observations, audit, config=config,
        )
        results[contract.contract_id] = result
        all_summaries.extend(result["summaries"])
        all_evaluations.extend(result["evaluations"])
        provenance_catalog.update(result["provenance_catalog"])

    almi_contracts = [
        contract for contract in contracts
        if contract.instrument_id == "ALSIMN-DEC26.EDM"
    ]
    alsi_contracts = [
        contract for contract in contracts
        if contract.instrument_id == "ALSI-DEC26.EDM"
    ]
    for almi_contract in almi_contracts:
        for alsi_contract in alsi_contracts:
            almi_result = results[almi_contract.contract_id]
            alsi_result = results[alsi_contract.contract_id]
            for replay_mode in REPLAY_MODES:
                for decision_time_text in almi_result["decision_timestamps_utc"]:
                    for hypothesis_id in sorted(HYPOTHESES):
                        primary = almi_result["signal_lookup"].get((
                            almi_contract.contract_id, replay_mode,
                            decision_time_text, hypothesis_id,
                        ))
                        alsi_signal = alsi_result["signal_lookup"].get((
                            alsi_contract.contract_id, replay_mode,
                            decision_time_text, hypothesis_id,
                        ))
                        primary_row = next(
                            row for row in almi_result["evaluations"]
                            if row["replay_mode"] == replay_mode
                            and row["decision_timestamp_utc"] == decision_time_text
                            and row["hypothesis_id"] == hypothesis_id
                        )
                        alsi_row = next(
                            (
                                row for row in alsi_result["evaluations"]
                            if row["replay_mode"] == replay_mode
                            and row["decision_timestamp_utc"] == decision_time_text
                            and row["hypothesis_id"] == hypothesis_id
                            ),
                            None,
                        )
                        if alsi_row is None:
                            alsi_row = {
                                "current_observation_eligible": False,
                                "available_observation_count": 0,
                                "input_observation_refs": [],
                                "available_context_record_ids": [],
                                "available_context_observation_refs": [],
                            }
                        event_time = datetime.fromisoformat(
                            decision_time_text.replace("Z", "+00:00")
                        )
                        session_date = event_time.astimezone(SAST).date().isoformat()
                        if primary is None:
                            primary = HypothesisSignal(
                                hypothesis_id=hypothesis_id,
                                instrument_id=almi_contract.instrument_id,
                                session_id=f"JSE-EDM-{session_date}",
                                session_date=session_date,
                                event_time=event_time,
                                decision_time=event_time,
                                side=0,
                                available=False,
                                reason=primary_row["unavailable_reason"] or "UNAVAILABLE",
                                values={},
                                input_record_ids=(),
                            )
                        if alsi_signal is None:
                            alsi_signal = HypothesisSignal(
                                hypothesis_id=hypothesis_id,
                                instrument_id=alsi_contract.instrument_id,
                                session_id=f"JSE-EDM-{session_date}",
                                session_date=session_date,
                                event_time=event_time,
                                decision_time=event_time,
                                side=0,
                                available=False,
                                reason="NO_ELIGIBLE_CANDLE_AT_DECISION_TIME",
                                values={},
                                input_record_ids=(),
                            )
                        confirmed = apply_alsi_confirmation(
                            primary,
                            alsi_signal,
                            expected_primary_instrument_id=almi_contract.instrument_id,
                            expected_alsi_instrument_id=alsi_contract.instrument_id,
                        )
                        input_refs = list(dict.fromkeys(
                            primary_row["input_observation_refs"]
                            + alsi_row["input_observation_refs"]
                        ))
                        row = {
                            "evaluation_id": _confirmation_evaluation_id(
                                almi_contract.contract_id, replay_mode,
                                hypothesis_id, decision_time_text,
                            ),
                            "instrument_id": almi_contract.instrument_id,
                            "contract_id": almi_contract.contract_id,
                            "expiry_date": almi_contract.expiry_date,
                            "hypothesis_id": hypothesis_id,
                            "variant": "EXACT_TIME_ALSI_CONFIRMATION",
                            "hypothesis_version": confirmed.version,
                            "configuration_version": config.version,
                            "replay_mode": replay_mode,
                            "decision_timestamp_utc": decision_time_text,
                            "selection_cutoff_utc": (
                                primary_row["selection_cutoff_utc"]
                            ),
                            "point_in_time_claim": False,
                            "current_observation_eligible": primary_row[
                                "current_observation_eligible"
                            ],
                            "current_observation_ref": primary_row[
                                "current_observation_ref"
                            ],
                            "available_observation_count": (
                                primary_row["available_observation_count"]
                                + alsi_row["available_observation_count"]
                            ),
                            "signal_available": confirmed.available,
                            "signal_side": (
                                "LONG" if confirmed.side == 1
                                else "SHORT" if confirmed.side == -1
                                else "NO_SIGNAL"
                            ),
                            "signal_side_value": confirmed.side,
                            "unavailable_reason": confirmed.reason,
                            "signal_values": confirmed.values,
                            "input_record_ids": list(confirmed.input_record_ids),
                            "input_observation_refs": input_refs,
                            "available_context_record_ids": list(dict.fromkeys(
                                primary_row["available_context_record_ids"]
                                + alsi_row["available_context_record_ids"]
                            )),
                            "available_context_observation_refs": list(dict.fromkeys(
                                primary_row["available_context_observation_refs"]
                                + alsi_row["available_context_observation_refs"]
                            )),
                            "alsi_confirmation": {
                                "instrument_id": alsi_contract.instrument_id,
                                "contract_id": alsi_contract.contract_id,
                                "signal_available": alsi_signal.available,
                                "signal_side": (
                                    "LONG" if alsi_signal.side == 1
                                    else "SHORT" if alsi_signal.side == -1
                                    else "NO_SIGNAL"
                                ),
                                "unavailable_reason": alsi_signal.reason,
                                "event_time_utc": _iso(alsi_signal.event_time),
                                "decision_time_utc": _iso(alsi_signal.decision_time),
                            },
                        }
                        all_evaluations.append(row)
                        if decision_time_text == almi_result["decision_timestamps_utc"][-1]:
                            all_summaries.append({
                            "instrument_id": almi_contract.instrument_id,
                            "contract_id": almi_contract.contract_id,
                            "expiry_date": almi_contract.expiry_date,
                            "hypothesis_id": hypothesis_id,
                            "variant": "EXACT_TIME_ALSI_CONFIRMATION",
                            "hypothesis_version": confirmed.version,
                            "configuration_version": config.version,
                            "replay_mode": replay_mode,
                            "evaluated_decisions": len(
                                almi_result["decision_timestamps_utc"]
                            ),
                            "available_observations": len(set(
                                primary_row["input_observation_refs"]
                                + alsi_row["input_observation_refs"]
                            )),
                            "decisions_with_current_observation": sum(
                                1 for evaluation in almi_result["evaluations"]
                                if evaluation["hypothesis_id"] == hypothesis_id
                                and evaluation["replay_mode"] == replay_mode
                                and evaluation["current_observation_eligible"]
                            ),
                            "eligible_decisions": 0,
                            "long_signals": 0,
                            "short_signals": 0,
                            "neutral_outcomes": 0,
                            "unavailable_evaluations": 0,
                            "rejection_reasons": {},
                            "session_coverage_count": 0,
                            "session_dates": [],
                            "gap_exclusions": {},
                            "unique_within_session_gap_boundaries": None,
                            "unique_missing_five_minute_slots": None,
                            "confirmation_instrument_gaps": {
                                almi_contract.instrument_id: {
                                    "boundaries": next(
                                        summary["unique_within_session_gap_boundaries"]
                                        for summary in almi_result["summaries"]
                                        if summary["replay_mode"] == replay_mode
                                        and summary["hypothesis_id"] == hypothesis_id
                                    ),
                                    "missing_slots": next(
                                        summary["unique_missing_five_minute_slots"]
                                        for summary in almi_result["summaries"]
                                        if summary["replay_mode"] == replay_mode
                                        and summary["hypothesis_id"] == hypothesis_id
                                    ),
                                },
                                alsi_contract.instrument_id: {
                                    "boundaries": next(
                                        summary["unique_within_session_gap_boundaries"]
                                        for summary in alsi_result["summaries"]
                                        if summary["replay_mode"] == replay_mode
                                        and summary["hypothesis_id"] == hypothesis_id
                                    ),
                                    "missing_slots": next(
                                        summary["unique_missing_five_minute_slots"]
                                        for summary in alsi_result["summaries"]
                                        if summary["replay_mode"] == replay_mode
                                        and summary["hypothesis_id"] == hypothesis_id
                                    ),
                                },
                            },
                            "cutoff_exclusion_occurrences": {},
                            "requirements": (
                                HYPOTHESIS_REQUIREMENTS[hypothesis_id]
                                + " ALMI decisions require a separate exact-time ALSI signal; "
                                "ALSI prices are never used as ALMI execution prices."
                            ),
                            "frozen_configuration": {
                                "opening_range_bars": config.opening_range_bars,
                                "vwap_slope_bars": config.vwap_slope_bars,
                                "impulse_lookback_bars": config.impulse_lookback_bars,
                                "atr_period": config.atr_period,
                                "impulse_atr_multiple": config.impulse_atr_multiple,
                                "minimum_vwap_slope_bps": config.minimum_vwap_slope_bps,
                            },
                            })

    _finalize_confirmation_summaries(all_summaries, all_evaluations)
    for result in results.values():
        result.pop("context_lookup", None)
        result.pop("signal_lookup", None)
        result.pop("provenance_catalog", None)
    return {
        "evaluation_version": EVALUATION_VERSION,
        "generated_at_utc": datetime.now(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z"),
        "replay_modes": {
            LATEST_RETAINED: (
                "Latest retained revisions; diagnostic only. Selected retained values "
                "are applied causally by candle event order but are not point-in-time "
                "availability evidence."
            ),
            ACQUISITION_AS_OF: (
                "At every historical decision timestamp, rerun revision selection with "
                "that timestamp as the cutoff; only recorded download/acquisition clocks."
            ),
            LEGACY_RECOVERY_AS_OF: (
                "At every historical decision timestamp, rerun selection with only the "
                "labelled legacy recovery clock; not market-time availability."
            ),
        },
        "point_in_time_claim": False,
        "research_performance_claim": False,
        "read_only": True,
        "hypothesis_ids": sorted(HYPOTHESES),
        "configuration": {
            "version": config.version,
            "opening_range_bars": config.opening_range_bars,
            "vwap_slope_bars": config.vwap_slope_bars,
            "impulse_lookback_bars": config.impulse_lookback_bars,
            "atr_period": config.atr_period,
            "impulse_atr_multiple": config.impulse_atr_multiple,
            "minimum_vwap_slope_bps": config.minimum_vwap_slope_bps,
        },
        "contracts": [
            {
                "instrument_id": contract.instrument_id,
                "contract_id": contract.contract_id,
                "expiry_date": contract.expiry_date,
                "source_id": contract.source_id,
                "decision_timestamps_utc": results[contract.contract_id][
                    "decision_timestamps_utc"
                ],
                "latest_retained_selection_count": results[contract.contract_id][
                    "latest_retained_selection_count"
                ],
                "audit": results[contract.contract_id]["audit"],
            }
            for contract in contracts
        ],
        "summaries": _finalize_base_summaries(all_summaries),
        "evaluations": all_evaluations,
        "observation_provenance": provenance_catalog,
    }


def _finalize_confirmation_summaries(summaries, evaluations):
    confirmations = [
        summary for summary in summaries
        if summary.get("variant") == "EXACT_TIME_ALSI_CONFIRMATION"
    ]
    for summary in confirmations:
        primary_summary = next(
            item for item in summaries
            if item["contract_id"] == summary["contract_id"]
            and item["hypothesis_id"] == summary["hypothesis_id"]
            and item["replay_mode"] == summary["replay_mode"]
            and not item.get("variant")
        )
        companion_summary = next(
            item for item in summaries
            if item["instrument_id"] == "ALSI-DEC26.EDM"
            and item["hypothesis_id"] == summary["hypothesis_id"]
            and item["replay_mode"] == summary["replay_mode"]
            and not item.get("variant")
        )
        rows = [
            row for row in evaluations
            if row.get("variant") == "EXACT_TIME_ALSI_CONFIRMATION"
            and row["contract_id"] == summary["contract_id"]
            and row["hypothesis_id"] == summary["hypothesis_id"]
            and row["replay_mode"] == summary["replay_mode"]
        ]
        summary["eligible_decisions"] = sum(row["signal_available"] for row in rows)
        summary["long_signals"] = sum(row["signal_side_value"] == 1 for row in rows)
        summary["short_signals"] = sum(row["signal_side_value"] == -1 for row in rows)
        summary["neutral_outcomes"] = sum(
            row["signal_available"] and row["signal_side_value"] == 0 for row in rows
        )
        summary["unavailable_evaluations"] = sum(
            not row["signal_available"] for row in rows
        )
        summary["rejection_reasons"] = dict(sorted(
            Counter(
                row["unavailable_reason"] or "UNAVAILABLE"
                for row in rows if not row["signal_available"]
            ).items()
        ))
        summary["session_dates"] = sorted({
            row["decision_timestamp_utc"][:10]
            for row in rows if row["current_observation_eligible"]
        })
        summary["session_coverage_count"] = len(summary["session_dates"])
        summary["available_observations"] = (
            primary_summary["available_observations"]
            + companion_summary["available_observations"]
        )
        summary["unique_within_session_gap_boundaries"] = (
            primary_summary["unique_within_session_gap_boundaries"]
        )
        summary["unique_missing_five_minute_slots"] = (
            primary_summary["unique_missing_five_minute_slots"]
        )
        combined_exclusions = Counter(primary_summary["cutoff_exclusion_occurrences"])
        combined_exclusions.update(companion_summary["cutoff_exclusion_occurrences"])
        summary["cutoff_exclusion_occurrences"] = dict(sorted(combined_exclusions.items()))
        summary["gap_exclusions"] = dict(sorted(
            Counter(
                row["unavailable_reason"]
                for row in rows
                if row["unavailable_reason"] in {
                    "SESSION_PREFIX_HAS_GAP", "IMPULSE_WINDOW_HAS_GAP",
                    "SESSION_PREFIX_INCOMPLETE",
                }
            ).items()
        ))


def _finalize_base_summaries(summaries):
    normalized = []
    for summary in summaries:
        value = dict(summary)
        for key in ("available_observations", "session_dates"):
            if isinstance(value.get(key), set):
                value[key] = sorted(value[key]) if key == "session_dates" else len(value[key])
        normalized.append(value)
    return sorted(normalized, key=lambda item: (
        item["instrument_id"],
        item["replay_mode"],
        item["hypothesis_id"],
        item.get("variant", ""),
    ))
