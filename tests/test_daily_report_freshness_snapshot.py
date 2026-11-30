import unittest
from application.daily_report.freshness_snapshot import summarize


class FreshnessSnapshotTests(unittest.TestCase):
    def test_only_observed_sources_are_summarized_and_missing_coverage_is_explicit(self):
        sources = {'watches': {'state': 'AVAILABLE', 'data': {'watches': [
            {'instrument': 'MTN', 'in_top5': True, 'daily': {'latest_session': '2026-11-27'}},
            {'instrument': 'VOD', 'pinned': True, 'daily': {'latest_session': '2026-11-26'}},
            {'instrument': 'GFI', 'pinned': True, 'daily': {'latest_session': '2026-11-30'}},
            {'instrument': 'BAD', 'in_top5': True, 'daily': {'latest_session': 'invalid'}}]}},
            'capture': {'state': 'AVAILABLE', 'data': {'state': 'AVAILABLE', 'finished_at': '2026-11-30T05:32:00+00:00'}},
            'monitor': {'state': 'AVAILABLE', 'data': {'state': 'AVAILABLE', 'worker_running': True, 'config': {'last_check': '2026-11-30T05:59:00+00:00'}}}}
        result = summarize(sources, '2026-11-27')
        self.assertEqual(result['state'], 'AVAILABLE')
        self.assertEqual(result['data']['state'], 'PARTIAL')
        checks = result['data']['checks']
        self.assertEqual([item['state'] for item in checks[:4]], ['FRESH', 'STALE', 'AHEAD_OF_CUTOFF', 'UNKNOWN'])
        self.assertEqual(checks[-1]['state'], 'RUNNING')
        self.assertIn('broader dashboard', result['data']['limitation'])

    def test_no_clocks_stays_unavailable(self):
        self.assertEqual(summarize({}, '2026-11-27')['state'], 'UNAVAILABLE')


if __name__ == '__main__':
    unittest.main()
