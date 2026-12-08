"""Deterministic, explicitly synthetic fixture for the Project B UI journey."""
from datetime import datetime, timedelta
from hashlib import sha256
import json
from zoneinfo import ZoneInfo

from intraday_data import IntradayBar, SourcePolicy
from intraday_instruments import DataGrade
from intraday_sessions import SessionWindow, aggregate
from project_b_costs import provisional_ost_schedule, transition_cost
from project_b_hypotheses import (
    HypothesisConfig,
    apply_alsi_confirmation,
    evaluate_hypothesis,
)

FIXTURE_VERSION = "project-b-synthetic-journey-v1"
FIXTURE_DATE = "2026-12-02"
SAST = ZoneInfo("Africa/Johannesburg")
INSTRUMENTS = {"ALMI_FIXTURE", "ALSI_FIXTURE"}
HYPOTHESIS_NAMES = {
    "opening_range_breakout": "Opening-range breakout",
    "vwap_trend_continuation": "VWAP trend continuation",
    "impulse_long": "Impulse long",
    "impulse_short": "Impulse short",
}


def _fixture(instrument_id):
    if instrument_id not in INSTRUMENTS:
        raise ValueError("Choose ALMI or ALSI synthetic fixture identity.")
    session_id = "SYNTHETIC-JSE-2026-12-02"
    start = datetime(2026, 12, 2, 9, 0, tzinfo=SAST)
    session = SessionWindow(
        session_id,
        FIXTURE_DATE,
        start,
        start + timedelta(hours=8),
        "SYNTHETIC-JSE-CASH-HOURS-FIXTURE-V1",
    )
    source = SourcePolicy(
        source_id="PROJECT_B_MADE_UP_REPLAY_FIXTURE_V1",
        authority_tier=4,
        access_mode="manual_research",
        data_grade=DataGrade.SYNTHETIC,
        max_age_seconds=86400,
        availability_basis="historical_publication",
        status="SYNTHETIC_ONLY_NOT_MARKET_DATA",
    )
    prices = [
        (1000, 1001, 999, 1000),
        (1000, 1002, 999, 1000),
        (1000, 1002, 999, 1000),
    ]
    prices.extend((1000, 1001, 999, 1000) for _ in range(16))
    prices.extend([
        (1000, 1005, 999, 1004),
        (1004, 1006, 1003.5, 1005.5),
        (1005.5, 1008.5, 1005, 1007.5),
        (1007.5, 1012, 1007, 1011.5),
    ])
    bars = []
    for index, (open_price, high, low, close) in enumerate(prices):
        interval_start = start + timedelta(minutes=5 * index)
        event_time = interval_start + timedelta(minutes=5)
        # Every value is invented solely to make the research UI reproducible.
        vwap = 999.2 + (0.02 * index)
        bars.append(IntradayBar(
            instrument_id=instrument_id,
            interval_start=interval_start,
            event_time=event_time,
            available_time=event_time,
            decision_time=event_time,
            ingestion_timestamp=event_time,
            session_id=session_id,
            session_date=FIXTURE_DATE,
            timeframe="5m",
            source=source,
            open=float(open_price),
            high=float(high),
            low=float(low),
            close=float(close),
            volume=1000.0,
            vwap=float(vwap),
            currency="ZAR",
            market_state="OPEN",
        ))
    return session, tuple(bars)


def _signal_dict(signal):
    return {
        "hypothesis_id": signal.hypothesis_id,
        "instrument_id": signal.instrument_id,
        "session_id": signal.session_id,
        "session_date": signal.session_date,
        "event_time": signal.event_time.isoformat(),
        "decision_time": signal.decision_time.isoformat(),
        "side": "LONG" if signal.side == 1 else "SHORT" if signal.side == -1 else "NO_SIGNAL",
        "side_value": signal.side,
        "available": signal.available,
        "reason": signal.reason,
        "values": signal.values,
        "input_record_ids": list(signal.input_record_ids),
        "version": signal.version,
    }


def _bar_dict(bar):
    return {
        "instrument_id": bar.instrument_id,
        "interval_start": bar.interval_start.isoformat(),
        "event_time": bar.event_time.isoformat(),
        "available_time": bar.available_time.isoformat(),
        "decision_time": bar.decision_time.isoformat(),
        "ingestion_timestamp": bar.ingestion_timestamp.isoformat(),
        "session_id": bar.session_id,
        "session_date": bar.session_date,
        "timeframe": bar.timeframe,
        "open": bar.open,
        "high": bar.high,
        "low": bar.low,
        "close": bar.close,
        "volume": bar.volume,
        "vwap": bar.vwap,
        "currency": bar.currency,
        "data_grade": bar.data_grade.value,
        "source_id": bar.source.source_id,
        "record_id": bar.record_id,
    }


