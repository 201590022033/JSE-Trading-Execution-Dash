"""Offline coordination tests: no browser, broker, scheduler or live store."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from unittest.mock import MagicMock

from application.strategy_radar import viewpoint_collector as collector
from application.strategy_radar.viewpoint_export_coord import (
    automatic_futures_slot, contract_in_auto_window, export_lock, next_request, request_kind,
    validate_futures_download,
)
from project_b_viewpoint_replay import CAPTURE_PATH, load_viewpoint_alsi_capture
from project_b_futures_store import ProjectBFuturesStore, ingest_verified_viewpoint_alsi_capture


class ExportCoordinatorTests(unittest.TestCase):
    def test_automatic_collection_stops_at_known_expiry_without_guessing_roll(self):
        self.assertTrue(contract_in_auto_window(
            'ALSIMN-DEC26.EDM', datetime.fromisoformat('2026-12-17T14:00:00+00:00')))
        self.assertFalse(contract_in_auto_window(
            'ALSIMN-DEC26.EDM', datetime.fromisoformat('2026-12-18T07:00:00+00:00')))
        self.assertFalse(contract_in_auto_window(
            'ALMI-UNOBSERVED', datetime.fromisoformat('2026-12-07T07:00:00+00:00')))

    def test_automatic_slot_waits_for_completed_market_bar(self):
        self.assertEqual(automatic_futures_slot(datetime.fromisoformat(
            '2026-12-07T07:05:19+00:00')), 'bar:2026-12-07T06:55:00+00:00')
        self.assertEqual(automatic_futures_slot(datetime.fromisoformat(
            '2026-12-07T07:05:20+00:00')), 'bar:2026-12-07T07:00:00+00:00')
        self.assertEqual(automatic_futures_slot(datetime.fromisoformat(
            '2026-12-05T10:00:00+00:00')), 'closed:2026-12-05')

    def test_automatic_slot_uses_the_derivatives_session_window(self):
        self.assertIsNone(automatic_futures_slot(datetime.fromisoformat(
            '2026-12-07T06:35:19+00:00')))
        self.assertEqual(automatic_futures_slot(datetime.fromisoformat(
            '2026-12-07T06:35:20+00:00')), 'bar:2026-12-07T06:30:00+00:00')
        self.assertEqual(automatic_futures_slot(datetime.fromisoformat(
            '2026-12-07T15:35:20+00:00')), 'closed:2026-12-07')
        self.assertIsNone(automatic_futures_slot(datetime.fromisoformat(
            '2027-01-04T06:35:20+00:00')))

    def test_automatic_requests_are_deduped_and_contract_local(self):
        with tempfile.TemporaryDirectory() as folder:
            service = SimpleNamespace(folder=Path(folder) / 'strategy-radar')
            service.folder.mkdir()
            queue = service.folder / 'viewpoint-requests'
            queue.mkdir()
            (service.folder / 'viewpoint-chart-targets.json').write_text(json.dumps({
                'futures': {'worksheet_name': 'ALMI', 'widget_id': 'Chart_15',
                            'isolated_store_path': str(Path(folder) / 'isolated' / 'futures.sqlite3'),
                            'auto_futures_contracts': ['ALSI-DEC26.EDM', 'ALSIMN-DEC26.EDM']}}))
            subject = collector.ViewPointCollector(service)
            now = datetime.fromisoformat('2026-12-05T10:00:00+00:00')
            subject._schedule_futures(queue, now)
            subject._schedule_futures(queue, now)
            pending = [path for path in queue.glob('*.json') if len(path.stem) == 32]
            self.assertEqual(len(pending), 2)
            commands = [json.loads(path.read_text()) for path in pending]
            self.assertEqual({c['contract_id'] for c in commands},
                             {'ALSI-DEC26.EDM', 'ALSIMN-DEC26.EDM'})
            first = pending[0]
            command = json.loads(first.read_text())
            subject._record_auto_futures(queue, command, {'state': 'REQUEST_UNAVAILABLE'}, first)
            first.unlink()
            subject._schedule_futures(queue, now)
            self.assertEqual(len([path for path in queue.glob('*.json') if len(path.stem) == 32]), 1)

    def test_auto_status_counts_only_distinct_consecutive_completed_bars(self):
        with tempfile.TemporaryDirectory() as folder:
            queue = Path(folder)
            for n, minute in enumerate((0, 5, 5, 10, 20)):
                request = queue / f'{n:032x}.json'
                command = {'contract_id': 'ALSI-DEC26.EDM', 'auto_slot': f'bar:{n}'}
                result = {'state': 'INGESTED_HISTORICAL',
                          'latest_completed_start_utc': f'2026-12-07T07:{minute:02d}:00+00:00'}
                collector.ViewPointCollector._record_auto_futures(queue, command, result, request)
                status = json.loads((queue / 'futures-auto-status.json').read_text())
                count = status['contracts']['ALSI-DEC26.EDM']['consecutive_completed_bars_observed']
                self.assertEqual(count, (1, 2, 2, 3, 1)[n])

    def test_automatic_failure_retries_are_bounded(self):
        with tempfile.TemporaryDirectory() as folder:
            service = SimpleNamespace(folder=Path(folder) / 'strategy-radar')
            service.folder.mkdir()
            queue = service.folder / 'viewpoint-requests'
            queue.mkdir()
            (service.folder / 'viewpoint-chart-targets.json').write_text(json.dumps({
                'futures': {'isolated_store_path': str(Path(folder) / 'isolated.sqlite3'),
                            'auto_futures_contracts': ['ALSI-DEC26.EDM']}}))
            status = queue / 'futures-auto-status.json'
            now = datetime.fromisoformat('2026-12-05T10:00:00+00:00')
            failure = {'last_slot': 'closed:2026-12-05', 'state': 'REQUEST_UNAVAILABLE',
                       'attempts_for_slot': 2, 'checked_at_utc': '2026-12-05T09:59:00+00:00'}
            status.write_text(json.dumps({'contracts': {'ALSI-DEC26.EDM': failure}}))
            subject = collector.ViewPointCollector(service)
            subject._schedule_futures(queue, now)
            pending = [p for p in queue.glob('*.json') if len(p.stem) == 32]
            self.assertEqual(len(pending), 1)
            pending[0].unlink()
            failure['attempts_for_slot'] = 3
            status.write_text(json.dumps({'contracts': {'ALSI-DEC26.EDM': failure}}))
            subject._schedule_futures(queue, now)
            self.assertFalse([p for p in queue.glob('*.json') if len(p.stem) == 32])

    def test_fair_queue_and_invalid_request_isolation(self):
        with tempfile.TemporaryDirectory() as folder:
            queue = Path(folder)
            for number, command in enumerate((
                {'watches': [{'instrument': 'MTN'}]},
                {'watches': [{'instrument': 'CFR'}]},
                {'kind': 'futures', 'contract_id': 'ALSI-DEC26.EDM', 'interval_minutes': 5},
                {'kind': 'futures', 'contract_id': 'ALMI-GUESSED', 'interval_minutes': 5},
            )):
                (queue / f'{number:032x}.json').write_text(json.dumps(command), encoding='utf-8')
            first = next_request(queue)
            self.assertEqual(first[2], 'equity')
            first[0].with_suffix('.result').write_text('{}', encoding='utf-8')
            second = next_request(queue, first[2])
            self.assertEqual(second[2], 'futures')
            second[0].with_suffix('.result').write_text('{}', encoding='utf-8')
            self.assertEqual(next_request(queue, second[2])[2], 'equity')
            self.assertEqual(request_kind({'kind': 'futures',
                'contract_id': 'ALSIMN-DEC26.EDM', 'interval_minutes': 5}), 'futures')
            with self.assertRaises(ValueError):
                request_kind({'kind': 'futures', 'contract_id': 'ALMI-GUESSED', 'interval_minutes': 5})

    def test_os_lock_excludes_another_python_process_and_recovers(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'export.lock'
            script = ("from application.strategy_radar.viewpoint_export_coord import export_lock\n"
                      "import sys,time\n"
                      "with export_lock(sys.argv[1]):\n"
                      " print('LOCKED',flush=True)\n"
                      " time.sleep(1.0)\n")
            process = subprocess.Popen([sys.executable, '-c', script, str(path)],
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                       text=True, cwd=Path(__file__).resolve().parent)
            try:
                self.assertEqual(process.stdout.readline().strip(), 'LOCKED')
                with self.assertRaises(TimeoutError):
                    with export_lock(path, timeout_seconds=0.1):
                        pass
                self.assertEqual(process.wait(timeout=3), 0)
                with export_lock(path, timeout_seconds=0.1):
                    pass
            finally:
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=3)
                process.stdout.close()
                process.stderr.close()

    def test_wrong_attribution_and_incomplete_bar_rejected(self):
        raw = CAPTURE_PATH.read_bytes()
        now = datetime.now(timezone.utc).isoformat()
        with self.assertRaises(ValueError):
            validate_futures_download(raw, contract_id='ALSI-DEC26.EDM',
                                      table_symbol='MTN.JSE', acquisition_time_utc=now)
        checked = validate_futures_download(raw, contract_id='ALSI-DEC26.EDM',
                                            table_symbol='ALSI-DEC26.EDM', acquisition_time_utc=now)
        self.assertEqual(checked['sha256'], hashlib.sha256(raw).hexdigest())
        self.assertEqual(checked['source_rows'], 154)
        partial = validate_futures_download(raw, contract_id='ALSI-DEC26.EDM',
            table_symbol='ALSI-DEC26.EDM',
            acquisition_time_utc='2026-12-04T10:47:00+00:00')
        self.assertEqual(partial['incomplete_source_starts_utc'],
                         ['2026-12-04T10:45:00+00:00'])
        receipt = {'sha256': checked['sha256'], 'byte_count': len(raw),
                   'instrument_id': 'ALSI-DEC26.EDM', 'interval_minutes': 5,
                   'recovered_into_audit_workspace_at': '2026-12-04T10:47:00+00:00'}
        metadata, eligible, _ = load_viewpoint_alsi_capture(raw_bytes=raw, provenance=receipt)
        self.assertEqual(metadata['incomplete_rows'], 1)
        self.assertEqual(len(eligible), 152)

    def test_fresh_alsi_hash_allowed_only_with_matching_receipt(self):
        raw = CAPTURE_PATH.read_bytes().replace(b'101,501', b'101,502', 1)
        digest = hashlib.sha256(raw).hexdigest()
        receipt = {'sha256': digest, 'byte_count': len(raw),
                   'instrument_id': 'ALSI-DEC26.EDM', 'interval_minutes': 5,
                   'recovered_into_audit_workspace_at': datetime.now(timezone.utc).isoformat()}
        metadata, bars, _ = load_viewpoint_alsi_capture(raw_bytes=raw, provenance=receipt)
        self.assertEqual(metadata['sha256'], digest)
        self.assertEqual(len(bars), 153)
        receipt['sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            load_viewpoint_alsi_capture(raw_bytes=raw, provenance=receipt)

    def test_fresh_receipted_alsi_revision_persists_without_overwriting_original(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            raw = CAPTURE_PATH.read_bytes().replace(b'101,501', b'101,502', 1)
            path = root / 'opaque-guid.csv'
            path.write_bytes(raw)
            digest = hashlib.sha256(raw).hexdigest()
            receipt = {'sha256': digest, 'byte_count': len(raw),
                       'instrument_id': 'ALSI-DEC26.EDM', 'interval_minutes': 5,
                       'recovered_into_audit_workspace_at': datetime.now(timezone.utc).isoformat()}
            Path(str(path) + '.provenance.json').write_text(json.dumps(receipt), encoding='utf-8')
            store_path = root / 'isolated.sqlite3'
            original = CAPTURE_PATH
            from project_b_viewpoint_replay import CAPTURE_RECEIPT_PATH
            ingest_verified_viewpoint_alsi_capture(path=original,
                receipt_path=CAPTURE_RECEIPT_PATH, store_path=store_path)
            result = ingest_verified_viewpoint_alsi_capture(path=path, store_path=store_path)
            self.assertFalse(result['duplicate'])
            self.assertEqual(result['source_sha256'], digest)
            self.assertTrue(ingest_verified_viewpoint_alsi_capture(
                path=path, store_path=store_path)['duplicate'])
            stored = ProjectBFuturesStore(store_path).latest_capture(
                'ALSI-DEC26.EDM', 'ALSI-DEC26.EDM')
            self.assertEqual(stored['source_sha256'], digest)

    def test_missing_chart_identity_and_almi_do_not_block_alsi_request(self):
        with tempfile.TemporaryDirectory() as folder:
            subject = collector.ViewPointCollector(SimpleNamespace(folder=Path(folder)))
            self.assertIsNone(collector._pinned_chart(SimpleNamespace(pages=[]), Path(folder), 'futures'))
            self.assertEqual(subject.collect_futures('ALMI-UNKNOWN')['state'],
                             'CONTRACT_ID_UNVERIFIED')
            queue = Path(folder) / 'viewpoint-requests'
            queue.mkdir()
            (queue / 'heartbeat').write_text(str(collector.monotonic()), encoding='utf-8')
            with patch.object(collector, 'sleep', side_effect=lambda _: None):
                # A request with no serving browser times out locally and cleans up.
                self.assertEqual(subject.collect_futures('ALSI-DEC26.EDM', timeout_seconds=0)['state'],
                                 'COLLECTOR_TIMEOUT')
            self.assertFalse(list(queue.glob('*.json')))

    def test_pinned_worksheet_and_widget_require_observed_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'viewpoint-chart-targets.json').write_text(json.dumps({
                'futures': {'worksheet_name': 'ALMI', 'worksheet_selector': '#almi-tab',
                            'widget_selector': '#Chart_73', 'widget_id_attribute': 'id',
                            'widget_id': 'Chart_73'},
            }), encoding='utf-8')
            page = MagicMock(url=collector.VIEWPOINT)
            worksheet, widget = MagicMock(), MagicMock()
            page.locator.side_effect = lambda selector: {
                '#almi-tab': worksheet, '#Chart_73': widget,
            }[selector]
            worksheet.count.return_value = 1
            worksheet.get_attribute.return_value = None
            worksheet.get_by_text.return_value.count.return_value = 1
            widget.count.return_value = 1
            widget.is_visible.return_value = True
            widget.get_attribute.return_value = 'Chart_73'
            widget.get_by_role.return_value.count.return_value = 1
            with patch.object(collector, '_activate') as activate:
                self.assertEqual(collector._pinned_chart(
                    SimpleNamespace(pages=[page]), root, 'futures'), (page, widget))
                activate.assert_called_once_with(worksheet)
            worksheet.get_by_text.return_value.count.return_value = 0
            with patch.object(collector, '_activate') as activate:
                with self.assertRaises(ValueError):
                    collector._pinned_chart(SimpleNamespace(pages=[page]), root, 'futures')
                activate.assert_not_called()

    def test_equity_target_is_collector_not_manual_shares_chart(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            base = {'worksheet_selector': '#equity-tab', 'widget_selector': '#Chart_48',
                    'widget_id_attribute': 'id', 'widget_id': 'Chart_48'}
            manifest = root / 'viewpoint-chart-targets.json'
            manifest.write_text(json.dumps({'equity': {**base, 'worksheet_name': 'SHARES'}}),
                                encoding='utf-8')
            with self.assertRaises(ValueError):
                collector._pinned_chart(SimpleNamespace(pages=[]), root, 'equity')
            manifest.write_text(json.dumps({'equity': {**base, 'worksheet_name': 'COLLECTOR'}}),
                                encoding='utf-8')
            page = MagicMock(url=collector.VIEWPOINT)
            worksheet, widget = MagicMock(), MagicMock()
            page.locator.side_effect = lambda selector: {
                '#equity-tab': worksheet, '#Chart_48': widget}[selector]
            worksheet.count.return_value = 1
            worksheet.get_attribute.return_value = None
            worksheet.get_by_text.return_value.count.return_value = 1
            widget.count.return_value = 1
            widget.is_visible.return_value = True
            widget.get_attribute.return_value = 'Chart_48'
            widget.get_by_role.return_value.count.return_value = 1
            with patch.object(collector, '_activate'):
                self.assertEqual(collector._pinned_chart(
                    SimpleNamespace(pages=[page]), root, 'equity'), (page, widget))

    def test_observed_tab_role_and_widget_id_route_without_guessed_css(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'viewpoint-chart-targets.json').write_text(json.dumps({
                'equity': {'worksheet_name': 'COLLECTOR', 'widget_id': 'Chart_48'},
            }), encoding='utf-8')
            page = MagicMock(url=collector.VIEWPOINT)
            tabs, worksheet, widget = MagicMock(), MagicMock(), MagicMock()
            page.locator.side_effect = lambda selector: {
                '#worksheetTabs': tabs, '#Chart_48': widget}[selector]
            tabs.get_by_role.return_value = worksheet
            worksheet.count.return_value = 1
            widget.count.return_value = 1
            widget.is_visible.return_value = True
            widget.get_attribute.return_value = 'Chart_48'
            widget.get_by_role.return_value.count.return_value = 1
            with patch.object(collector, '_activate'):
                self.assertEqual(collector._pinned_chart(
                    SimpleNamespace(pages=[page]), root, 'equity'), (page, widget))
            self.assertEqual(tabs.get_by_role.call_args.args, ('tab',))
            self.assertTrue(tabs.get_by_role.call_args.kwargs['name'].search('COLLECTOR Close'))
            self.assertFalse(tabs.get_by_role.call_args.kwargs['name'].search('SHARES Close'))

    def test_pinned_target_recovers_from_non_chart_worksheet(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'viewpoint-chart-targets.json').write_text(json.dumps({
                'futures': {'worksheet_name': 'ALMI', 'widget_id': 'Chart_67'},
            }), encoding='utf-8')
            page = MagicMock(url=collector.VIEWPOINT)
            page.get_by_role.return_value.first.is_visible.return_value = False
            tabs, worksheet, widget = MagicMock(), MagicMock(), MagicMock()
            page.locator.side_effect = lambda selector: {
                '#worksheetTabs': tabs, '#Chart_67': widget}[selector]
            tabs.get_by_role.return_value = worksheet
            worksheet.count.return_value = 1
            widget.count.return_value = 1
            widget.is_visible.return_value = True
            widget.get_attribute.return_value = 'Chart_67'
            widget.get_by_role.return_value.count.return_value = 1
            with patch.object(collector, '_activate') as activate:
                self.assertEqual(collector._pinned_chart(
                    SimpleNamespace(pages=[page]), root, 'futures'), (page, widget))
                activate.assert_called_once_with(worksheet)
            another = MagicMock(url=collector.VIEWPOINT)
            with self.assertRaisesRegex(ValueError, 'page identity is ambiguous'):
                collector._pinned_chart(SimpleNamespace(pages=[page, another]), root, 'futures')

    def test_playwright_pinned_target_activates_chart_from_portfolio_view(self):
        from playwright.sync_api import sync_playwright

        with tempfile.TemporaryDirectory() as folder, sync_playwright() as playwright:
            root = Path(folder)
            (root / 'viewpoint-chart-targets.json').write_text(json.dumps({
                'futures': {'worksheet_name': 'ALMI', 'widget_id': 'Chart_67'},
            }), encoding='utf-8')
            browser = playwright.chromium.launch(channel='msedge', headless=True)
            try:
                context = browser.new_context()
                page = context.new_page()
                page.route('**/*', lambda route: route.fulfill(
                    status=200, content_type='text/html', body='''
                    <div id="worksheetTabs" role="tablist">
                      <button role="tab" aria-label="Portfolio Close" aria-selected="true">Portfolio</button>
                      <button role="tab" aria-label="ALMI Close" aria-selected="false"
                        onclick="document.getElementById('Chart_67').hidden=false">ALMI</button>
                    </div>
                    <div id="Chart_67" hidden><button>Table View</button></div>
                    '''))
                page.goto(collector.VIEWPOINT, wait_until='domcontentloaded')
                self.assertFalse(page.get_by_role('button', name='Table View').is_visible())
                resolved_page, widget = collector._pinned_chart(context, root, 'futures')
                self.assertIs(resolved_page, page)
                self.assertEqual(widget.get_attribute('id'), 'Chart_67')
                self.assertTrue(page.locator('#Chart_67').is_visible())
            finally:
                browser.close()

    def test_dynamic_chart_discovery_requires_unique_visible_chart_on_named_worksheet(self):
        from playwright.sync_api import sync_playwright

        with tempfile.TemporaryDirectory() as folder, sync_playwright() as playwright:
            root = Path(folder)
            manifest = root / 'viewpoint-chart-targets.json'
            manifest.write_text(json.dumps({
                'futures': {'worksheet_name': 'ALMI', 'widget_id': 'Chart_67',
                            'allow_dynamic_discovery': True},
            }), encoding='utf-8')
            browser = playwright.chromium.launch(channel='msedge', headless=True)
            try:
                context = browser.new_context()
                page = context.new_page()
                page.route('**/*', lambda route: route.fulfill(
                    status=200, content_type='text/html', body='''
                    <div id="worksheetTabs" role="tablist">
                      <button role="tab" aria-label="SHARES Close">SHARES</button>
                      <button role="tab" aria-label="ALMI Close"
                        onclick="document.getElementById('Chart_15').hidden=false">ALMI</button>
                    </div>
                    <div id="Chart_46" hidden><button>Table View</button></div>
                    <div id="Chart_15" hidden><button>Table View</button></div>
                    <div id="Chart_16" hidden><button>Table View</button></div>
                    '''))
                page.goto(collector.VIEWPOINT, wait_until='domcontentloaded')
                _, widget = collector._pinned_chart(context, root, 'futures')
                self.assertEqual(widget.get_attribute('id'), 'Chart_15')
                page.locator('#Chart_16').evaluate('(element) => element.hidden = false')
                with self.assertRaisesRegex(ValueError, 'dynamic chart identity is ambiguous'):
                    collector._pinned_chart(context, root, 'futures')
                manifest.write_text(json.dumps({
                    'futures': {'worksheet_name': 'ALMI', 'widget_id': 'Chart_67'},
                }), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'chart-widget identity mismatch'):
                    collector._pinned_chart(context, root, 'futures')
            finally:
                browser.close()

    def test_portaled_dialog_is_used_only_when_unique(self):
        page, widget = MagicMock(), MagicMock()
        widget.get_by_role.return_value.count.return_value = 0
        global_dialog = page.get_by_role.return_value
        global_dialog.count.return_value = 1
        self.assertIs(collector._scoped_dialog(page, widget, 'Data Table'), global_dialog)
        global_dialog.count.return_value = 2
        with self.assertRaises(ValueError):
            collector._scoped_dialog(page, widget, 'Data Table')

    def test_guid_download_receipt_is_bound_to_request_and_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            service = SimpleNamespace(folder=Path(folder) / 'strategy-radar')
            service.folder.mkdir()
            store_path = Path(folder) / 'isolated' / 'project_b_futures.sqlite3'
            (service.folder / 'viewpoint-chart-targets.json').write_text(json.dumps({
                'futures': {'worksheet_name': 'ALMI', 'widget_id': 'chart-3',
                            'isolated_store_path': str(store_path)},
            }), encoding='utf-8')
            subject = collector.ViewPointCollector(service)
            raw = CAPTURE_PATH.read_bytes()
            page, root = MagicMock(), MagicMock()
            root.get_attribute.return_value = 'Chart_15'
            clocks = {'download_event_observed_at_utc': '2026-12-04T15:59:58+00:00',
                      'download_completed_at_utc': '2026-12-04T15:59:59+00:00',
                      'raw_read_at_utc': '2026-12-04T16:00:00+00:00'}
            with patch.object(collector, '_export', return_value=('530d62e6-259e-4abf-a101-7bdaf61f2b3a', raw, clocks)), \
                    patch('project_b_futures_store.ingest_verified_viewpoint_contract_capture',
                          return_value={'duplicate': False, 'ingested_at_utc': '2026-12-04T16:00:00Z'}) as ingest:
                result = subject.export_futures(page, root, {
                    'kind': 'futures', 'contract_id': 'ALSI-DEC26.EDM', 'interval_minutes': 5,
                }, request_id='f' * 32)
            saved = store_path.parent / 'source-captures' / ('f' * 32 + '.csv')
            self.assertEqual(saved.read_bytes(), raw)
            self.assertEqual(ingest.call_args.args[0].contract_id, 'ALSI-DEC26.EDM')
            self.assertEqual(ingest.call_args.kwargs['store_path'], store_path)
            receipt = json.loads(Path(str(saved) + '.provenance.json').read_text())
            self.assertEqual(receipt['request_id'], 'f' * 32)
            self.assertEqual(receipt['sha256'], hashlib.sha256(raw).hexdigest())
            self.assertEqual(receipt['contract_id'], 'ALSI-DEC26.EDM')
            self.assertEqual(receipt['widget_id'], 'Chart_15')
            self.assertEqual(receipt['displayed_expiry'], '2026-12-17')
            for field, value in clocks.items():
                self.assertEqual(receipt[field], value)
            self.assertEqual(result['state'], 'INGESTED_HISTORICAL')
            self.assertEqual(result['source_rows'], 154)
            self.assertEqual(result['download_completed_at_utc'], clocks['download_completed_at_utc'])

    def test_store_path_and_other_instrument_filename_fail_locally(self):
        with tempfile.TemporaryDirectory() as folder:
            service = SimpleNamespace(folder=Path(folder) / 'strategy-radar')
            service.folder.mkdir()
            target = service.folder / 'viewpoint-chart-targets.json'
            target.write_text(json.dumps({'futures': {'worksheet_name': 'ALMI',
                'widget_id': 'chart-3'}}))
            subject = collector.ViewPointCollector(service)
            command = {'kind': 'futures', 'contract_id': 'ALSI-DEC26.EDM', 'interval_minutes': 5}
            with patch.object(collector, '_export') as export:
                self.assertEqual(subject.export_futures(MagicMock(), MagicMock(), command,
                                 request_id='c' * 32)['state'], 'ISOLATED_FUTURES_STORE_REQUIRED')
                export.assert_not_called()
            target.write_text(json.dumps({'futures': {'worksheet_name': 'ALMI',
                'widget_id': 'chart-3',
                'isolated_store_path': str(Path(folder) / 'isolated' / 'project_b_futures.sqlite3')}}))
            with patch.object(collector, '_export', return_value=(
                    'MTN.JSE.csv', CAPTURE_PATH.read_bytes(),
                    {'raw_read_at_utc': '2026-12-04T16:00:00+00:00'})):
                with self.assertRaises(ValueError):
                    subject.export_futures(MagicMock(), MagicMock(), command,
                                           request_id='d' * 32)
            self.assertFalse(list((Path(folder) / 'isolated' / 'source-captures').glob('*')))

    def test_futures_storage_preflight_precedes_any_worksheet_navigation(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            collector_folder = root / 'strategy-radar'
            collector_folder.mkdir()
            manifest = collector_folder / 'viewpoint-chart-targets.json'
            command = {'kind': 'futures', 'contract_id': 'ALSI-DEC26.EDM',
                       'interval_minutes': 5}
            with patch.object(collector, '_pinned_chart') as pinned:
                target, result = collector._futures_target(None, collector_folder, command)
                self.assertIsNone(target)
                self.assertEqual(result['state'], 'CHART_IDENTITY_REQUIRED')
                manifest.write_text(json.dumps({'futures': {
                    'worksheet_name': 'ALMI', 'widget_id': 'Chart_67'}}), encoding='utf-8')
                target, result = collector._futures_target(None, collector_folder, command)
                self.assertIsNone(target)
                self.assertEqual(result['state'], 'ISOLATED_FUTURES_STORE_REQUIRED')
                pinned.assert_not_called()
                data = json.loads(manifest.read_text(encoding='utf-8'))
                data['futures']['isolated_store_path'] = str(collector_folder / 'intraday.sqlite3')
                manifest.write_text(json.dumps(data), encoding='utf-8')
                target, result = collector._futures_target(None, collector_folder, command)
                self.assertIsNone(target)
                self.assertEqual(result['state'], 'ISOLATED_FUTURES_STORE_REQUIRED')
                pinned.assert_not_called()
                data['futures']['isolated_store_path'] = str(root / 'isolated.sqlite3')
                manifest.write_text(json.dumps(data), encoding='utf-8')
                pinned.return_value = ('page', 'widget')
                self.assertEqual(collector._futures_target(None, collector_folder, command),
                                 (('page', 'widget'), None))
                pinned.assert_called_once_with(None, collector_folder, 'futures')
                pinned.return_value = None
                self.assertEqual(collector._futures_target(None, collector_folder, command)[1]['state'],
                                 'OST_SIGN_IN_OR_CHART_SETUP_REQUIRED')

    def test_auto_scheduler_surfaces_a_store_path_in_another_checkout(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            collector_folder = root / 'strategy-radar'
            collector_folder.mkdir()
            queue = collector_folder / 'viewpoint-requests'
            queue.mkdir()
            other_checkout = root / 'other-checkout'
            (other_checkout / '.git').mkdir(parents=True)
            store_path = other_checkout / 'runtime' / 'project-b-audit' / 'futures.sqlite3'
            (collector_folder / 'viewpoint-chart-targets.json').write_text(json.dumps({
                'futures': {
                    'isolated_store_path': str(store_path),
                    'auto_futures_contracts': ['ALSI-DEC26.EDM'],
                },
            }), encoding='utf-8')
            subject = collector.ViewPointCollector(SimpleNamespace(folder=collector_folder))
            with self.assertRaisesRegex(ValueError, 'ISOLATED_FUTURES_STORE_REQUIRED'):
                subject._schedule_futures(
                    queue, datetime.fromisoformat('2026-12-07T07:05:20+00:00'))

    def test_registered_almi_is_exported_and_ingested_with_isolated_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            service = SimpleNamespace(folder=Path(folder) / 'strategy-radar')
            service.folder.mkdir()
            store_path = Path(folder) / 'isolated' / 'project_b_futures.sqlite3'
            (service.folder / 'viewpoint-chart-targets.json').write_text(json.dumps({
                'futures': {'worksheet_name': 'ALMI', 'widget_id': 'Chart_15',
                            'isolated_store_path': str(store_path)},
            }), encoding='utf-8')
            raw = (b'Date,Open,High,Low,Close,% Change,% Change vs Average,Volume\n'
                   b'2026-12-04T10:45:00Z,100,102,99,101,0,0,4\n')
            root = MagicMock()
            root.get_attribute.return_value = 'Chart_15'
            with patch.object(collector, '_export', return_value=(
                    'a' * 32 + '.csv', raw, {'raw_read_at_utc': '2026-12-04T16:00:00+00:00'})), \
                    patch('project_b_futures_store.ingest_verified_viewpoint_contract_capture',
                          return_value={'duplicate': False, 'ingested_at_utc':
                                        '2026-12-04T16:01:00Z'}) as ingest:
                result = collector.ViewPointCollector(service).export_futures(
                    MagicMock(), root, {'kind': 'futures',
                    'contract_id': 'ALSIMN-DEC26.EDM', 'interval_minutes': 5},
                    request_id='a' * 32)
            self.assertEqual(result['state'], 'INGESTED_HISTORICAL')
            self.assertEqual(result['contract_id'], 'ALSIMN-DEC26.EDM')
            self.assertEqual(result['raw_read_at_utc'], '2026-12-04T16:00:00+00:00')
            self.assertEqual(Path(result['capture_path']).read_bytes(), raw)
            receipt = json.loads(Path(result['capture_path'] + '.provenance.json').read_text())
            self.assertEqual(receipt['displayed_expiry'], '2026-12-17')
            self.assertEqual(receipt['widget_id'], 'Chart_15')
            self.assertFalse(store_path.exists())
            ingest.assert_called_once()


if __name__ == '__main__':
    unittest.main()
