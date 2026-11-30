import hashlib
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from application.daily_report.market_snapshot import read_intraday, read_quote
from application.strategy_radar.intraday_store import IntradayCache
from application.strategy_radar.quote_store import QuoteStore


class MarketSnapshotTests(unittest.TestCase):
    def test_missing_stores_are_not_created(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(FileNotFoundError):
                read_intraday(root, 'MTN')
            with self.assertRaises(FileNotFoundError):
                read_quote(root, 'MTN', datetime.now(timezone.utc))
            self.assertFalse((Path(root) / 'runtime').exists())

    def test_retained_stores_remain_unchanged(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / 'runtime/local-swing-data/strategy-radar'
            intraday = folder / 'intraday.sqlite3'
            quotes = folder / 'quotes.sqlite3'
            IntradayCache(intraday)
            store = QuoteStore(quotes)
            store.put({'instrument': 'MTN', 'provider': 'fixture', 'source_time': '2026-11-30T06:00:00+00:00',
                       'received_at': '2026-11-30T06:00:00+00:00', 'kind': 'LIVE', 'unit': 'ZAR',
                       'last': '100', 'delay_seconds': 0})
            before = [hashlib.sha256(path.read_bytes()).hexdigest() for path in (intraday, quotes)]
            self.assertEqual(read_intraday(root, 'MTN')['bars'], [])
            quote = read_quote(root, 'MTN', datetime(2026, 11, 30, 6, 5, tzinfo=timezone.utc))
            self.assertEqual(quote['fields']['last']['selected']['value'], '100')
            self.assertEqual(before, [hashlib.sha256(path.read_bytes()).hexdigest() for path in (intraday, quotes)])


if __name__ == '__main__':
    unittest.main()
