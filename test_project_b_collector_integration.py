"""Single-owner request-loop integration using retained CSVs and no broker.

The scheduler, request selection, OS export lock, raw receipts and futures
SQLite ingestion are real. Only browser interaction and the equity exporter
are replaced. No authenticated browser or operational store is opened.
"""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import hashlib
import json
import os
import unittest

from application.strategy_radar import viewpoint_collector as collector
from application.strategy_radar.viewpoint_export_coord import export_lock
from project_b_futures_store import ProjectBFuturesStore
from project_b_viewpoint_replay import (
    ALMI_CAPTURE_CONTRACT, ALMI_CAPTURE_PATH, CAPTURE_PATH,
    VERIFIED_CAPTURE_CONTRACTS,
)


class CollectorLoopIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.folder = self.root / 'equity-runtime'
        self.queue = self.folder / 'viewpoint-requests'
        self.queue.mkdir(parents=True)
        self.store_path = self.root / 'isolated-futures' / 'futures.sqlite3'
        self.manifest = {
            'equity': {'worksheet_name': 'COLLECTOR', 'widget_id': 'Chart_14'},
            'futures': {
                'worksheet_name': 'ALMI', 'widget_id': 'Chart_15',
                'isolated_store_path': str(self.store_path),
                'auto_futures_contracts': ['ALSI-DEC26.EDM', 'ALSIMN-DEC26.EDM'],
            },
        }
        (self.folder / 'viewpoint-chart-targets.json').write_text(
            json.dumps(self.manifest), encoding='utf-8')
        self.subject = collector.ViewPointCollector(SimpleNamespace(folder=self.folder))
        self.page = MagicMock()
        self.context = SimpleNamespace(pages=[self.page])
        self.equity_widget = MagicMock()
        self.futures_widget = MagicMock()
        self.futures_widget.get_attribute.return_value = 'Chart_15'
        self.events = []
        self.clock = datetime(2026, 12, 5, 17, 0, tzinfo=timezone.utc)
        self.lock_depth = 0
        self.futures_failures = {}
        self.equity_failure = False
        self.iterations = 0
        self._request_number = 0

    def equity_request(self, symbol):
        self._request_number += 1
        request = self.queue / f'{self._request_number:032x}.json'
        request.write_text(json.dumps({'watches': [{'instrument': symbol}]}), encoding='utf-8')
        # Older than automatically generated futures requests, regardless of
        # filesystem timestamp granularity or random request UUID ordering.
        os.utime(request, (1000 + self._request_number, 1000 + self._request_number))
        return request

    def _equity(self, page, watches, *, root=None, checkpoint=None, **kwargs):
        self.assertIs(page, self.page)
        self.assertIs(root, self.equity_widget)
        self.assertEqual(self.lock_depth, 1)
        symbol = watches[0]['instrument']
        self.events.append(('export', symbol))
        if self.equity_failure:
            self.equity_failure = False
            pending = next(path for path in self.queue.glob('*.json')
                           if len(path.stem) == 32 and not path.with_suffix('.result').exists()
                           and json.loads(path.read_text()).get('watches'))
            pending.with_suffix('.partial').write_text('[]', encoding='utf-8')
            raise ValueError('simulated malformed interrupted partial response')
        states = {symbol: 'ALREADY_RETAINED'}
        if checkpoint:
            self.assertTrue(checkpoint(states, {}, {}))
            self.assertTrue((self.queue / 'heartbeat').is_file())
        return {'state': 'CHECKED', 'instruments': states}

    def _target(self, context, folder, command):
        self.assertIs(context, self.context)
        self.assertEqual(folder, self.folder)
        self.assertEqual(self.lock_depth, 1)
        self.events.append(('select', 'ALMI'))
        return (self.page, self.futures_widget), None

    def _pinned(self, context, folder, kind):
        self.assertIs(context, self.context)
        self.assertEqual(kind, 'equity')
        self.assertEqual(self.lock_depth, 1)
        self.events.append(('select', 'COLLECTOR'))
        return self.page, self.equity_widget

    def _export(self, page, contract_id, *, root=None, futures=False, capture_clocks=False):
        self.assertIs(page, self.page)
        self.assertIs(root, self.futures_widget)
        self.assertTrue(futures)
        self.assertTrue(capture_clocks)
        self.assertEqual(self.lock_depth, 1)
        self.events.append(('export', contract_id))
        remaining = self.futures_failures.get(contract_id, 0)
        if remaining:
            self.futures_failures[contract_id] = remaining - 1
            raise TimeoutError('simulated native export timeout')
        source = ALMI_CAPTURE_PATH if contract_id == ALMI_CAPTURE_CONTRACT.contract_id else CAPTURE_PATH
        stamp = self.clock.isoformat()
        return str('f' * 32), source.read_bytes(), {
            'download_event_observed_at_utc': (self.clock - timedelta(seconds=2)).isoformat(),
            'download_completed_at_utc': (self.clock - timedelta(seconds=1)).isoformat(),
            'raw_read_at_utc': stamp,
        }

    @contextmanager
    def _lock(self, path, **kwargs):
        with export_lock(path, **kwargs):
            self.lock_depth += 1
            try:
                yield
            finally:
                self.lock_depth -= 1

    def run_loop(self, *, iterations=7, inject=None):
        owner = self

        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return owner.clock if tz else owner.clock.replace(tzinfo=None)

        def wait(_milliseconds):
            self.iterations += 1
            self.clock += timedelta(seconds=31)
            if inject:
                inject(self.iterations)
            if self.iterations >= iterations:
                self.context.pages = []

        self.page.wait_for_timeout.side_effect = wait
        with patch.object(collector, 'datetime', Clock), \
                patch.object(collector, '_futures_target', side_effect=self._target), \
                patch.object(collector, '_pinned_chart', side_effect=self._pinned), \
                patch.object(collector, '_export', side_effect=self._export), \
                patch.object(collector, 'export_lock', side_effect=self._lock), \
                patch.object(self.subject, 'export_watches', side_effect=self._equity), \
                patch('builtins.print'):
            self.subject.serve(self.context)
        self.assertEqual(self.lock_depth, 0)
        # Owner closes only this fake context; no stale heartbeat is left.
        self.assertFalse((self.queue / 'heartbeat').exists())

    def status(self):
        return json.loads((self.queue / 'futures-auto-status.json').read_text())['contracts']

    def test_one_owner_alternates_equities_and_both_native_contracts_into_isolated_store(self):
        first = self.equity_request('MTN')
        second = self.equity_request('GFI')
        self.run_loop()
        exports = [value for action, value in self.events if action == 'export']
        self.assertEqual(exports[0], 'MTN')
        self.assertIn(exports[1], VERIFIED_CAPTURE_CONTRACTS)
        self.assertEqual(exports[2], 'GFI')
        self.assertEqual(set(exports[1::2]), set(VERIFIED_CAPTURE_CONTRACTS))
        self.assertEqual(len(exports), 4)
        self.assertEqual(self.events[-1], ('select', 'COLLECTOR'))
        for request in (first, second):
            result = json.loads(request.with_suffix('.result').read_text())
            self.assertEqual(result['state'], 'CHECKED')
            self.assertLessEqual(result['request_started_at_utc'], result['request_finished_at_utc'])
        status = self.status()
        store = ProjectBFuturesStore(self.store_path)
        for contract_id, source in (('ALSI-DEC26.EDM', CAPTURE_PATH),
                                    ('ALSIMN-DEC26.EDM', ALMI_CAPTURE_PATH)):
            entry = status[contract_id]
            self.assertEqual(entry['state'], 'INGESTED_HISTORICAL')
            self.assertEqual(entry['attempts_for_slot'], 1)
            self.assertEqual(entry['source_sha256'], hashlib.sha256(source.read_bytes()).hexdigest())
            self.assertLess(entry['latest_completed_start_utc'], entry['acquired_at_utc'])
            self.assertNotEqual(entry['acquired_at_utc'], entry['ingested_at_utc'])
            self.assertLess(entry['download_event_observed_at_utc'], entry['download_completed_at_utc'])
            self.assertLess(entry['download_completed_at_utc'], entry['raw_read_at_utc'])
            capture = Path(entry['capture_path'])
            self.assertEqual(capture.read_bytes(), source.read_bytes())
            receipt = json.loads(Path(str(capture) + '.provenance.json').read_text())
            self.assertEqual(receipt['contract_id'], contract_id)
            self.assertEqual(receipt['displayed_expiry'], '2026-12-17')
            retained = store.latest_capture(VERIFIED_CAPTURE_CONTRACTS[contract_id].instrument_id, contract_id)
            self.assertEqual(retained['source_sha256'], entry['source_sha256'])
        self.assertFalse((self.folder / 'intraday.sqlite3').exists())

    def test_failed_almi_export_retries_locally_without_reexporting_successful_alsi(self):
        self.futures_failures['ALSIMN-DEC26.EDM'] = 1
        self.equity_request('MTN')
        followup = []

        def inject(iteration):
            if iteration == 3:
                followup.append(self.equity_request('GFI'))

        self.run_loop(iterations=8, inject=inject)
        exports = [value for action, value in self.events if action == 'export']
        self.assertEqual(exports.count('ALSIMN-DEC26.EDM'), 2)
        self.assertEqual(exports.count('ALSI-DEC26.EDM'), 1)
        self.assertEqual(exports.count('GFI'), 1)
        status = self.status()
        self.assertEqual(status['ALSIMN-DEC26.EDM']['state'], 'INGESTED_HISTORICAL')
        self.assertEqual(status['ALSIMN-DEC26.EDM']['attempts_for_slot'], 2)
        self.assertEqual(status['ALSI-DEC26.EDM']['attempts_for_slot'], 1)
        self.assertEqual(json.loads(followup[0].with_suffix('.result').read_text())['state'], 'CHECKED')
        for index, event in enumerate(self.events):
            if event[0] == 'export' and event[1] in VERIFIED_CAPTURE_CONTRACTS:
                self.assertEqual(self.events[index + 1], ('select', 'COLLECTOR'))

    def test_malformed_queue_and_status_documents_do_not_stop_equity_or_other_contracts(self):
        (self.queue / ('d' * 32 + '.json')).write_text('[]', encoding='utf-8')
        (self.queue / 'futures-auto-status.json').write_text('[]', encoding='utf-8')
        equity = self.equity_request('MTN')
        self.run_loop()
        self.assertEqual(json.loads(equity.with_suffix('.result').read_text())['state'], 'CHECKED')
        self.assertEqual(set(self.status()), set(VERIFIED_CAPTURE_CONTRACTS))

    def test_malformed_partial_receipt_does_not_kill_owner_or_lose_later_requests(self):
        self.equity_failure = True
        failed = self.equity_request('MTN')
        recovered = self.equity_request('GFI')
        self.run_loop()
        self.assertEqual(json.loads(failed.with_suffix('.result').read_text())['state'], 'REQUEST_UNAVAILABLE')
        self.assertEqual(json.loads(recovered.with_suffix('.result').read_text())['state'], 'CHECKED')
        self.assertEqual(set(self.status()), set(VERIFIED_CAPTURE_CONTRACTS))


if __name__ == '__main__':
    unittest.main()