def _lifecycle(bars, signal_index, side):
    later = bars[signal_index + 1:]
    if side == 0 or not later:
        return None
    first = later[0]
    # A completed-bar signal cannot know the next bar's eventual open/close
    # at the instant the signal is emitted. Fill at the next bar's completed
    # close so this deterministic bar replay cannot look ahead into its OHLC.
    entry = float(first.close)
    stop = entry - (3.0 * side)
    initial_stop = stop
    target = entry + (5.0 * side)
    trail_distance = 2.0
    peak = entry
    trail_active = False
    events = [{
        "time": first.available_time.isoformat(),
        "event": "SIMULATED_ENTRY",
        "price": entry,
        "detail": "Next synthetic bar close after availability; conservative replay fill, one fixture unit only.",
        "bar_record_id": first.record_id,
        "fill_basis": "NEXT_BAR_CLOSE_AFTER_COMPLETION",
    }]
    exit_price = None
    exit_reason = None
    # The entry bar is already complete when this close fill is possible. Do
    # not use that bar's earlier high/low to trigger exits after its close.
    for bar in later[1:]:
        # Stop first if both levels are crossed inside one bar.
        stop_hit = bar.low <= stop if side > 0 else bar.high >= stop
        target_hit = bar.high >= target if side > 0 else bar.low <= target
        if stop_hit:
            exit_price, exit_reason = stop, "TRAILING_STOP" if trail_active else "INITIAL_STOP"
        elif target_hit:
            exit_price, exit_reason = target, "PROFIT_TARGET"
        if exit_price is not None:
            events.append({
                "time": bar.event_time.isoformat(),
                "event": exit_reason,
                "price": exit_price,
                "detail": "Synthetic bar-level simulation; no broker fill or costs are implied.",
            })
            break

        favorable = bar.high if side > 0 else bar.low
        peak = max(peak, favorable) if side > 0 else min(peak, favorable)
        activation_price = entry + (2.0 * side)
        activated = favorable >= activation_price if side > 0 else favorable <= activation_price
        if activated:
            candidate = peak - trail_distance if side > 0 else peak + trail_distance
            new_stop = max(stop, candidate) if side > 0 else min(stop, candidate)
            if new_stop > stop if side > 0 else new_stop < stop:
                stop = new_stop
                trail_active = True
                events.append({
                    "time": bar.event_time.isoformat(),
                    "event": "TRAILING_STOP_UPDATED",
                    "price": stop,
                    "detail": "Stop changes only after the completed synthetic bar.",
                })
    digest = sha256(json.dumps([
        FIXTURE_VERSION, bars[signal_index].record_id, first.record_id,
        "NEXT_BAR_CLOSE_AFTER_COMPLETION", entry, initial_stop, target,
        exit_price, exit_reason,
    ], separators=(",", ":")).encode()).hexdigest()
    return {
        "trade_id": digest,
        "side": "LONG" if side > 0 else "SHORT",
        "quantity": 1,
        "entry": entry,
        "entry_time": first.available_time.isoformat(),
        "entry_bar_record_id": first.record_id,
        "fill_basis": "NEXT_BAR_CLOSE_AFTER_COMPLETION",
        "initial_stop": initial_stop,
        "final_stop": stop,
        "target": target,
        "exit": exit_price,
        "exit_reason": exit_reason,
        "point_risk_per_fixture_unit": abs(entry - initial_stop),
        "monetary_risk": None,
        "events": events,
        "status": "CLOSED" if exit_price is not None else "OPEN_IN_SYNTHETIC_REPLAY",
    }


