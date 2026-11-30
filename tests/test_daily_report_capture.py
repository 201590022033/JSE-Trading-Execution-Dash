import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from application.daily_report.capture import latest_capture


class CaptureTests(unittest.TestCase):
    def test_receipt_matches_capture_bytes_and_detects_tampering(self):
        with tempfile.TemporaryDirectory() as root:
            base = Path(root) / 'runtime/local-swing-data'
            captures = base / 'sharedata-prices'
            receipts = base / 'zebra-refresh-receipts'
            captures.mkdir(parents=True); receipts.mkdir(parents=True)
            acquired = '2026-11-30T05:32:00+00:00'
            data = {'schema': 'sharedata-chart-capture-v1', 'provider': 'SHAREDATA', 'symbol': 'VOD',
                    'acquired_at': acquired, 'rows': [{'session': '2026-11-27'}]}
            raw = json.dumps(data).encode()
            digest = hashlib.sha256(raw).hexdigest()
            target = captures / ('VOD-' + digest + '.json')
            target.write_bytes(raw)
            receipt = {'schema': 'zebra-source-refresh-v1', 'started_at': '2026-11-30T05:30:00+00:00',
                       'finished_at': '2026-11-30T05:33:00+00:00',
                       'results': [{'instrument': 'VOD', 'symbol': 'VOD', 'capture': {'state': 'CAPTURED',
                                    'last': '2026-11-27', 'acquired_at': acquired, 'capture_sha256': digest}}]}
            (receipts / 'receipt.json').write_text(json.dumps(receipt))
            now = datetime(2026, 11, 30, 6, tzinfo=timezone.utc)
            self.assertTrue(latest_capture(root, now)['instruments']['VOD']['capture_file_verified'])
            target.write_bytes(raw + b' ')
            self.assertFalse(latest_capture(root, now)['instruments']['VOD']['capture_file_verified'])


if __name__ == '__main__':
    unittest.main()
