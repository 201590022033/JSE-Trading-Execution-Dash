import hashlib
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from application.daily_report.monitor_snapshot import read_monitor
from application.strategy_radar.monitor import MonitorStore


class MonitorSnapshotTests(unittest.TestCase):
    def test_missing_store_does_not_create_a_database(self):
        with tempfile.TemporaryDirectory() as root:
            result = read_monitor(root, datetime(2026, 11, 30, 6, tzinfo=timezone.utc))
            self.assertEqual(result['state'], 'UNAVAILABLE')
            self.assertFalse((Path(root) / 'runtime').exists())

    def test_read_only_snapshot_leaves_existing_database_unchanged(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'runtime/local-swing-data/strategy-radar/monitor.sqlite3'
            MonitorStore(path)
            before = hashlib.sha256(path.read_bytes()).hexdigest()
            result = read_monitor(root, datetime(2026, 11, 30, 6, tzinfo=timezone.utc))
            self.assertEqual(result['state'], 'AVAILABLE')
            self.assertFalse(result['worker_running'])
            self.assertEqual(before, hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == '__main__':
    unittest.main()
