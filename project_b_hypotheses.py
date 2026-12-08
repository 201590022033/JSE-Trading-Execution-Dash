"""Provisional, causal Project B hypothesis signals; research only."""
from dataclasses import dataclass, replace
from datetime import datetime, timezone
import math

from intraday_data import as_of, canonical_bars, utc
from intraday_sessions import SessionWindow, validate_bar_session

VERSION = 'project-b-hypotheses-v1'
_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
HYPOTHESES = frozenset({
    'opening_range_breakout',
    'vwap_trend_continuation',
    'impulse_long',
    'impulse_short',
})


@dataclass(frozen=True)
class HypothesisConfig:
    """Initial research assumptions, not tuned or approved for execution."""

    opening_range_bars: int = 3
    vwap_slope_bars: int = 3
    impulse_lookback_bars: int = 3
    atr_period: int = 14
    impulse_atr_multiple: float = 1.0
    minimum_vwap_slope_bps: float = 0.0
    version: str = 'project-b-hypothesis-config-v1'

    def __post_init__(self):
        if any(isinstance(x, bool) or not isinstance(x, int) or x <= 0 for x in (
            self.opening_range_bars, self.vwap_slope_bars,
            self.impulse_lookback_bars, self.atr_period,
        )):
            raise ValueError('Hypothesis bar parameters must be positive integers')
        for name in ('impulse_atr_multiple', 'minimum_vwap_slope_bps'):
            value = getattr(self, name)
            if isinstance(value, bool) or not math.isfinite(value) or value < 0:
                raise ValueError(f'{name} must be finite and nonnegative')
        if self.impulse_atr_multiple <= 0:
            raise ValueError('impulse_atr_multiple must be positive')


@dataclass(frozen=True)
class HypothesisSignal:
    hypothesis_id: str
    instrument_id: str
    session_id: str
    session_date: str
    event_time: datetime
    decision_time: datetime
    side: int
    available: bool
    reason: str | None
    values: dict
    input_record_ids: tuple[str, ...]
    version: str = VERSION

    def __post_init__(self):
        object.__setattr__(self, 'event_time', utc(self.event_time))
        object.__setattr__(self, 'decision_time', utc(self.decision_time))
        if self.hypothesis_id not in HYPOTHESES:
            raise ValueError('Unknown Project B hypothesis')
        if self.side not in (-1, 0, 1):
            raise ValueError('Signal side must be -1, 0 or 1')
        if self.available and self.reason is not None:
            raise ValueError('Available signals cannot carry an unavailable reason')
        if not self.available and (self.side != 0 or not self.reason):
            raise ValueError('Unavailable signals need neutral side and a reason')


def _result(hypothesis_id, instrument_id, session, bar, side=0, values=None,
            input_bars=(), reason=None, available=True):
    return HypothesisSignal(
        hypothesis_id=hypothesis_id,
        instrument_id=instrument_id,
        session_id=session.session_id if session else '',
        session_date=session.session_date if session else '',
        event_time=bar.event_time if bar else _EPOCH,
        decision_time=bar.decision_time if bar else _EPOCH,
        side=side if available else 0,
        available=available,
        reason=reason if not available else None,
        values=values or {},
        input_record_ids=tuple(b.record_id for b in input_bars),
    )


def _unavailable(hypothesis_id, instrument_id, session, bar, reason, input_bars=()):
    return _result(hypothesis_id, instrument_id, session, bar, input_bars=input_bars,
                   reason=reason, available=False)


def _known_session_bars(hypothesis_id, instrument_id, bars, decision_time, session):
    cutoff = utc(decision_time)
    # Canonicalize only the selected instrument/session. A duplicate or bad
    # record from an unrelated feed must not suppress this independent result.
    try:
        candidates = tuple(b for b in bars if b.instrument_id == instrument_id and
                           b.timeframe == '5m' and b.session_id == session.session_id)
        known = as_of(candidates, cutoff, instrument_id=instrument_id, timeframe='5m')
    except (AttributeError, TypeError, ValueError):
        return None, None, 'INVALID_OR_DUPLICATE_INPUT'
    selected = tuple(b for b in known if b.session_id == session.session_id)
    if not selected:
        return None, None, 'NO_AVAILABLE_5M_BARS'
    latest = selected[-1]
    if latest.decision_time != cutoff:
        return None, latest, 'DECISION_TIME_NOT_ALIGNED_TO_LATEST_BAR'
    if not session.open_time <= cutoff < session.close_time:
        return None, latest, 'SESSION_NOT_OPEN'
    if latest.session_date != session.session_date:
        return None, latest, 'SESSION_DATE_MISMATCH'
    if latest.stale or latest.market_state != 'OPEN':
        return None, latest, 'STALE_HALTED_OR_UNKNOWN_BAR'
    try:
        for bar in selected:
            validate_bar_session(bar, session)
    except ValueError:
        return None, latest, 'BAR_OUTSIDE_SESSION'
    return selected, latest, None


