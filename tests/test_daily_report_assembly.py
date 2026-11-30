import tempfile
import unittest
from datetime import datetime, timezone
from application.daily_report.assembly import prepare
from application.daily_report.storage import last_snapshot


class AssemblyTests(unittest.TestCase):
    def test_test_report_is_labelled_and_not_a_delivered_baseline(self):
        def collector(session, journal_token=None):
            return {'health': {'state': 'AVAILABLE', 'data': {'status': 'ok'}},
                    'watches': {'state': 'AVAILABLE', 'data': {'watches': []}}}
        with tempfile.TemporaryDirectory() as root:
            result = prepare(root, now=datetime(2026, 11, 30, 6, tzinfo=timezone.utc), test=True, collector=collector)
            self.assertTrue(result['subject'].startswith('[TEST]'))
            self.assertIn('TEST EMAIL', result['plain'])
            self.assertIn('WATCHED SHARES', result['plain'])
            self.assertIn('TEST EMAIL', result['html'])
            self.assertIsNone(last_snapshot(root))


if __name__ == '__main__':
    unittest.main()
