import unittest
from datetime import date, datetime, timezone
from application.daily_report.report import build, render
from application.daily_report.weekly import summarize


class WeeklyTests(unittest.TestCase):
    def test_missing_snapshots_are_not_zero_and_digest_bounded(self):
        row = {'session': '2026-11-23', 'generated_at': '2026-11-24T08:00:00+02:00',
               'scorecard': [{'tier': 'FULL', 'outcome': 'RAN'}],
               'cards': [{'instrument': 'VOD', 'in_top5': True}], 'warnings': []}
        result = summarize([row], date(2026, 11, 30))
        self.assertEqual(result['tiers'], {'FULL': 1})
        self.assertEqual(len(result['missing_sessions']), 4)
        self.assertIsNone(result['stayed_all_week'])
        self.assertLessEqual(len(result['digest']), 1500)

    def test_holiday_does_not_count_as_missing(self):
        result = summarize([], date(2026, 12, 21))
        self.assertNotIn('2026-12-16', result['missing_sessions'])
        self.assertEqual(len(result['missing_sessions']), 4)

    def test_holiday_snapshot_does_not_mask_a_missing_trading_day(self):
        snapshots = [{'session': f'2026-12-{day}', 'generated_at': f'2026-12-{day}T18:00:00+02:00',
                      'source_states': {'watches': 'AVAILABLE'},
                      'cards': [{'instrument': 'VOD', 'in_top5': True}], 'warnings': []}
                     for day in (14, 15, 16, 17)]
        result = summarize(snapshots, date(2026, 12, 21))
        self.assertIn('2026-12-18', result['missing_sessions'])
        self.assertIsNone(result['stayed_all_week'])
        self.assertIsNone(result['turnover_all_week'])

    def test_completed_week_uses_snapshots_and_conservative_ambiguity(self):
        snapshots = []
        for day in range(23, 28):
            snapshots.append({'session': f'2026-11-{day}', 'generated_at': f'2026-11-{day}T18:00:00+02:00',
                              'monitor_available': True, 'source_states': {'watches': 'AVAILABLE', 'calendar': 'AVAILABLE'},
                              'scorecard': [{'tier': 'FULL', 'outcome': 'AMBIGUOUS'}] if day == 27 else [],
                              'cards': [{'instrument': 'VOD', 'in_top5': True}], 'warnings': [],
                              'trades': [], 'trade_gap': None,
                              'events_upcoming': [{'event_date': '2026-12-01', 'title': 'Meeting', 'state': 'CONFIRMED'}]})
        result = summarize(snapshots, date(2026, 11, 30))
        self.assertEqual(result['outcomes']['STOPPED'], 1)
        self.assertEqual(result['ambiguous_in_stopped'], 1)
        self.assertEqual(result['stayed_all_week'], ['VOD'])
        self.assertEqual(result['trade_summary']['closed'], 0)
        self.assertIsNone(result['trade_summary']['net_pnl'])
        self.assertIn('0 closed; no completed trade result this week', result['digest'])
        self.assertEqual(result['events_week_ahead'][0]['title'], 'Meeting')
        self.assertFalse(result['alert_coverage_complete'])

    def test_weekly_trade_totals_do_not_mix_currencies(self):
        snapshots = []
        for day in range(23, 28):
            trades = []
            if day == 27:
                trades = [
                    {'report_trade_id': 'one', 'closed_at': '2026-11-27T10:00:00+02:00',
                     'net_pnl': 10, 'account_currency': 'ZAR', 'r_multiple': 1},
                    {'report_trade_id': 'two', 'closed_at': '2026-11-27T11:00:00+02:00',
                     'net_pnl': 2, 'account_currency': 'USD', 'r_multiple': .5},
                ]
            snapshots.append({'session': f'2026-11-{day}', 'generated_at': f'2026-11-{day}T18:00:00+02:00',
                              'source_states': {'watches': 'AVAILABLE'}, 'cards': [], 'warnings': [],
                              'scorecard': [], 'trades': trades, 'trade_gap': None})
        result = summarize(snapshots, date(2026, 11, 30))
        self.assertEqual(result['trade_summary']['closed'], 2)
        self.assertIsNone(result['trade_summary']['currency'])
        self.assertIsNone(result['trade_summary']['net_pnl'])
        self.assertIn('mixed/unknown currency', result['digest'])

    def test_weekly_turnover_includes_temporary_entries_and_opening_transition(self):
        snapshots = [{'session': '2026-11-20', 'generated_at': '2026-11-21T08:00:00+02:00',
                      'source_states': {'watches': 'AVAILABLE'},
                      'cards': [{'instrument': key, 'in_top5': True} for key in ('VOD', 'OLD')]}]
        for day in range(23, 28):
            shares = ['VOD', 'NEW'] + (['TEMP'] if day in (24, 25) else [])
            snapshots.append({'session': f'2026-11-{day}', 'generated_at': f'2026-11-{day}T18:00:00+02:00',
                              'source_states': {'watches': 'AVAILABLE'},
                              'cards': [{'instrument': key, 'in_top5': True} for key in shares],
                              'warnings': [], 'scorecard': [], 'trades': [], 'trade_gap': None})
        result = summarize(snapshots, date(2026, 11, 30))
        self.assertEqual(result['turnover_all_week'], {'entered': ['NEW', 'TEMP'], 'left': ['OLD', 'TEMP'],
                                                       'opening_transition_known': True})
        self.assertEqual(result['turnover_first_to_last'], {'entered': [], 'left': []})
        self.assertEqual(result['stayed_all_week'], ['NEW', 'VOD'])
        missing_opening = summarize(snapshots[1:], date(2026, 11, 30))
        self.assertEqual(missing_opening['turnover_all_week'],
                         {'entered': ['TEMP'], 'left': ['TEMP'], 'opening_transition_known': False})
        report = build({'health': {'state': 'AVAILABLE', 'data': {'status': 'ok'}}},
                       datetime(2026, 11, 30, 6, tzinfo=timezone.utc))
        report['weekly'] = missing_opening
        self.assertEqual(report['weekly']['turnover_all_week'],
                         {'entered': ['TEMP'], 'left': ['TEMP'], 'opening_transition_known': False})
        self.assertNotIn('entered TEMP; left TEMP; opening comparison unavailable', render(report)[1])


if __name__ == '__main__':
    unittest.main()