def _window_issue(window, *, gap_reason='IMPULSE_WINDOW_HAS_GAP'):
    if not window:
        return 'NO_AVAILABLE_5M_BARS'
    if any(b.stale or b.market_state != 'OPEN' for b in window):
        return 'STALE_HALTED_OR_UNKNOWN_BAR'
    if len({b.source for b in window}) != 1 or len({b.currency for b in window}) != 1:
        return 'MIXED_SOURCE_OR_CURRENCY'
    if any(a.event_time != b.interval_start for a, b in zip(window, window[1:])):
        return gap_reason
    return None


def _session_vwap(bars):
    if any(b.volume is None for b in bars):
        return None
    total = sum(b.volume for b in bars)
    if total <= 0:
        return None
    if any(b.volume > 0 and b.vwap is None for b in bars):
        return None
    return sum((b.vwap or 0.0) * b.volume for b in bars) / total


def _true_range(bar, previous_close):
    if bar.high is None or bar.low is None:
        return None
    if previous_close is None:
        return bar.high - bar.low
    return max(bar.high - bar.low, abs(bar.high - previous_close),
               abs(bar.low - previous_close))


def _atr_before_current(bars, period):
    if len(bars) < period + 1:
        return None
    start = len(bars) - period - 1
    ranges = []
    for index in range(start, len(bars) - 1):
        previous_close = bars[index - 1].close if index else None
        value = _true_range(bars[index], previous_close)
        if value is None:
            return None
        ranges.append(value)
    return sum(ranges) / len(ranges) if ranges else None


def evaluate_hypothesis(hypothesis_id, instrument_id, bars, decision_time,
                        session: SessionWindow, config=HypothesisConfig()):
    """Evaluate one candidate using only complete, available bars in one session.

    A returned side is a research signal at the completed bar close. It is not
    an order or a fill. The existing evaluator supplies any later paper entry.
    """
    if hypothesis_id not in HYPOTHESES:
        raise ValueError('Unknown Project B hypothesis')
    if not instrument_id or not isinstance(session, SessionWindow):
        raise ValueError('Instrument and explicit versioned session required')
    selected, current, issue = _known_session_bars(
        hypothesis_id, instrument_id, bars, decision_time, session)
    if issue:
        return _unavailable(hypothesis_id, instrument_id, session, current, issue,
                            selected or ())
    if any(b.close is None for b in selected):
        return _unavailable(hypothesis_id, instrument_id, session, current,
                            'MISSING_CLOSE', selected)

    side = 0
    values = {}
    if hypothesis_id == 'opening_range_breakout':
        if selected[0].interval_start != session.open_time:
            return _unavailable(hypothesis_id, instrument_id, session, current,
                                'SESSION_PREFIX_INCOMPLETE', selected)
        issue = _window_issue(selected, gap_reason='SESSION_PREFIX_HAS_GAP')
        if issue:
            return _unavailable(hypothesis_id, instrument_id, session, current,
                                issue, selected)
        width = config.opening_range_bars
        if len(selected) < width:
            return _unavailable(hypothesis_id, instrument_id, session, current,
                                'OPENING_RANGE_INCOMPLETE', selected)
        opening = selected[:width]
        if any(b.high is None or b.low is None for b in opening):
            return _unavailable(hypothesis_id, instrument_id, session, current,
                                'OPENING_RANGE_MISSING_OHLC', opening)
        high = max(b.high for b in opening)
        low = min(b.low for b in opening)
        values.update(opening_range_high=high, opening_range_low=low)
        if len(selected) > width:
            previous = selected[-2]
            values['previous_close'] = previous.close
            values['close'] = current.close
            if previous.close <= high and current.close > high:
                side = 1
            elif previous.close >= low and current.close < low:
                side = -1
        inputs = (*opening, *selected[max(width, len(selected) - 2):])

    elif hypothesis_id == 'vwap_trend_continuation':
        if selected[0].interval_start != session.open_time:
            return _unavailable(hypothesis_id, instrument_id, session, current,
                                'SESSION_PREFIX_INCOMPLETE', selected)
        issue = _window_issue(selected, gap_reason='SESSION_PREFIX_HAS_GAP')
        if issue:
            return _unavailable(hypothesis_id, instrument_id, session, current,
                                issue, selected)
        slope_bars = config.vwap_slope_bars
        if len(selected) < slope_bars + 1:
            return _unavailable(hypothesis_id, instrument_id, session, current,
                                'VWAP_SLOPE_WARMUP', selected)
        current_vwap = _session_vwap(selected)
        prior_vwap = _session_vwap(selected[:-1])
        reference_vwap = _session_vwap(selected[:-slope_bars])
        if any(value is None for value in (current_vwap, prior_vwap, reference_vwap)):
            return _unavailable(hypothesis_id, instrument_id, session, current,
                                'SOURCE_VWAP_OR_VOLUME_UNAVAILABLE', selected)
        previous = selected[-2]
        slope_bps = (current_vwap / reference_vwap - 1.0) * 10000 if reference_vwap else 0.0
        minimum = config.minimum_vwap_slope_bps
        values.update(session_vwap=current_vwap, prior_session_vwap=prior_vwap,
                      slope_reference_vwap=reference_vwap, slope_bps=slope_bps,
                      previous_close=previous.close, close=current.close)
        if previous.close > prior_vwap and current.close > current_vwap and slope_bps > minimum:
            side = 1
        elif previous.close < prior_vwap and current.close < current_vwap and slope_bps < -minimum:
            side = -1
        inputs = selected

    else:
        lookback = config.impulse_lookback_bars
        required_window = max(config.atr_period + 2, lookback + 1)
        if len(selected) < required_window:
            return _unavailable(hypothesis_id, instrument_id, session, current,
                                'IMPULSE_WARMUP', selected)
        window = tuple(selected[-required_window:])
        issue = _window_issue(window)
        if issue:
            return _unavailable(hypothesis_id, instrument_id, session, current,
                                issue, window)
        atr = _atr_before_current(window, config.atr_period)
        if atr is None or atr <= 0:
            return _unavailable(hypothesis_id, instrument_id, session, current,
                                'PRIOR_ATR_UNAVAILABLE', window)
        reference = window[-lookback - 1]
        move = current.close - reference.close
        threshold = atr * config.impulse_atr_multiple
        values.update(reference_close=reference.close, close=current.close,
                      move=move, prior_atr=atr, threshold=threshold)
        if hypothesis_id == 'impulse_long' and move >= threshold:
            side = 1
        elif hypothesis_id == 'impulse_short' and move <= -threshold:
            side = -1
        inputs = window

    return _result(hypothesis_id, instrument_id, session, current, side,
                   values, inputs)


