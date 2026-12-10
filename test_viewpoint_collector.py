"""Collector regressions without broker access or a signed-in browser."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from types import SimpleNamespace
from contextlib import closing
import json
import sqlite3
import unittest
from unittest.mock import MagicMock, patch

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from application.strategy_radar import viewpoint_collector as collector


class DownloadEvent:
    """Model an event that can arrive even when the click times out."""
    def __init__(self, download=None):
        self.download = download

    @property
    def value(self):
        if self.download is None:
            raise PlaywrightTimeoutError('No download event arrived')
        return self.download

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if exc_type is None:
            self.value
        return False


class ViewPointCollectorTests(unittest.TestCase):
    def test_browser_close_diagnostics_store_only_sanitized_host_and_stage(self):
        with TemporaryDirectory() as folder:
            page = SimpleNamespace(
                url='https://user:secret@viewpoint.iress.co.za/private/path?token=secret#secret')
            self.assertTrue(collector._record_browser_event(
                folder, event='PAGE_CLOSED', stage='OST launch',
                page_host=collector._safe_browser_page_host(page),
                cleanup_started=False))
            record = json.loads(
                (Path(folder) / 'viewpoint-browser-events.jsonl')
                .read_text(encoding='utf-8').splitlines()[0])
            self.assertEqual(record['event'], 'PAGE_CLOSED')
            self.assertEqual(record['stage'], 'OST launch')
            self.assertEqual(record['page_host'], 'viewpoint.iress.co.za')
            self.assertFalse(record['cleanup_started'])
            serialized = json.dumps(record)
            for secret in ('user', 'secret', 'private/path', 'token'):
                self.assertNotIn(secret, serialized)

    def test_ost_navigation_timeout_keeps_committed_broker_page_open(self):
        page = MagicMock()
        page.goto.side_effect = PlaywrightTimeoutError('DOM did not finish')
        page.is_closed.return_value = False
        page.url = 'https://securities.standardbank.co.za/ost/login'

        state = collector._open_ost_login_page(page)

        self.assertEqual(state, 'AUTHENTICATION_PENDING')
        page.goto.assert_called_once_with(
            collector.OST, wait_until='commit', timeout=15000)

    def test_ost_navigation_timeout_does_not_keep_closed_or_placeholder_page(self):
        page = MagicMock()
        page.goto.side_effect = PlaywrightTimeoutError('navigation timed out')
        page.is_closed.return_value = False
        page.url = 'about:blank'

        with self.assertRaises(PlaywrightTimeoutError):
            collector._open_ost_login_page(page)

    def test_timeout_keeps_completed_symbol_receipt(self):
        with TemporaryDirectory() as folder:
            worker = collector.ViewPointCollector(SimpleNamespace(folder=Path(folder)))
            worker.profile.mkdir()
            (worker.profile / 'Local State').touch()
            queue = Path(folder) / 'viewpoint-requests'
            queue.mkdir()
            (queue / 'heartbeat').write_text('1000')
            receipt = dict(instruments={'MTN': 'IMPORTED'}, evidence={'MTN': {'sha256': 'a'*64}})

            def partial(path, command):
                path.touch()
                path.with_suffix('.partial').write_text(json.dumps(receipt))

            with patch.object(collector, 'monotonic', side_effect=[1000, 1000, 1200]), \
                    patch.object(collector, 'atomic_json', side_effect=partial):
                result = worker.collect([{'instrument': 'MTN'}])
            self.assertEqual(result, dict(receipt, state='COLLECTOR_TIMEOUT'))
            self.assertEqual([x.name for x in queue.iterdir()], ['heartbeat'])

    def test_blank_previous_chart_does_not_block_next_symbol(self):
        with TemporaryDirectory() as folder:
            worker = collector.ViewPointCollector(SimpleNamespace(folder=Path(folder)))
            page = MagicMock()
            page.get_by_role.return_value.is_visible.return_value = False
            page.get_by_role.return_value.wait_for.side_effect = PlaywrightTimeoutError('blank')
            with patch.object(collector, 'mappings', return_value={'MTN':'MTN'}), \
                    patch.object(collector, '_export', side_effect=ValueError('fixture')) as export:
                worker.export_watches(page, [{'instrument':'MTN'}])
            export.assert_called_once_with(page, 'MTN.JSE')

    def test_setup_enables_browser_sandbox(self):
        with TemporaryDirectory() as folder:
            service = SimpleNamespace(folder=Path(folder))
            playwright = MagicMock()
            browser = playwright.__enter__.return_value
            context = browser.chromium.launch_persistent_context.return_value
            context.pages = [MagicMock()]
            with patch('application.strategy_radar.service.RadarService', return_value=service), \
                    patch('playwright.sync_api.sync_playwright', return_value=playwright), \
                    patch.object(collector, 'process_lock'), \
                    patch.object(collector, '_wait_for_ost_launch', return_value=False), \
                    patch('builtins.print'):
                self.assertEqual(collector.setup(), 1)
            self.assertTrue(browser.chromium.launch_persistent_context.call_args.kwargs['chromium_sandbox'])
            context.close.assert_called_once_with()

    def test_maintenance_restart_does_not_open_an_unauthenticated_broker_session(self):
        with TemporaryDirectory() as folder:
            service = SimpleNamespace(folder=Path(folder))
            collector.write_maintenance_marker(Path(folder), {
                'schema': 'viewpoint-maintenance-v1',
                'phase': 'RESTARTING',
                'state': 'RESTARTING',
            })
            playwright = MagicMock()
            browser = playwright.__enter__.return_value
            context = browser.chromium.launch_persistent_context.return_value
            context.pages = [MagicMock()]
            with patch('application.strategy_radar.service.RadarService', return_value=service), \
                    patch('playwright.sync_api.sync_playwright', return_value=playwright), \
                    patch.object(collector, 'process_lock'), \
                    patch.object(collector, '_wait_for_ost_launch') as launch, \
                    patch('builtins.print'):
                self.assertEqual(collector.setup(), 1)
            self.assertEqual(context.pages[0].goto.call_count, 1)
            self.assertEqual(
                context.pages[0].goto.call_args.args[0],
                collector.VIEWPOINT,
            )
            launch.assert_not_called()
            self.assertEqual(
                collector.read_maintenance_marker(Path(folder))['phase'],
                'AUTHENTICATION_REQUIRED',
            )
            context.close.assert_called_once_with()

    def test_maintenance_blocks_new_equity_and_futures_requests(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            service = SimpleNamespace(folder=root)
            worker = collector.ViewPointCollector(service)
            worker.profile.mkdir()
            (worker.profile / 'Local State').touch()
            queue = root / 'viewpoint-requests'
            queue.mkdir()
            (queue / 'heartbeat').write_text(str(collector.monotonic()))
            collector.write_maintenance_marker(root, {
                'schema': 'viewpoint-maintenance-v1',
                'phase': 'REQUESTED',
                'state': 'REQUESTED',
            })

            with patch('instrument_universe.eligible_watches',
                       return_value=[{'instrument': 'MTN'}]):
                equity = worker.collect([{'instrument': 'MTN'}])
            futures = worker.collect_futures('ALSI-DEC26.EDM')

            self.assertEqual(equity['state'], 'COLLECTOR_MAINTENANCE')
            self.assertEqual(futures['state'], 'COLLECTOR_MAINTENANCE')
            self.assertEqual([path.name for path in queue.iterdir()], ['heartbeat'])

    def test_manual_futures_request_uses_native_thirty_minute_interval(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            service = SimpleNamespace(folder=root)
            worker = collector.ViewPointCollector(service)
            queue = root / 'viewpoint-requests'
            queue.mkdir()
            (queue / 'heartbeat').write_text(str(collector.monotonic()))
            submitted = {}

            def reject_after_capture(_queue, _request, command):
                submitted.update(command)
                return {'state': 'TEST_CAPTURED'}

            with patch.object(worker, '_enqueue_request', side_effect=reject_after_capture):
                result = worker.collect_futures('ALSIMN-DEC26.EDM')

            self.assertEqual(result['state'], 'TEST_CAPTURED')
            self.assertEqual(submitted['kind'], 'futures')
            self.assertEqual(submitted['contract_id'], 'ALSIMN-DEC26.EDM')
            self.assertEqual(submitted['interval_minutes'], 30)

    def test_maintenance_drains_previously_admitted_request(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            service = SimpleNamespace(folder=root, root=root)
            worker = collector.ViewPointCollector(service)
            queue = root / 'viewpoint-requests'
            queue.mkdir()
            request = queue / ('a' * 32 + '.json')
            request.write_text(json.dumps({'kind': 'portfolio'}), encoding='utf-8')
            collector.write_maintenance_marker(root, {
                'schema': 'viewpoint-maintenance-v1',
                'phase': 'REQUESTED',
                'state': 'REQUESTED',
            })
            worker.collect_portfolio = MagicMock(return_value={'state': 'UNAVAILABLE'})
            context = SimpleNamespace(pages=[MagicMock()])

            self.assertEqual(worker.serve(context), 'MAINTENANCE_REQUESTED')
            worker.collect_portfolio.assert_called_once_with(context)
            marker = collector.read_maintenance_marker(root)
            self.assertEqual(marker['state'], 'RELEASED')

    def test_normal_activation_does_not_send_duplicate_keyboard_input(self):
        control = MagicMock()
        collector._activate(control)
        control.click.assert_called_once_with(no_wait_after=True)
        control.focus.assert_not_called()
        control.press.assert_not_called()

    def test_click_timeout_falls_back_to_focused_keyboard_activation(self):
        control = MagicMock()
        control.click.side_effect = PlaywrightTimeoutError('Click timed out')
        collector._activate(control, key='Space')
        control.focus.assert_called_once_with()
        control.press.assert_called_once_with('Space', no_wait_after=True)

    def test_download_event_survives_click_timeout_without_second_activation(self):
        page, dialog = MagicMock(), MagicMock()
        download = MagicMock()
        page.expect_download.return_value = DownloadEvent(download)
        button = dialog.get_by_role.return_value
        button.click.side_effect = PlaywrightTimeoutError('Navigation wait timed out')

        self.assertIs(collector._download_table(page, dialog), download)
        button.press.assert_not_called()
        self.assertEqual(page.expect_download.call_count, 1)

    def test_missing_download_uses_one_keyboard_retry(self):
        page, dialog = MagicMock(), MagicMock()
        download = MagicMock()
        page.expect_download.side_effect = [DownloadEvent(), DownloadEvent(download)]
        button = dialog.get_by_role.return_value
        button.click.side_effect = PlaywrightTimeoutError('Click timed out')

        self.assertIs(collector._download_table(page, dialog), download)
        button.focus.assert_called_once_with()
        button.press.assert_called_once_with('Enter', no_wait_after=True)
        self.assertEqual(page.expect_download.call_count, 2)

    def test_absent_download_fails_instead_of_claiming_an_export(self):
        page, dialog = MagicMock(), MagicMock()
        page.expect_download.side_effect = [DownloadEvent(), DownloadEvent()]
        dialog.get_by_role.return_value.click.side_effect = PlaywrightTimeoutError('Click timed out')

        with self.assertRaises(PlaywrightTimeoutError):
            collector._download_table(page, dialog)
        self.assertEqual(page.expect_download.call_count, 2)

    def export_page(self):
        page, dialog, chart = MagicMock(), MagicMock(), MagicMock()
        dialog.is_visible.return_value = False
        dialog.get_by_role.return_value.count.return_value = 1
        chart.is_visible.return_value = True

        def role(role_name, **kwargs):
            if role_name == 'dialog':
                return dialog
            if role_name == 'img':
                return chart
            return MagicMock()

        page.get_by_role.side_effect = role
        return page

    def test_native_filename_and_guid_storage_path_preserve_csv_bytes(self):
        with TemporaryDirectory() as folder:
            artifact = Path(folder) / '85409101-01d5-424d-846a-0d7bde804e8d'
            raw = b'"Date","Open","High","Low","Close","Volume"\n'
            artifact.write_bytes(raw)
            download = MagicMock()
            download.suggested_filename = 'MTN.JSE (20261113171000000 _ 20261112105000000).csv'
            download.path.return_value = artifact
            with patch.object(collector, '_download_table', return_value=download):
                name, retained = collector._export(self.export_page(), 'MTN.JSE')
            self.assertEqual(name, download.suggested_filename)
            self.assertEqual(retained, raw)

    def test_export_rejects_another_symbols_native_filename(self):
        download = MagicMock()
        download.suggested_filename = 'VOD.JSE (20261113171000000 _ 20261112105000000).csv'
        with patch.object(collector, '_download_table', return_value=download):
            with self.assertRaises(collector.ExportFailure) as raised:
                collector._export(self.export_page(), 'MTN.JSE')
        self.assertEqual(raised.exception.detail['stage'], 'verify native filename')
        download.path.assert_not_called()

    def test_futures_export_selects_thirty_minute_interval(self):
        with TemporaryDirectory() as folder:
            page = MagicMock()
            data_dialog, search, chart = MagicMock(), MagicMock(), MagicMock()
            data_dialog.is_visible.return_value = False
            search.is_visible.return_value = False
            chart.is_visible.return_value = False
            class SearchInput:
                def __init__(self):
                    self.value = 'ALSIMN-DEC26.EDM'
                    self.selected = False
                    self.keys = []

                def focus(self):
                    pass

                def press(self, key):
                    self.keys.append(key)
                    if key == 'Control+A':
                        self.selected = True
                    elif key == 'Backspace' and self.selected:
                        self.value = ''

                def input_value(self):
                    return self.value

                def press_sequentially(self, text):
                    self.value += text

            field, results, result_item = SearchInput(), MagicMock(), MagicMock()
            search.get_by_role.side_effect = lambda role, **kwargs: {
                'combobox': field, 'list': results,
            }[role]
            results.get_by_text.return_value = result_item
            periodicity, thirty_minutes, security_search, table_view = (
                MagicMock(), MagicMock(), MagicMock(), MagicMock())
            controls = {
                ('img', None): chart,
                ('button', 'Security Search'): security_search,
                ('button', 'Periodicity'): periodicity,
                ('menuitem', '30 Min'): thirty_minutes,
                ('button', 'Table View'): table_view,
            }

            def get_by_role(role, **kwargs):
                if role == 'img':
                    return chart
                return controls.get((role, kwargs.get('name')), MagicMock())

            page.get_by_role.side_effect = get_by_role
            volume = MagicMock()
            volume.is_visible.return_value = True
            heading = MagicMock()
            data_dialog.get_by_role.side_effect = lambda role, **kwargs: {
                'heading': heading, 'columnheader': volume,
            }[role]
            capture = Path(folder) / 'capture.csv'
            capture.write_bytes(b'Date,Open,High,Low,Close,Volume\n')
            download = MagicMock(suggested_filename='capture.csv')
            download.path.return_value = capture

            with patch.object(collector, '_scoped_dialog', side_effect=[data_dialog, search]), \
                    patch.object(collector, '_download_table', return_value=download):
                collector._export(page, 'ALSIMN-DEC26.EDM', futures=True)

            self.assertEqual(field.keys, ['Control+A', 'Backspace'])
            self.assertEqual(field.value, 'ALSIMN-DEC26.EDM')
            periodicity.click.assert_called_once_with(no_wait_after=True)
            thirty_minutes.click.assert_called_once_with(no_wait_after=True)
            self.assertEqual(chart.wait_for.call_count, 2)

    def test_delayed_volume_header_does_not_toggle_enabled_columns(self):
        page = self.export_page()
        dialog = page.get_by_role('dialog', name='Data Table')
        volume, switch = MagicMock(), MagicMock()
        volume.is_visible.return_value = False
        switch.get_attribute.return_value = 'true'
        dialog.get_by_role.side_effect = lambda role, **kwargs: {
            'columnheader': volume, 'switch': switch,
        }.get(role, MagicMock())
        download = MagicMock(suggested_filename='invalid.csv')
        with patch.object(collector, '_download_table', return_value=download):
            with self.assertRaises(collector.ExportFailure):
                collector._export(page, 'MTN.JSE')
        switch.click.assert_not_called()
        self.assertEqual([call.kwargs['timeout'] for call in volume.wait_for.call_args_list], [1500, 5000])

        from playwright.sync_api import TimeoutError
        volume.wait_for.reset_mock(side_effect=True)
        volume.wait_for.side_effect = [TimeoutError('header missing'), None]
        with patch('playwright.sync_api.expect') as expect, \
                patch.object(collector, '_download_table', return_value=download):
            with self.assertRaises(collector.ExportFailure):
                collector._export(page, 'MTN.JSE')
        expect.assert_called_once_with(switch)
        expect.return_value.to_have_attribute.assert_called_once_with('aria-checked', 'false', timeout=2500)
        self.assertEqual(switch.click.call_count, 2)

    def test_successful_collection_retains_raw_bytes_and_native_lineage(self):
        raw = (b'"Date","Open","High","Low","Close","Volume"\n'
               b'"2026-11-13T14:40:00.000Z","23450","23460","23440","23455","12345"\n')
        name = 'MTN.JSE (20261113164000000 _ 20261113164000000).csv'
        with TemporaryDirectory() as folder:
            service = SimpleNamespace(folder=Path(folder) / 'strategy-radar')
            subject = collector.ViewPointCollector(service)
            with patch.object(collector, 'mappings', return_value={'MTN': 'MTN'}), \
                    patch.object(collector, '_export', return_value=(name, raw)):
                result = subject.export_watches(self.export_page(), [{'instrument': 'MTN'}])
                repeated = subject.export_watches(self.export_page(), [{'instrument': 'MTN'}])
            rows = collector.IntradayCache(service.folder / 'intraday.sqlite3').read('MTN')
            self.assertEqual(result['instruments'], {'MTN': 'IMPORTED'})
            self.assertEqual(repeated['instruments'], {'MTN': 'ALREADY_RETAINED'})
            self.assertEqual(len(rows), 1)
            digest = sha256(raw).hexdigest()
            self.assertEqual(rows[0]['source_raw_sha256'], digest)
            self.assertEqual(rows[0]['interval_minutes'], 5)
            self.assertEqual(rows[0]['fields']['volume'], '12345')
            self.assertEqual(json.loads(rows[0]['raw_payload'])['file_name'], name)
            self.assertEqual(result['evidence']['MTN']['sha256'], digest)
            self.assertEqual(repeated['evidence']['MTN']['received_at'], result['evidence']['MTN']['received_at'])
            self.assertEqual(result['evidence']['MTN']['latest_bar_end'], '2026-11-13T14:45:00+00:00')
            with closing(sqlite3.connect(service.folder / 'intraday.sqlite3')) as database:
                self.assertEqual(database.execute('SELECT data FROM raw_responses WHERE digest=?',
                                                 (digest,)).fetchone()[0], raw)

    def test_same_export_promotes_only_newly_completed_bar(self):
        from datetime import datetime, timezone

        raw = (b'Date,Open,High,Low,Close,Volume\n'
               b'2026-11-13T14:40:00.000Z,23450,23460,23440,23455,12345\n'
               b'2026-11-13T14:45:00.000Z,23455,23465,23440,23460,12345\n')
        name = 'MTN.JSE (20261113164500000 _ 20261113164000000).csv'
        with TemporaryDirectory() as folder:
            subject = collector.ViewPointCollector(SimpleNamespace(folder=Path(folder)))
            with patch.object(collector, 'mappings', return_value={'MTN': 'MTN'}), \
                    patch.object(collector, '_export', return_value=(name, raw)), \
                    patch.object(collector, 'datetime') as clock:
                clock.now.side_effect = [datetime(2026, 11, 13, 14, minute, tzinfo=timezone.utc)
                                         for minute in (46, 51, 51)]
                for expected in ('IMPORTED', 'IMPORTED', 'ALREADY_RETAINED'):
                    result = subject.export_watches(self.export_page(), [{'instrument': 'MTN'}])
                    self.assertEqual(result['instruments']['MTN'], expected)
            rows = collector.IntradayCache(subject.service.folder / 'intraday.sqlite3').read('MTN')
            self.assertEqual(len(rows), 3)
            self.assertEqual(sum(not row['provisional'] for row in rows), 2)

    def test_retention_failure_does_not_prevent_benchmark_collection(self):
        raw = (b'"Date","Open","High","Low","Close","Volume"\n'
               b'"2026-11-13T14:40:00.000Z","23450","23460","23440","23455","12345"\n')
        with TemporaryDirectory() as folder:
            subject = collector.ViewPointCollector(SimpleNamespace(folder=Path(folder)))
            cache = MagicMock()
            cache.read.return_value = []
            cache.put_batch.side_effect = [sqlite3.OperationalError('database is locked'), ['retained']]
            def export(page, symbol):
                return f'{symbol} (20261113164000000 _ 20261113164000000).csv', raw
            with patch.object(collector, 'mappings', return_value={'MTN': 'MTN', 'ETF_STX40': 'STX40'}), \
                    patch.object(collector, '_export', side_effect=export), \
                    patch.object(collector, 'IntradayCache', return_value=cache), \
                    patch('builtins.print'):
                result = subject.export_watches(self.export_page(),
                    [{'instrument': 'MTN', 'benchmark': 'ETF_STX40'}])
            self.assertEqual(result['state'], 'CHECKED')
            self.assertEqual(result['instruments'], {'MTN': 'EXPORT_UNAVAILABLE', 'ETF_STX40': 'IMPORTED'})
            self.assertEqual(result['errors']['MTN']['stage'], 'retain evidence')
            self.assertEqual(result['errors']['MTN']['error'], 'OperationalError')
            self.assertEqual(cache.put_batch.call_count, 2)

    def collect_responses(self, responses):
        """Run the actual queue client against immediate local fake responses."""
        requests = []
        with TemporaryDirectory() as folder:
            subject = collector.ViewPointCollector(SimpleNamespace(folder=Path(folder)))
            subject.profile.mkdir()
            (subject.profile / 'Local State').write_text('{}', encoding='utf-8')
            queue = Path(folder) / 'viewpoint-requests'
            queue.mkdir()
            (queue / 'heartbeat').write_text('1000', encoding='utf-8')
            pending = iter(responses)

            def deliver(path, payload):
                requests.append(payload['watches'])
                path.write_text(json.dumps(payload), encoding='utf-8')
                path.with_suffix('.result').write_text(json.dumps(next(pending)), encoding='utf-8')

            with patch.object(collector, 'monotonic', return_value=1000), \
                    patch.object(collector, 'atomic_json', side_effect=deliver), \
                    patch.object(collector, 'sleep') as wait:
                result = subject.collect([{'instrument': 'MTN', 'benchmark': 'ETF_STX40'}])
            wait.assert_not_called()
            self.assertEqual([path.name for path in queue.iterdir()], ['heartbeat'])
        return result, requests

    def test_symbol_timeout_retries_only_failed_benchmark_and_preserves_success(self):
        first = {'state': 'CHECKED',
                 'instruments': {'MTN': 'IMPORTED', 'ETF_STX40': 'EXPORT_UNAVAILABLE'},
                 'errors': {'ETF_STX40': {'stage': 'verify five minute symbol', 'error': 'TimeoutError'}},
                 'evidence': {'MTN': {'sha256': 'mtn-hash'}}}
        second = {'state': 'CHECKED', 'instruments': {'ETF_STX40': 'IMPORTED'},
                  'errors': {}, 'evidence': {'ETF_STX40': {'sha256': 'benchmark-hash'}}}
        result, requests = self.collect_responses([first, second])
        self.assertEqual(requests, [[{'instrument': 'MTN', 'benchmark': 'ETF_STX40'}],
                                    [{'instrument': 'ETF_STX40'}]])
        self.assertEqual(result['instruments'], {'MTN': 'IMPORTED', 'ETF_STX40': 'IMPORTED'})
        self.assertEqual(result['evidence'], {'MTN': {'sha256': 'mtn-hash'},
                                              'ETF_STX40': {'sha256': 'benchmark-hash'}})
        self.assertEqual(result['errors'], {})
        self.assertEqual(result['attempts'], [first, second])

    def test_download_and_database_failures_do_not_retry(self):
        for stage, error in [('download table', 'TimeoutError'), ('retain evidence', 'OperationalError')]:
            with self.subTest(stage=stage):
                first = {'state': 'CHECKED', 'instruments': {'MTN': 'EXPORT_UNAVAILABLE'},
                         'errors': {'MTN': {'stage': stage, 'error': error}}, 'evidence': {}}
                result, requests = self.collect_responses([first])
                self.assertEqual(result, first)
                self.assertEqual(len(requests), 1)

    def test_failed_symbol_retry_retains_first_error_evidence_and_cleans_queue(self):
        first = {'state': 'CHECKED',
                 'instruments': {'MTN': 'IMPORTED', 'ETF_STX40': 'EXPORT_UNAVAILABLE'},
                 'errors': {'ETF_STX40': {'stage': 'verify five minute symbol', 'error': 'TimeoutError'}},
                 'evidence': {'MTN': {'sha256': 'mtn-hash'}}}
        second = {'state': 'COLLECTOR_TIMEOUT', 'instruments': {}}
        result, requests = self.collect_responses([first, second])
        self.assertEqual(len(requests), 2)
        self.assertEqual(result['retry_state'], 'COLLECTOR_TIMEOUT')
        self.assertEqual(result['instruments'], first['instruments'])
        self.assertEqual(result['evidence'], first['evidence'])
        self.assertEqual(result['errors'], first['errors'])
        self.assertEqual(result['attempts'], [first, second])

    def test_multiple_symbol_failures_recover_sequentially_after_reselect_timeout(self):
        symbol_error = {'stage': 'verify five minute symbol', 'error': 'TimeoutError'}
        first = {'state': 'CHECKED',
                 'instruments': {'MTN': 'EXPORT_UNAVAILABLE', 'ETF_STX40': 'EXPORT_UNAVAILABLE'},
                 'errors': {'MTN': symbol_error, 'ETF_STX40': symbol_error}, 'evidence': {}}
        reselect = {'state': 'CHECKED', 'instruments': {'MTN': 'EXPORT_UNAVAILABLE'},
                    'errors': {'MTN': symbol_error}, 'evidence': {}}
        mtn = {'state': 'CHECKED', 'instruments': {'MTN': 'IMPORTED'},
               'errors': {}, 'evidence': {'MTN': {'sha256': 'mtn-hash'}}}
        benchmark = {'state': 'CHECKED', 'instruments': {'ETF_STX40': 'ALREADY_RETAINED'},
                     'errors': {}, 'evidence': {'ETF_STX40': {'sha256': 'benchmark-hash'}}}

        result, requests = self.collect_responses([first, reselect, mtn, benchmark])
        self.assertEqual(requests, [[{'instrument': 'MTN', 'benchmark': 'ETF_STX40'}],
                                    [{'instrument': 'MTN'}], [{'instrument': 'MTN'}],
                                    [{'instrument': 'ETF_STX40'}]])
        self.assertEqual(result['instruments'], {'MTN': 'IMPORTED', 'ETF_STX40': 'ALREADY_RETAINED'})
        self.assertEqual(result['errors'], {})
        self.assertEqual(result['evidence'], {'MTN': {'sha256': 'mtn-hash'},
                                              'ETF_STX40': {'sha256': 'benchmark-hash'}})
        self.assertEqual(result['attempts'], [first, reselect, mtn, benchmark])


if __name__ == '__main__':
    unittest.main()
