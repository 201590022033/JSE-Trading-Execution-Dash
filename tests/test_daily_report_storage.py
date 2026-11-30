import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timezone
from application.daily_report.storage import last_snapshot, latest_preview, write_report
from application.strategy_radar.intraday_store import IntradayCache


class StorageTests(unittest.TestCase):
    def test_preview_never_becomes_delivered_baseline(self):
        with tempfile.TemporaryDirectory() as folder:
            report = {'schema': 'daily-report-v1', 'session': '2026-11-27',
                      'generated_at': '2026-11-30T08:00:00+02:00', 'dashboard_unreachable': False}
            path, digest = write_report(folder, report, 'plain', '<p>html</p>')
            self.assertEqual(latest_preview(folder), 'plain')
            self.assertIsNone(last_snapshot(folder))
            (path / 'delivered.sha256').write_text(digest, encoding='ascii')
            self.assertEqual(last_snapshot(folder), report)
            (path / 'snapshot.json').write_text('{}', encoding='utf-8')
            self.assertIsNone(last_snapshot(folder))
            self.assertIsNone(latest_preview(folder))

    def test_snapshot_survives_intraday_pruning(self):
        with tempfile.TemporaryDirectory() as folder:
            report = {'schema': 'daily-report-v1', 'session': '2026-11-27',
                      'generated_at': '2026-11-30T08:00:00+02:00', 'dashboard_unreachable': False,
                      'scorecard': [{'outcome': 'RAN', 'bars_used': [{'bar_start': '2026-11-27T08:05:00+00:00'}]}]}
            path, digest = write_report(Path(folder) / 'daily-report', report, 'plain', 'html')
            (path / 'delivered.sha256').write_text(digest, encoding='ascii')
            cache = IntradayCache(Path(folder) / 'intraday.sqlite3')
            cache.prune(datetime(2026, 11, 30, 6, tzinfo=timezone.utc), [], retention_sessions=1)
            self.assertEqual(last_snapshot(Path(folder) / 'daily-report')['scorecard'], report['scorecard'])


if __name__ == '__main__':
    unittest.main()
