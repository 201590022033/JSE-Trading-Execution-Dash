import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from application.daily_report.mail import DeliveryError
from application.daily_report.runner import run


class RunnerTests(unittest.TestCase):
    def test_unreachable_dashboard_is_sent_once(self):
        now = datetime(2026, 11, 30, 6, 0, tzinfo=timezone.utc)
        sent = []
        def send(config, subject, plain, html):
            sent.append((subject, plain))
        with tempfile.TemporaryDirectory() as root:
            args = dict(clock=lambda: now, collector=lambda session: {'health': {'state': 'UNAVAILABLE'}}, sender=send)
            result = run(None, root, **args)
            self.assertEqual(result['state'], 'SENT')
            self.assertIn('unreachable', sent[0][1])
            self.assertEqual(run(None, root, **args)['state'], 'ALREADY_ATTEMPTED')
            self.assertEqual(len(sent), 1)

    def test_mail_failure_keeps_report_and_notifies(self):
        now = datetime(2026, 11, 30, 6, 21, tzinfo=timezone.utc)
        notifications = []
        def fail(*args):
            raise DeliveryError('Safe delivery error')
        with tempfile.TemporaryDirectory() as root:
            result = run(None, root, clock=lambda: now, collector=lambda session: {'health': {'state': 'UNAVAILABLE'}}, sender=fail, notify=notifications.append)
            self.assertEqual(result['state'], 'DELIVERY_FAILED')
            self.assertTrue((Path(result['folder']) / 'report.txt').exists())
            self.assertTrue(notifications)
            self.assertFalse((Path(result['folder']) / 'delivered.sha256').exists())

    def test_retries_stale_then_sends_warning(self):
        current = [datetime(2026, 11, 30, 6, 0, tzinfo=timezone.utc)]
        def sleep(seconds): current[0] += timedelta(seconds=seconds)
        sources = {'health': {'state': 'AVAILABLE', 'data': {'status': 'ok'}},
                   'watches': {'state': 'AVAILABLE', 'data': {'watches': [{'instrument': 'VOD', 'in_top5': True, 'daily': {}}]}}}
        sent = []
        with tempfile.TemporaryDirectory() as root:
            result = run(None, root, clock=lambda: current[0], sleep=sleep,
                         collector=lambda session: sources.copy(), reader=lambda path: sources['watches'],
                         sender=lambda config, subject, plain, html: sent.append(plain))
            self.assertEqual(result['state'], 'SENT')
            self.assertEqual(current[0].minute, 20)
            self.assertIn('Daily data stale or unverified', sent[0])

    def test_missing_configuration_still_preserves_preview(self):
        now = datetime(2026, 11, 30, 6, 21, tzinfo=timezone.utc)
        notices = []
        def no_config():
            raise OSError('must not expose this')
        with tempfile.TemporaryDirectory() as root:
            result = run(no_config, root, clock=lambda: now,
                         collector=lambda session: {'health': {'state': 'UNAVAILABLE'}}, notify=notices.append)
            self.assertEqual(result['state'], 'DELIVERY_FAILED')
            status = (Path(result['folder']) / 'delivery-status.txt').read_text(encoding='utf-8')
            self.assertNotIn('must not expose', status)
            self.assertTrue(notices)

    def test_sleep_across_midnight_never_sends_old_session(self):
        current = [datetime(2026, 11, 30, 6, 0, tzinfo=timezone.utc)]
        def sleep(seconds): current[0] += timedelta(days=1)
        with tempfile.TemporaryDirectory() as root:
            result = run(None, root, clock=lambda: current[0], sleep=sleep,
                         collector=lambda session: {'health': {'state': 'AVAILABLE', 'data': {}}},
                         sender=lambda *args: self.fail('must not send'))
            self.assertEqual(result['state'], 'WINDOW_MISSED')

    def test_preparation_failure_does_not_block_safe_retry(self):
        now = datetime(2026, 11, 30, 6, 21, tzinfo=timezone.utc)
        def broken(session): raise OSError('unavailable')
        with tempfile.TemporaryDirectory() as root:
            result = run(None, root, clock=lambda: now, collector=broken)
            self.assertEqual(result['state'], 'REPORT_FAILED')
            self.assertFalse((Path(root) / 'delivery-attempt-2026-11-30.lock').exists())
            result = run(None, root, clock=lambda: now, collector=lambda session: {'health': {'state': 'UNAVAILABLE'}}, sender=lambda *args: None)
            self.assertEqual(result['state'], 'SENT')


if __name__ == '__main__':
    unittest.main()