def build_replay_packet(*, instrument_id, timeframe, hypothesis_id,
                        confirm_alsi=False, opening_range_bars=3):
    """Create a read-only fixture packet and run the existing causal signal engine."""
    if instrument_id == "ALSI2026M_SAMPLE":
        if confirm_alsi:
            raise ValueError("An ALSI historical sample cannot confirm itself as an ALMI signal.")
        from project_b_external_replay import build_portara_sample_packet
        return build_portara_sample_packet(
            timeframe=timeframe,
            hypothesis_id=hypothesis_id,
            opening_range_bars=opening_range_bars,
        )
    if timeframe not in {"5m", "15m", "30m"}:
        raise ValueError("Supported display intervals are 5m, 15m and 30m.")
    if hypothesis_id not in HYPOTHESIS_NAMES:
        raise ValueError("Choose one of the four Project B candidate hypotheses.")
    session, bars = _fixture(instrument_id)
    signal_index = 19
    if isinstance(opening_range_bars, bool) or not 1 <= int(opening_range_bars) <= 10:
        raise ValueError("Opening-range length must be between 1 and 10 completed bars.")
    config = HypothesisConfig(opening_range_bars=int(opening_range_bars))
    signal = evaluate_hypothesis(
        hypothesis_id,
        instrument_id,
        bars[:signal_index + 1],
        bars[signal_index].decision_time,
        session,
        config,
    )
    confirmation = None
    if confirm_alsi and instrument_id == "ALMI_FIXTURE":
        alsi_session, alsi_bars = _fixture("ALSI_FIXTURE")
        alsi = evaluate_hypothesis(
            hypothesis_id,
            "ALSI_FIXTURE",
            alsi_bars[:signal_index + 1],
            alsi_bars[signal_index].decision_time,
            alsi_session,
            config,
        )
        signal = apply_alsi_confirmation(signal, alsi)
        confirmation = _signal_dict(alsi)

    frame = aggregate(bars, (session,), timeframe, bars[-1].decision_time)
    lifecycle = _lifecycle(bars, signal_index, signal.side)
    costs = None
    if lifecycle:
        schedule = provisional_ost_schedule(instrument_id)
        entry_cost = transition_cost(schedule, 0, 1, lifecycle["entry"])
        exit_cost = transition_cost(schedule, 1, 0, lifecycle["exit"] or lifecycle["entry"])
        missing = list(dict.fromkeys((*entry_cost.missing_components,
                                      *exit_cost.missing_components)))
        costs = {
            "status": "PARTIAL" if missing else "PROVISIONAL",
            "known_brokerage_subtotal": entry_cost.known_subtotal + exit_cost.known_subtotal,
            "currency": schedule.currency,
            "per_contract_per_leg": schedule.broker_fee_per_contract,
            "schedule_id": schedule.schedule_id,
            "missing_components": missing,
            "assumptions": list(schedule.assumptions),
        }

    replay_identity = {
        "fixture_version": FIXTURE_VERSION,
        "instrument_id": instrument_id,
        "timeframe": timeframe,
        "hypothesis_id": hypothesis_id,
        "confirm_alsi": bool(confirm_alsi),
        "opening_range_bars": int(opening_range_bars),
    }
    replay_id = sha256(json.dumps(replay_identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {
        "replay_id": replay_id,
        "fixture": {
            "id": FIXTURE_VERSION,
            "title": "Made-up Project B journey fixture",
            "data_state": "SYNTHETIC_REPLAY_ONLY",
            "instrument_id": instrument_id,
            "session_date": FIXTURE_DATE,
            "source_id": "PROJECT_B_MADE_UP_REPLAY_FIXTURE_V1",
            "data_grade": DataGrade.SYNTHETIC.value,
            "currency": "ZAR (display metadata only)",
            "session_version": session.calendar_version,
            "bars_5m": [_bar_dict(bar) for bar in bars],
            "signal_bar_index": signal_index,
            "display_timeframe": timeframe,
            "display_bars": [_bar_dict(bar) for bar in frame.bars],
            "aggregate_warnings": list(frame.warnings),
        },
        "hypothesis": {
            "id": hypothesis_id,
            "name": HYPOTHESIS_NAMES[hypothesis_id],
            "version": config.version,
            "config": {
                "opening_range_bars": config.opening_range_bars,
                "vwap_slope_bars": config.vwap_slope_bars,
                "impulse_lookback_bars": config.impulse_lookback_bars,
                "atr_period": config.atr_period,
                "impulse_atr_multiple": config.impulse_atr_multiple,
                "minimum_vwap_slope_bps": config.minimum_vwap_slope_bps,
            },
            "signal": _signal_dict(signal),
            "alsi_confirmation": confirmation,
        },
        "instrument_terms": {
            "contract_id": None,
            "expiry": None,
            "tick_size": None,
            "contract_multiplier": None,
            "initial_margin": None,
            "data_entitlement": "UNVERIFIED",
            "execution_ready": False,
        },
        "costs": costs,
        "lifecycle": lifecycle,
    }
