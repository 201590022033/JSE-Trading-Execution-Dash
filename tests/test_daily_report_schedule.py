import unittest
from datetime import datetime, timezone
from application.daily_report.schedule import freshness, retry_time, run_day
from application.daily_report.calendar import latest_expected_session


class ScheduleTests(unittest.TestCase):
    def test_session_and_calendar(self):
        self.assertEqual(run_day(datetime(2026, 11, 30, 6, tzinfo=timezone.utc)), 'RUN')
        self.assertEqual(run_day(datetime(2026, 12, 16, 6, tzinfo=timezone.utc)), 'SKIP_CLOSED')
        self.assertEqual(run_day(datetime(2027, 1, 4, 6, tzinfo=timezone.utc)), 'RUN')
        self.assertEqual(latest_expected_session(datetime(2027, 1, 4, 6, tzinfo=timezone.utc)), '2026-12-31')
        self.assertEqual(run_day(datetime(2027, 3, 22, 6, tzinfo=timezone.utc)), 'SKIP_CLOSED')
        self.assertEqual(latest_expected_session(datetime(2027, 3, 30, 6, tzinfo=timezone.utc)), '2027-03-25')
        self.assertEqual(run_day(datetime(2027, 12, 27, 6, tzinfo=timezone.utc)), 'SKIP_CLOSED')
        self.assertEqual(run_day(datetime(2028, 1, 3, 6, tzinfo=timezone.utc)), 'CALENDAR_UNVERIFIED')

    def test_capture_must_be_confirmed(self):
        row = {'in_top5': 1, 'daily': {'latest_session': '2026-11-27'}}
        row['instrument'] = 'VOD'
        source = {'watches': {'state': 'AVAILABLE', 'data': {'watches': [row]}}}
        self.assertEqual(freshness(source, '2026-11-27'), 'UNKNOWN')
        source['capture'] = {'state': 'AVAILABLE', 'data': {'state': 'AVAILABLE', 'instruments': {'VOD': {'state':'CAPTURED', 'capture_file_verified': True, 'last_session': '2026-11-26'}}}}
        self.assertEqual(freshness(source, '2026-11-27'), 'STALE')
        source['capture']['data']['instruments']['VOD']['last_session'] = '2026-11-27'
        self.assertEqual(freshness(source, '2026-11-27'), 'FRESH')

    def test_retry_clocks(self):
        self.assertEqual(retry_time(datetime(2026, 11, 30, 6, 2, tzinfo=timezone.utc)).minute, 10)
        self.assertEqual(retry_time(datetime(2026, 11, 30, 6, 11, tzinfo=timezone.utc)).minute, 20)
        self.assertIsNone(retry_time(datetime(2026, 11, 30, 6, 21, tzinfo=timezone.utc)))


if __name__ == '__main__':
    unittest.main()