def apply_alsi_confirmation(
    primary: HypothesisSignal,
    alsi: HypothesisSignal | None,
    *,
    expected_primary_instrument_id: str | None = None,
    expected_alsi_instrument_id: str | None = None,
):
    """Return the ALSI-confirmed variant; require an exact same-time signal."""
    if not primary.available or primary.side == 0:
        return primary
    if alsi is None or not alsi.available:
        reason = 'ALSI_CONFIRMATION_UNAVAILABLE'
        ids = primary.input_record_ids
    elif (
          (expected_primary_instrument_id is not None
           and primary.instrument_id != expected_primary_instrument_id) or
          (expected_alsi_instrument_id is not None
           and alsi.instrument_id != expected_alsi_instrument_id) or
          (expected_primary_instrument_id is None
           and expected_alsi_instrument_id is None
           and (not primary.instrument_id.startswith("ALMI_") or
                alsi.instrument_id != "ALSI_" + primary.instrument_id[5:])) or
          alsi.instrument_id == primary.instrument_id or
          alsi.session_id != primary.session_id or
          alsi.hypothesis_id != primary.hypothesis_id or
          alsi.event_time != primary.event_time or
          alsi.decision_time != primary.decision_time or
          alsi.session_date != primary.session_date):
        reason = 'ALSI_CONFIRMATION_NOT_TIME_ALIGNED'
        ids = primary.input_record_ids + alsi.input_record_ids
    elif alsi.side != primary.side:
        return replace(primary, side=0, reason=None,
                       values={**primary.values, 'alsi_confirmed': False,
                               'alsi_side': alsi.side},
                       input_record_ids=primary.input_record_ids + alsi.input_record_ids)
    else:
        return replace(primary, values={**primary.values, 'alsi_confirmed': True,
                                        'alsi_side': alsi.side},
                       input_record_ids=primary.input_record_ids + alsi.input_record_ids)
    return replace(primary, side=0, available=False, reason=reason,
                   values={**primary.values, 'alsi_confirmed': None},
                   input_record_ids=ids)
