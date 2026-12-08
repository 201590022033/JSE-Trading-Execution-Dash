import unittest
from dataclasses import replace
from datetime import timedelta

from intraday_sessions import SessionWindow
from project_b_hypotheses import (
    HypothesisConfig,
    apply_alsi_confirmation,
    evaluate_hypothesis,
)
from test_hr11_data import T, bar


SESSION = SessionWindow('s1', '2026-01-05', T, T + timedelta(hours=8), 'fixture-v1')


def futures_bars(count, instrument_id='ALMI_DEC26', *, closes=None, vwaps=None, volume=1000):
    result = []
    for i in range(count):
        item = bar(i, instrument_id=instrument_id, currency='ZAR',
                   volume=volume, vwap=None if vwaps is None else vwaps[i])
        if closes is not None:
            close = closes[i]
            item = replace(item, open=close, close=close,
                           high=close + 1, low=close - 1)
        result.append(item)
    return result


class ProjectBHypothesisTests(unittest.TestCase):
    def test_opening_range_only_signals_on_close_cross_after_range(self):
        bars = futures_bars(5)
        config = HypothesisConfig(opening_range_bars=3)
        at_range_end = evaluate_hypothesis('opening_range_breakout', 'ALMI_DEC26', bars[:3],
                                           bars[2].decision_time, SESSION, config)
        self.assertTrue(at_range_end.available)
        self.assertEqual(at_range_end.side, 0)
        breakout = evaluate_hypothesis('opening_range_breakout', 'ALMI_DEC26', bars,
                                       bars[-1].decision_time, SESSION, config)
        self.assertEqual(breakout.side, 1)
        self.assertEqual(breakout.values['opening_range_high'], 103)

    def test_opening_range_short_cross(self):
        bars = futures_bars(4, closes=[100, 101, 102, 98])
        result = evaluate_hypothesis('opening_range_breakout', 'ALMI_DEC26', bars,
                                     bars[-1].decision_time, SESSION)
        self.assertEqual(result.side, -1)

    def test_vwap_continuation_requires_observed_vwap_and_volume(self):
        bars = futures_bars(5, vwaps=[100, 100, 101, 102, 103])
        result = evaluate_hypothesis('vwap_trend_continuation', 'ALMI_DEC26', bars,
                                     bars[-1].decision_time, SESSION)
        self.assertTrue(result.available)
        self.assertEqual(result.side, 1)
        missing = [*bars[:-1], replace(bars[-1], vwap=None)]
        unavailable = evaluate_hypothesis('vwap_trend_continuation', 'ALMI_DEC26', missing,
                                          missing[-1].decision_time, SESSION)
        self.assertFalse(unavailable.available)
        self.assertEqual(unavailable.reason, 'SOURCE_VWAP_OR_VOLUME_UNAVAILABLE')

    def test_impulse_uses_prior_atr_and_supports_both_directions(self):
        closes = [100] * 15 + [103]
        long_bars = futures_bars(len(closes), closes=closes)
        long = evaluate_hypothesis('impulse_long', 'ALMI_DEC26', long_bars,
                                   long_bars[-1].decision_time, SESSION)
        self.assertEqual(long.side, 1)
        self.assertGreater(long.values['prior_atr'], 0)
        short_bars = futures_bars(len(closes), closes=[100] * 15 + [97])
        short = evaluate_hypothesis('impulse_short', 'ALMI_DEC26', short_bars,
                                    short_bars[-1].decision_time, SESSION)
        self.assertEqual(short.side, -1)

    def test_future_mutation_does_not_change_signal(self):
        bars = futures_bars(6)
        cutoff = bars[4].decision_time
        base = evaluate_hypothesis('opening_range_breakout', 'ALMI_DEC26', bars[:5],
                                   cutoff, SESSION)
        future = replace(bars[5], close=10000, high=10001, low=9999,
                         open=10000)
        mutated = evaluate_hypothesis('opening_range_breakout', 'ALMI_DEC26',
                                      [*bars[:5], future], cutoff, SESSION)
        self.assertEqual(base, mutated)

    def test_session_gap_and_misaligned_cutoff_fail_closed(self):
        bars = futures_bars(5)
        gap = [*bars[:2], *bars[3:]]
        result = evaluate_hypothesis('opening_range_breakout', 'ALMI_DEC26', gap,
                                     gap[-1].decision_time, SESSION)
        self.assertFalse(result.available)
        self.assertEqual(result.reason, 'SESSION_PREFIX_HAS_GAP')
        stale_cutoff = evaluate_hypothesis('opening_range_breakout', 'ALMI_DEC26', bars,
                                           bars[-1].decision_time + timedelta(minutes=5), SESSION)
        self.assertEqual(stale_cutoff.reason, 'DECISION_TIME_NOT_ALIGNED_TO_LATEST_BAR')

    def test_unrelated_duplicate_instrument_does_not_suppress_selected_signal(self):
        selected = futures_bars(5, 'ALMI_DEC26')
        unrelated = futures_bars(5, 'OTHER_FEED')
        result = evaluate_hypothesis(
            'opening_range_breakout', 'ALMI_DEC26',
            [*selected, *unrelated, unrelated[0]], selected[-1].decision_time, SESSION)
        self.assertTrue(result.available)
        self.assertEqual(result.side, 1)

    def test_impulse_uses_its_complete_trailing_window_not_full_session_prefix(self):
        bars = futures_bars(25)
        earlier_gap = [bar for index, bar in enumerate(bars) if index != 1]
        available = evaluate_hypothesis(
            'impulse_long', 'ALMI_DEC26', earlier_gap,
            earlier_gap[-1].decision_time, SESSION)
        self.assertTrue(available.available)

        recent_gap = [bar for index, bar in enumerate(bars) if index != 18]
        unavailable = evaluate_hypothesis(
            'impulse_long', 'ALMI_DEC26', recent_gap,
            recent_gap[-1].decision_time, SESSION)
        self.assertFalse(unavailable.available)
        self.assertEqual(unavailable.reason, 'IMPULSE_WINDOW_HAS_GAP')

    def test_alsi_confirmation_requires_same_time_and_direction(self):
        almi = futures_bars(5, 'ALMI_DEC26')
        alsi = futures_bars(5, 'ALSI_DEC26')
        primary = evaluate_hypothesis('opening_range_breakout', 'ALMI_DEC26', almi,
                                      almi[-1].decision_time, SESSION)
        companion = evaluate_hypothesis('opening_range_breakout', 'ALSI_DEC26', alsi,
                                        alsi[-1].decision_time, SESSION)
        confirmed = apply_alsi_confirmation(primary, companion)
        self.assertEqual(confirmed.side, 1)
        self.assertTrue(confirmed.values['alsi_confirmed'])
        mismatch = apply_alsi_confirmation(primary, replace(companion, side=-1))
        self.assertEqual(mismatch.side, 0)
        self.assertFalse(mismatch.values['alsi_confirmed'])
        late = apply_alsi_confirmation(primary, replace(companion,
            event_time=companion.event_time + timedelta(minutes=5)))
        self.assertFalse(late.available)
        self.assertEqual(late.reason, 'ALSI_CONFIRMATION_NOT_TIME_ALIGNED')

    def test_config_rejects_invalid_parameters(self):
        with self.assertRaises(ValueError):
            HypothesisConfig(opening_range_bars=0)
        with self.assertRaises(ValueError):
            HypothesisConfig(impulse_atr_multiple=float('nan'))


if __name__ == '__main__':
    unittest.main()
