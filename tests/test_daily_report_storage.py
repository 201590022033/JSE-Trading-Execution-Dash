import tempfile
import unittest
from pathlib import Path
from application.daily_report.storage import last_snapshot, write_report


class StorageTests(unittest.TestCase):
    def test_preview_never_becomes_delivered_baseline(self):
        with tempfile.TemporaryDirectory() as folder:
            report = {'schema': 'daily-report-v1', 'session': '2026-11-27',
                      'generated_at': '2026-11-30T08:00:00+02:00', 'dashboard_unreachable': False}
            path, digest = write_report(folder, report, 'plain', '<p>html</p>')
            self.assertIsNone(last_snapshot(folder))
            (path / 'delivered.sha256').write_text(digest, encoding='ascii')
            self.assertEqual(last_snapshot(folder), report)
            (path / 'snapshot.json').write_text('{}', encoding='utf-8')
            self.assertIsNone(last_snapshot(folder))


if __name__ == '__main__':
    unittest.main()
