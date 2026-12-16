"""Collector regressions without broker access or a signed-in browser."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from types import SimpleNamespace
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
import sqlite3
import unittest
from unittest.mock import MagicMock, patch

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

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
    def setUp(self):
        # Collector setup tests use their mocked browser fixtures; never attach
        # the test runner to the developer's live Edge profile.
        self.edge_config_patch = patch.object(
            collector, 'load_edge_connection_config', return_value=None)
        self.edge_config_patch.start()
        self.addCleanup(self.edge_config_patch.stop)
        attach_only = patch.dict(collector.environ, {'JSE_VIEWPOINT_ATTACH_EXISTING_ONLY': '0'})
        attach_only.start()
        self.addCleanup(attach_only.stop)

    def test_attached_edge_profile_context_is_never_closed_by_collector(self):
        context = MagicMock()

        collector._close_owned_browser_context(
            context, attached_to_existing_browser=True)

        context.close.assert_not_called()

    def test_attached_edge_defers_download_canary_until_first_csv_request(self):
        context = SimpleNamespace(pages=[SimpleNamespace(
            url='https://viewpoint.iress.co.za/st')])
        browser = SimpleNamespace(version='158.0.4370.61', contexts=[context])
        connect = MagicMock(return_value=browser)
        playwright = SimpleNamespace(chromium=SimpleNamespace(
            connect_over_cdp=connect))
        connection = {'source': 'edge-active-port'}
        with (
            TemporaryDirectory() as folder,
            patch.object(collector, 'edge_endpoint_info',
                         return_value=('CDP_READY', 'ws://127.0.0.1/devtools/browser/test')),
            patch.object(collector, 'edge_wait_seconds', return_value=35949),
            patch.object(collector, 'edge_download_canary', return_value=None),
            patch('scripts.viewpoint_edge_download_canary.verify_attached_download_canary') as verify,
        ):
            attached_browser, selected = collector._attach_existing_edge(playwright, connection)
            verify.assert_not_called()
            collector._verify_attached_csv_downloads(selected, attached_browser, folder, connection)

        self.assertIs(attached_browser, browser)
        self.assertIs(selected, context)
        connect.assert_called_once_with(
            'ws://127.0.0.1/devtools/browser/test', no_defaults=True, timeout=35949000)
        verify.assert_called_once()
        self.assertIs(verify.call_args.args[0], context)
        self.assertIs(verify.call_args.args[1], browser)
        self.assertEqual(verify.call_args.args[2], folder)
        self.assertEqual(
            verify.call_args.kwargs['browser_version'], 'Edg/158.0.4370.61')
        self.assertIs(verify.call_args.kwargs['config'], connection)

    def test_attach_only_cannot_launch_after_endpoint_disappears(self):
        with (
            TemporaryDirectory() as folder,
            patch.dict(collector.environ, {'JSE_VIEWPOINT_ATTACH_EXISTING_ONLY': '1'}),
        ):
            service = SimpleNamespace(folder=Path(folder))
            with (
                patch('application.strategy_radar.service.RadarService', return_value=service),
                patch('playwright.sync_api.sync_playwright') as playwright,
                patch('builtins.print'),
            ):
                self.assertEqual(collector.setup(), 1)
            chromium = playwright.return_value.__enter__.return_value.chromium
            chromium.launch_persistent_context.assert_not_called()
            chromium.connect_over_cdp.assert_not_called()
            lifecycle = json.loads((service.folder / 'viewpoint-collector-lifecycle.json').read_text())
            self.assertEqual(lifecycle['exit_reason'], 'CDP_ENDPOINT_UNAVAILABLE')

    def test_attach_timeout_records_stage_and_error_without_browser_fallback(self):
        with TemporaryDirectory() as folder:
            service = SimpleNamespace(folder=Path(folder))
            lifecycle = service.folder / 'viewpoint-collector-lifecycle.json'

            def timeout(*args, **kwargs):
                connecting = json.loads(lifecycle.read_text())
                self.assertEqual(connecting['state'], 'STARTING')
                self.assertEqual(connecting['stage'], 'attach to the configured Edge profile')
                deadline = datetime.fromisoformat(connecting['edge_attach_deadline_utc'])
                recorded = datetime.fromisoformat(connecting['recorded_at_utc'])
                self.assertAlmostEqual((deadline - recorded).total_seconds(),
                                       kwargs['timeout'] / 1000, delta=2)
                raise PlaywrightTimeoutError('approval timed out')

            with (
                patch('application.strategy_radar.service.RadarService', return_value=service),
                patch('playwright.sync_api.sync_playwright') as playwright,
                patch.object(collector, 'load_edge_connection_config', return_value={}),
                patch.object(collector, 'edge_endpoint_info', return_value=('CDP_READY', 'local')),
                patch('builtins.print'),
            ):
                chromium = playwright.return_value.__enter__.return_value.chromium
                chromium.connect_over_cdp.side_effect = timeout
                self.assertEqual(collector.setup(), 1)
            chromium.launch_persistent_context.assert_not_called()
            chromium.connect_over_cdp.assert_called_once()
            exited = json.loads(lifecycle.read_text())
            self.assertEqual(exited['exit_reason'], 'COLLECTOR_ERROR')
            self.assertEqual(exited['error_type'], 'CDP_ATTACH_TIMEOUT')
            self.assertNotIn('edge_attach_deadline_utc', exited)
            self.assertEqual(exited['broker_authentication_state'], 'UNVERIFIED')

    @staticmethod
    def _attached_ost():
        from application.strategy_radar.ost_portfolio import MENU
        context, page, frame = MagicMock(), MagicMock(), MagicMock()
        context.browser.contexts = [context]
        context.pages = [page]
        page.frames = [frame]
        page.url = collector.OST
        page.is_closed.return_value = False
        page.locator.return_value.count.return_value = 0
        frame.url = 'https://securities.standardbank.co.za' + MENU
        frame.locator.return_value.count.return_value = 0
        return context, page

    def test_existing_ost_sign_in_is_observed_on_one_socket_then_serves_without_viewpoint(self):
        with TemporaryDirectory() as folder:
            service = SimpleNamespace(folder=Path(folder))
            lifecycle = service.folder / 'viewpoint-collector-lifecycle.json'
            context, page = self._attached_ost()
            page.locator.return_value.count.return_value = 1

            def finish_sign_in(_):
                self.assertEqual(json.loads(lifecycle.read_text())['state'], 'AUTHENTICATION_REQUIRED')
                page.locator.return_value.count.return_value = 0

            def check_session(active_context, **options):
                self.assertIs(active_context, context)
                self.assertIs(options['attached_page'], page)
                current = json.loads(lifecycle.read_text())
                self.assertEqual(current['state'], 'OST_SESSION_VERIFIED')
                self.assertEqual(current['broker_authentication_state'], 'OST_SESSION_VERIFIED_AT_STARTUP')

            page.wait_for_timeout.side_effect = finish_sign_in
            with (
                patch('application.strategy_radar.service.RadarService', return_value=service),
                patch('playwright.sync_api.sync_playwright') as playwright,
                patch.object(collector, 'load_edge_connection_config', return_value={}),
                patch.object(collector, 'edge_endpoint_info', return_value=('CDP_READY', 'local')),
                patch.object(collector.ViewPointCollector, 'serve', side_effect=check_session) as serve,
                patch.object(collector, '_verify_attached_csv_downloads') as verify,
                patch.object(collector, '_restore_viewpoint_session') as restore,
            ):
                chromium = playwright.return_value.__enter__.return_value.chromium
                chromium.connect_over_cdp.return_value = context.browser
                self.assertEqual(collector.setup(), 0)
            chromium.connect_over_cdp.assert_called_once()
            chromium.launch_persistent_context.assert_not_called()
            page.wait_for_timeout.assert_called_once()
            page.goto.assert_not_called()
            page.click.assert_not_called()
            context.new_page.assert_not_called()
            context.close.assert_not_called()
            verify.assert_not_called()
            restore.assert_not_called()
            serve.assert_called_once()

    def test_existing_sign_in_wait_is_bounded_and_does_not_activate_the_launcher(self):
        context, page = self._attached_ost()
        page.locator.return_value.count.return_value = 1
        notify = MagicMock()
        with patch.object(collector, 'monotonic', side_effect=[0, 0, 0, 1800]):
            collector._wait_for_attached_session(context, on_authentication_required=notify)
        notify.assert_called_once_with(page)
        page.wait_for_timeout.assert_called_once_with(1000)
        page.goto.assert_not_called()
        context.new_page.assert_not_called()

    def test_attached_ost_survives_failed_downloads_and_expired_chart(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            worker = collector.ViewPointCollector(SimpleNamespace(folder=root, root=root))
            queue = root / 'viewpoint-requests'
            queue.mkdir()
            context, ost = self._attached_ost()
            chart = MagicMock()
            chart.url = collector.VIEWPOINT
            chart.is_closed.return_value = False
            chart.frames = []
            tabs = MagicMock()
            tabs.count.return_value = 1
            tabs.is_visible.return_value = True
            password = MagicMock()
            password.count.return_value = 0
            chart.locator.side_effect = lambda selector: tabs if selector == '#worksheetTabs' else password
            context.pages = [ost, chart]
            worker.collect_ost_portfolio = MagicMock(return_value={'state': 'AVAILABLE'})
            worker.export_futures = MagicMock()
            worker.export_watches = MagicMock()
            on_ost_only = MagicMock()
            commands = [
                {'watches': [{'instrument': 'MTN'}]},
                {'kind': 'futures', 'contract_id': 'ALSI-DEC26.EDM', 'interval_minutes': 30},
                {'kind': 'portfolio'},
            ]
            requests = [queue / (digit * 32 + '.json') for digit in 'abc']
            for request, command in zip(requests, commands):
                request.write_text(json.dumps(command))
            collector.write_maintenance_marker(root, {
                'schema': 'viewpoint-maintenance-v1', 'phase': 'REQUESTED', 'state': 'REQUESTED'})

            def expire_chart(_):
                if all(request.with_suffix('.result').exists() for request in requests[:2]):
                    password.count.return_value = 1

            ost.wait_for_timeout.side_effect = expire_chart
            with (
                patch.object(collector, '_verify_attached_csv_downloads',
                             side_effect=PlaywrightTimeoutError('timeout')) as verify,
                patch('builtins.print'),
            ):
                result = worker.serve(context, attached_page=chart, browser=context.browser,
                                      connection={}, on_ost_only=on_ost_only)
            self.assertEqual(result, 'MAINTENANCE_REQUESTED')
            verify.assert_called_once()
            worker.export_futures.assert_not_called()
            worker.export_watches.assert_not_called()
            worker.collect_ost_portfolio.assert_called_once_with(context)
            on_ost_only.assert_called_once()
            self.assertEqual([json.loads(req.with_suffix('.result').read_text())['state']
                              for req in requests], ['CDP_DOWNLOAD_CANARY_REQUIRED',
                                                     'CDP_DOWNLOAD_CANARY_REQUIRED', 'AVAILABLE'])
            self.assertFalse((queue / 'heartbeat').exists())

    def test_attached_edge_exports_use_native_cdp_downloads_for_exact_symbol(self):
        browser = MagicMock()
        page = MagicMock()
        dialog = MagicMock()
        result = object()
        with patch.object(
                collector, 'capture_native_edge_download',
                return_value=result) as capture:
            downloaded = collector._download_table(
                page, dialog, browser=browser, symbol='ABC.JSE')

        self.assertIs(downloaded, result)
        capture.assert_called_once()
        self.assertIs(capture.call_args.args[0], browser)
        self.assertIs(capture.call_args.args[1], page)
        predicate = capture.call_args.kwargs['expected_filename']
        self.assertTrue(predicate('ABC.JSE (20261213070000000 _ 20261213070500000).csv'))
        self.assertFalse(predicate('XYZ.JSE (20261213070000000 _ 20261213070500000).csv'))
        dialog.get_by_role.assert_called_once_with(
            'button', name='Download', exact=True)

    def test_attached_edge_selects_the_unique_broker_context_across_profiles(self):
        context = SimpleNamespace(pages=[
            SimpleNamespace(url='https://viewpoint.iress.co.za/st'),
            SimpleNamespace(url='https://securities.standardbank.co.za/ost/home'),
            SimpleNamespace(url='https://www.standardbank.co.za/personal'),
        ])
        other_profile = SimpleNamespace(pages=[
            SimpleNamespace(url='https://www.example.com/')])

        selected, state = collector._select_attached_browser_context(
            [other_profile, context])

        self.assertIs(selected, context)
        self.assertEqual(state, 'CDP_READY')

    def test_attached_futures_match_exact_alsi_and_almi_names_or_managed_guids(self):
        for symbol, other in [('ALSI-DEC26.EDM', 'ALSIMN-DEC26.EDM'),
                              ('ALSIMN-DEC26.EDM', 'ALSI-DEC26.EDM')]:
            with patch.object(collector, 'capture_native_edge_download') as capture:
                collector._download_table(
                    MagicMock(), MagicMock(), browser=MagicMock(), symbol=symbol, futures=True)
            predicate = capture.call_args.kwargs['expected_filename']
            self.assertTrue(predicate(f'{symbol} (20261213070000000 _ 20261213070500000).csv'))
            self.assertTrue(predicate('85409101-01d5-424d-846a-0d7bde804e8d'))
            self.assertFalse(predicate(f'{other}.csv'))
            self.assertFalse(predicate(f'X{symbol}.csv'))
            self.assertFalse(predicate('MTN.JSE (20261213070000000 _ 20261213070500000).csv'))

    def test_attached_edge_refuses_missing_split_or_ambiguous_broker_tabs(self):
        retail_only = SimpleNamespace(pages=[
            SimpleNamespace(url='https://www.standardbank.co.za/personal')])
        split_context = SimpleNamespace(pages=[SimpleNamespace(
            url='https://securities.standardbank.co.za/ost/home')])
        viewpoint_context = SimpleNamespace(pages=[SimpleNamespace(
            url='https://viewpoint.iress.co.za/st')])
        ambiguous_viewpoint = SimpleNamespace(pages=[
            SimpleNamespace(url='https://viewpoint.iress.co.za/st'),
            SimpleNamespace(url='https://viewpoint.iress.co.za/st?tab=second'),
        ])

        self.assertEqual(
            collector._select_attached_browser_context([retail_only]),
            (None, 'CDP_BROKER_TAB_NOT_FOUND'))
        self.assertEqual(
            collector._select_attached_browser_context(
                [viewpoint_context, split_context]),
            (None, 'CDP_CONTEXT_SPLIT'))
        self.assertEqual(
            collector._select_attached_browser_context([ambiguous_viewpoint]),
            (None, 'CDP_BROKER_TAB_AMBIGUOUS'))

    def test_attached_edge_uses_unique_exact_ost_tab_from_any_profile(self):
        unrelated = SimpleNamespace(pages=[
            SimpleNamespace(url='https://www.standardbank.co.za/personal')])
        selected = SimpleNamespace(pages=[
            SimpleNamespace(url='https://securities.standardbank.co.za/ost/home')])

        self.assertEqual(
            collector._select_attached_browser_context([unrelated, selected]),
            (selected, 'CDP_READY'))

    def test_late_ost_page_on_existing_connection_does_not_create_or_navigate_a_tab(self):
        context, page = self._attached_ost()
        chart = MagicMock(url=collector.VIEWPOINT, frames=[])
        context.pages = [chart]
        session = context.browser.new_browser_cdp_session.return_value
        session.send.return_value = {'targetInfos': [
            {'type': 'page', 'url': chart.url, 'browserContextId': 'one'},
            {'type': 'page', 'url': page.url, 'browserContextId': 'one'},
        ]}

        def attach(event, *, predicate, timeout):
            self.assertEqual((event, timeout), ('page', 2000))
            self.assertTrue(predicate(page))
            context.pages.append(page)

        context.wait_for_event.side_effect = attach
        self.assertEqual(collector._portfolio_pages(context), ([chart, page], None))
        session.send.assert_called_once_with('Target.getTargets')
        session.detach.assert_called_once()
        context.new_page.assert_not_called()
        page.goto.assert_not_called()
        chart.goto.assert_not_called()

    def test_invisible_ost_tab_is_classified_without_disclosing_target_details(self):
        context, page = self._attached_ost()
        chart = MagicMock(url=collector.VIEWPOINT, frames=[])
        context.pages = [chart]
        session = context.browser.new_browser_cdp_session.return_value
        context.wait_for_event.side_effect = PlaywrightTimeoutError('no page')
        target = {'type': 'page', 'url': page.url + '?private=value',
                  'browserContextId': 'sensitive'}
        for targets, reason in (
            ([], 'OST_CHART_ONLY'),
            ([target], 'OST_PAGE_NOT_ATTACHED'),
            ([dict(target, type='other')], 'OST_PAGE_NOT_ATTACHED'),
            ([dict(target, browserContextId=None)], 'OST_CONTEXT_UNVERIFIED'),
            ([target, target], 'OST_PORTFOLIO_PAGE_AMBIGUOUS'),
            ([dict(target, browserContextId='different')], 'OST_CONTEXT_SPLIT'),
        ):
            session.send.return_value = {'targetInfos': [
                dict(target, url=chart.url), *targets,
            ]}
            with self.subTest(reason=reason), patch('builtins.print') as output:
                self.assertEqual(collector._portfolio_pages(context), ([], reason))
                self.assertNotIn('private', str(output.call_args))
                self.assertNotIn('sensitive', str(output.call_args))
                self.assertNotIn('https', str(output.call_args))
        context.new_page.assert_not_called()
        chart.goto.assert_not_called()
        # Playwright may merge both visible pages into one default context.
        # Distinct Edge profile IDs remain a veto even when both tabs appear.
        context.pages.append(page)
        with patch('builtins.print'):
            self.assertEqual(collector._portfolio_pages(context), ([], 'OST_CONTEXT_SPLIT'))
            session.send.side_effect = PlaywrightError('do not log browser data')
            self.assertEqual(collector._portfolio_pages(context), ([], 'OST_CONTEXT_UNVERIFIED'))

    def test_ost_wrapper_requires_exact_broker_frame_and_matching_top_origin(self):
        context, page = self._attached_ost()
        page.url = 'https://securities.standardbank.co.za/'
        menu = page.frames[0]
        for same_origin, result in ((False, 'CDP_BROKER_TAB_NOT_FOUND'), (True, 'CDP_READY')):
            menu.evaluate.return_value = same_origin
            self.assertEqual(collector._select_attached_browser_context([context])[1], result)
        menu.url = 'https://example.org/ost/sp/frontofficesecure/security/topmenu.aspx'
        self.assertEqual(collector._select_attached_browser_context([context])[1],
                         'CDP_BROKER_TAB_NOT_FOUND')
        page.url = 'https://securities.standardbank.co.za:443/ost'
        self.assertEqual(collector._select_attached_browser_context([context])[1], 'CDP_READY')
        page.url = 'https://securities.standardbank.co.za:444/ost'
        self.assertEqual(collector._select_attached_browser_context([context])[1],
                         'CDP_BROKER_TAB_NOT_FOUND')

    def test_attached_edge_rejects_multiple_ost_tabs_across_profiles(self):
        first = SimpleNamespace(pages=[
            SimpleNamespace(url='https://securities.standardbank.co.za/ost/home')])
        second = SimpleNamespace(pages=[
            SimpleNamespace(url='https://securities.standardbank.co.za/ost/accounts')])

        self.assertEqual(
            collector._select_attached_browser_context([first, second]),
            (None, 'CDP_BROKER_TAB_AMBIGUOUS'))

    def test_collector_closes_only_its_own_persistent_context(self):
        context = MagicMock()

        collector._close_owned_browser_context(
            context, attached_to_existing_browser=False)

        context.close.assert_called_once_with()

    def test_attached_owner_stops_and_clears_heartbeat_when_broker_tab_closes(self):
        with TemporaryDirectory() as folder:
            service = SimpleNamespace(folder=Path(folder))
            instance = collector.ViewPointCollector.__new__(collector.ViewPointCollector)
            instance.service = service
            page = SimpleNamespace(
                url='https://viewpoint.iress.co.za/st',
                is_closed=lambda: True,
            )
            context = SimpleNamespace(pages=[page])
            heartbeat = Path(folder) / 'viewpoint-requests' / 'heartbeat'
            heartbeat.parent.mkdir(parents=True)
            heartbeat.write_text('active', encoding='utf-8')

            result = instance.serve(context, attached_page=page)

            self.assertEqual(result, 'ATTACHED_BROKER_CONTEXT_LOST')
            self.assertFalse(heartbeat.exists())

    def test_rebinding_waits_without_heartbeat_then_reads_on_same_connection(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            queue = root / 'viewpoint-requests'
            queue.mkdir()
            heartbeat = queue / 'heartbeat'
            heartbeat.touch()
            request = queue / ('e' * 32 + '.json')
            request.write_text(json.dumps({'kind': 'portfolio'}))
            context, replacement = self._attached_ost()
            previous = MagicMock()
            previous.url = collector.VIEWPOINT
            previous.is_closed.return_value = True
            context.pages = []
            worker = collector.ViewPointCollector(SimpleNamespace(folder=root, root=root))
            worker.collect_ost_portfolio = MagicMock(return_value={'state': 'AVAILABLE'})
            collector.write_maintenance_marker(root, {
                'schema': 'viewpoint-maintenance-v1', 'phase': 'REQUESTED', 'state': 'REQUESTED'})
            waiting, verified = MagicMock(), MagicMock()

            def restored(*args, **kwargs):
                self.assertFalse(heartbeat.exists())
                self.assertTrue(request.exists())
                worker.collect_ost_portfolio.assert_not_called()
                context.pages = [replacement]

            context.wait_for_event.side_effect = restored
            result = worker.serve(context, attached_page=previous, browser=context.browser,
                                  on_ost_only=verified, on_wait=waiting)
            self.assertEqual(result, 'MAINTENANCE_REQUESTED')
            waiting.assert_called_once_with('CDP_BROKER_TAB_NOT_FOUND')
            verified.assert_called_once_with()
            worker.collect_ost_portfolio.assert_called_once_with(context)
            context.new_page.assert_not_called()
            replacement.goto.assert_not_called()
            self.assertTrue(request.with_suffix('.result').exists())
            self.assertFalse(heartbeat.exists())

    def test_rebinding_never_switches_context_or_accepts_duplicate_tabs(self):
        original, page = self._attached_ost()
        other, _ = self._attached_ost()
        original.browser.contexts = [original, other]
        self.assertEqual(collector._wait_for_broker_page(
            original.browser, original=original, timeout_seconds=0), (None, 'CDP_BROKER_TAB_AMBIGUOUS'))
        original.pages = []
        self.assertEqual(collector._wait_for_broker_page(
            original.browser, original=original, timeout_seconds=0), (None, 'CDP_CONTEXT_SPLIT'))
        original.pages = [page]
        original.browser.contexts = [original]
        page.locator.return_value.count.return_value = 1
        self.assertEqual(collector._wait_for_broker_page(
            original.browser, original=original, timeout_seconds=0), (None, 'AUTHENTICATION_REQUIRED'))
        page.goto.assert_not_called()
        original.new_page.assert_not_called()

    def test_unplanned_context_loss_is_not_reported_as_a_clean_exit(self):
        with TemporaryDirectory() as folder:
            service = SimpleNamespace(folder=Path(folder))
            context, _ = self._attached_ost()
            with (
                patch('application.strategy_radar.service.RadarService', return_value=service),
                patch('playwright.sync_api.sync_playwright') as playwright,
                patch.object(collector, 'load_edge_connection_config', return_value={}),
                patch.object(collector, 'edge_endpoint_info', return_value=('CDP_READY', 'local')),
                patch.object(collector.ViewPointCollector, 'serve', return_value='ATTACHED_BROKER_CONTEXT_LOST'),
            ):
                playwright.return_value.__enter__.return_value.chromium.connect_over_cdp.return_value = context.browser
                self.assertEqual(collector.setup(), 1)
            exit_record = json.loads((service.folder / 'viewpoint-collector-lifecycle.json').read_text())
            self.assertEqual(exit_record['exit_code'], 1)
            self.assertEqual(exit_record['error_type'], 'ATTACHED_BROKER_CONTEXT_LOST')
            self.assertEqual(exit_record['exit_reason'], 'ATTACHED_BROKER_CONTEXT_LOST')
            self.assertEqual(exit_record['broker_authentication_state'], 'BROWSER_CONTEXT_UNAVAILABLE')
            context.close.assert_not_called()

    def test_first_attached_automatic_portfolio_read_precedes_older_charts_once(self):
        with TemporaryDirectory() as folder:
            queue = Path(folder)
            chart = queue / ('a' * 32 + '.json')
            portfolio = queue / ('b' * 32 + '.json')
            chart.write_text(json.dumps({'kind': 'equity', 'watches': []}))
            portfolio.write_text(json.dumps({'kind': 'portfolio', 'auto': True}))
            self.assertEqual(collector.next_request(queue, prefer_initial_portfolio=True)[0], portfolio)
            self.assertEqual(collector.next_request(queue, 'portfolio', prefer_initial_portfolio=True)[0], chart)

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

    def test_ost_navigation_timeout_rejects_untrusted_web_page(self):
        page = MagicMock()
        page.goto.side_effect = PlaywrightTimeoutError('navigation timed out')
        page.is_closed.return_value = False
        page.url = 'https://example.test/unrelated'

        with self.assertRaises(PlaywrightTimeoutError):
            collector._open_ost_login_page(page)

    def test_startup_uses_ost_launcher_after_uncommitted_viewpoint_timeout(self):
        page = MagicMock()
        page.url = 'about:blank'
        page.is_closed.return_value = False
        page.locator.return_value.count.return_value = 0
        restored = MagicMock()

        def navigate(url, **_options):
            if url == collector.VIEWPOINT:
                raise PlaywrightTimeoutError('navigation did not commit')
            self.assertEqual(url, collector.OST)
            page.url = collector.OST

        page.goto.side_effect = navigate
        context = SimpleNamespace(pages=[page])
        with patch.object(collector, '_wait_for_ost_launch', return_value=restored) as launch:
            result = collector._restore_viewpoint_session(context, page)

        self.assertEqual(result, (restored, True, None, None))
        self.assertEqual([call.args[0] for call in page.goto.call_args_list],
                         [collector.VIEWPOINT, collector.OST])
        launch.assert_called_once_with(context, page, timeout_seconds=20, launch_state=None)

    def test_edge_fallback_waits_for_error_page_then_uses_same_context(self):
        popup = collector.VIEWPOINT + 'fixture'
        sign_in = collector.VIEWPOINT + 'auth-fixture'
        documents = {
            collector.OST: f'<a href="{popup}" target="_blank">ViewPoint</a>',
            popup: '<nav id="worksheetTabs"><button role="tab">COLLECTOR</button></nav>',
            sign_in: '<form><label>Password <input type="password"></label></form>',
        }
        navigations = []

        def intercept(route):
            request = route.request
            if request.is_navigation_request():
                navigations.append(request.url)
                if request.url in documents:
                    route.fulfill(content_type='text/html', body=documents[request.url])
                    return
            route.abort('failed')

        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(channel='msedge', headless=True)
            except PlaywrightError:
                self.skipTest('Headless Edge is unavailable')
            try:
                with browser.new_context() as context:
                    context.route('**/*', intercept)
                    ost = context.new_page()
                    restored, verified, failure, error = collector._restore_viewpoint_session(
                        context, ost)
                    self.assertEqual((verified, failure, error), (True, None, None))
                    self.assertEqual([page.url for page in context.pages], [collector.OST, popup])
                    restored.goto(sign_in)
                    result = collector._restore_viewpoint_session(context, restored)
                    self.assertEqual(result, (restored, False, 'AUTHENTICATION_FORM_VISIBLE', None))
            finally:
                browser.close()
        self.assertEqual(navigations, [collector.VIEWPOINT, collector.OST, popup, sign_in])

    def test_follow_up_wait_does_not_activate_ost_launcher_twice(self):
        ost = MagicMock()
        ost.url = collector.OST
        ost.is_closed.return_value = False
        context = SimpleNamespace(pages=[ost])
        with patch.object(collector, 'monotonic', side_effect=[0, 0, 1]):
            self.assertIsNone(collector._wait_for_ost_launch(
                context, ost, timeout_seconds=1, launch_state={'activated': True}))
        ost.locator.assert_not_called()

    def test_startup_rejects_worksheet_match_after_cross_host_redirect(self):
        page = MagicMock()
        page.url = collector.VIEWPOINT
        tabs = MagicMock()
        tabs.count.return_value = 1
        tabs.is_visible.return_value = True
        password = MagicMock()
        password.count.return_value = 0
        page.locator.side_effect = lambda selector: tabs if selector == '#worksheetTabs' else password
        tabs.wait_for.side_effect = lambda **_: setattr(page, 'url', 'https://example.test/unrelated')

        result = collector._restore_viewpoint_session(SimpleNamespace(pages=[page]), page)

        self.assertEqual(result, (page, False, 'VIEWPOINT_NAVIGATION_INTERRUPTED', None))
        page.goto.assert_not_called()

    def test_authentication_probe_checks_only_visible_broker_frames(self):
        page, outside, allowed = MagicMock(), MagicMock(), MagicMock()
        page.url = collector.OST
        page.locator.return_value.count.return_value = 0
        outside.url = 'https://example.test/unrelated'
        allowed.url = 'https://securities.standardbank.co.za/ost/login'
        allowed.locator.return_value.count.return_value = 1
        page.frames = [outside, allowed]

        self.assertTrue(collector._visible_broker_auth_form(page))
        outside.locator.assert_not_called()
        allowed.locator.assert_called_once_with("input[type='password']:visible")

    def test_viewpoint_navigation_timeout_keeps_committed_page_open(self):
        page = MagicMock()
        page.goto.side_effect = PlaywrightTimeoutError('DOM did not finish')
        page.is_closed.return_value = False
        page.url = 'https://viewpoint.iress.co.za/st/'

        state = collector._open_viewpoint_page(page)

        self.assertEqual(state, 'VIEWPOINT_NAVIGATION_PENDING')
        page.goto.assert_called_once_with(
            collector.VIEWPOINT, wait_until='commit', timeout=15000)

    def test_viewpoint_navigation_timeout_rejects_uncommitted_placeholder(self):
        page = MagicMock()
        page.goto.side_effect = PlaywrightTimeoutError('navigation timed out')
        page.is_closed.return_value = False
        page.url = 'about:blank'

        with self.assertRaises(PlaywrightTimeoutError):
            collector._open_viewpoint_page(page)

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
            page = MagicMock()
            page.url = 'about:blank'
            context.pages = [page]
            with patch('application.strategy_radar.service.RadarService', return_value=service), \
                    patch('playwright.sync_api.sync_playwright', return_value=playwright), \
                    patch.object(collector, 'process_lock'), \
                    patch.object(collector, '_wait_for_ost_launch', return_value=False), \
                    patch('builtins.print'):
                self.assertEqual(collector.setup(), 1)
            self.assertTrue(browser.chromium.launch_persistent_context.call_args.kwargs['chromium_sandbox'])
            context.close.assert_called_once_with()

    def test_maintenance_chart_failure_is_not_misreported_as_authentication(self):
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
            page = MagicMock()
            page.url = 'about:blank'
            page.goto.side_effect = lambda url, **_: setattr(page, 'url', url)
            unset = MagicMock()
            unset.count.return_value = 0
            page.locator.return_value = unset
            context.pages = [page]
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
            marker = collector.read_maintenance_marker(Path(folder))
            self.assertEqual(marker['phase'], 'START_FAILED')
            self.assertEqual(marker['state'], 'VIEWPOINT_PANEL_NOT_VERIFIED')
            self.assertEqual(marker['failure_class'], 'WORKSHEET_NOT_DISCOVERED')
            diagnostic = json.loads(
                (Path(folder) / 'viewpoint-startup-diagnostic.json')
                .read_text(encoding='utf-8'))
            self.assertFalse(diagnostic['authentication_form_visible'])
            lifecycle = json.loads(
                (Path(folder) / 'viewpoint-collector-lifecycle.json')
                .read_text(encoding='utf-8'))
            self.assertEqual(lifecycle['broker_authentication_state'], 'UNVERIFIED')
            context.close.assert_called_once_with()

    def test_maintenance_waits_only_when_a_normal_broker_login_form_is_visible(self):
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
            page = MagicMock()
            page.url = 'https://securities.standardbank.co.za/ost/login'
            tabs = MagicMock()
            tabs.count.return_value = 0
            password = MagicMock()
            password.count.return_value = 1
            page.locator.side_effect = lambda selector: (
                tabs if selector == '#worksheetTabs' else password
            )
            context.pages = [page]
            with patch('application.strategy_radar.service.RadarService', return_value=service), \
                    patch('playwright.sync_api.sync_playwright', return_value=playwright), \
                    patch.object(collector, 'process_lock'), \
                    patch.object(collector, '_wait_for_ost_launch', return_value=False) as wait, \
                    patch('builtins.print'):
                self.assertEqual(collector.setup(), 1)
            marker = collector.read_maintenance_marker(Path(folder))
            self.assertEqual(marker['phase'], 'AUTHENTICATION_REQUIRED')
            self.assertEqual(marker['state'], 'OWNER_SIGN_IN_PENDING')
            wait.assert_called_once_with(context, page, timeout_seconds=1800,
                                         launch_state={'activated': False})
            context.close.assert_called_once_with()

    def test_maintenance_preserves_visible_viewpoint_authentication_form(self):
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
            page = MagicMock()
            page.url = 'https://viewpoint.iress.co.za/login'
            tabs, password = MagicMock(), MagicMock()
            tabs.count.return_value = 0
            password.count.return_value = 1
            page.locator.side_effect = lambda selector: (
                tabs if selector == '#worksheetTabs' else password
            )
            context.pages = [page]
            with patch('application.strategy_radar.service.RadarService', return_value=service), \
                    patch('playwright.sync_api.sync_playwright', return_value=playwright), \
                    patch.object(collector, 'process_lock'), \
                    patch.object(collector, '_wait_for_ost_launch', return_value=False) as wait, \
                    patch('builtins.print'):
                self.assertEqual(collector.setup(), 1)

            page.goto.assert_not_called()
            wait.assert_called_once_with(context, page, timeout_seconds=1800,
                                         launch_state={'activated': False})
            diagnostic = json.loads(
                (Path(folder) / 'viewpoint-startup-diagnostic.json')
                .read_text(encoding='utf-8'))
            self.assertEqual(diagnostic['page_host'], 'viewpoint.iress.co.za')
            self.assertTrue(diagnostic['authentication_form_visible'])

    def test_maintenance_reuses_existing_ost_tab_without_navigating_away(self):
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
            page = MagicMock()
            page.url = 'https://securities.standardbank.co.za/ost/home'
            password = MagicMock()
            password.count.return_value = 0
            page.locator.return_value = password
            context.pages = [page]
            with patch('application.strategy_radar.service.RadarService', return_value=service), \
                    patch('playwright.sync_api.sync_playwright', return_value=playwright), \
                    patch.object(collector, 'process_lock'), \
                    patch.object(collector, '_wait_for_ost_launch', return_value=None) as wait, \
                    patch('builtins.print'):
                self.assertEqual(collector.setup(), 1)
            page.goto.assert_not_called()
            wait.assert_called_once_with(context, page, timeout_seconds=20,
                                         launch_state={'activated': False})
            marker = collector.read_maintenance_marker(Path(folder))
            self.assertEqual(marker['phase'], 'START_FAILED')
            self.assertEqual(marker['failure_class'], 'OST_LAUNCHER_NOT_VERIFIED')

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

    def test_manual_futures_request_can_select_retained_native_five_minute_interval(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            worker = collector.ViewPointCollector(SimpleNamespace(folder=root))
            queue = root / 'viewpoint-requests'
            queue.mkdir()
            (queue / 'heartbeat').write_text(str(collector.monotonic()))
            submitted = {}

            def reject_after_capture(_queue, _request, command):
                submitted.update(command)
                return {'state': 'TEST_CAPTURED'}

            with patch.object(worker, '_enqueue_request', side_effect=reject_after_capture):
                result = worker.collect_futures('ALSIMN-DEC26.EDM', interval_minutes=5)

            self.assertEqual(result['state'], 'TEST_CAPTURED')
            self.assertEqual(submitted['interval_minutes'], 5)

    def test_duplicate_pending_futures_requests_are_suppressed(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            service = SimpleNamespace(folder=root)
            worker = collector.ViewPointCollector(service)
            queue = root / 'viewpoint-requests'
            queue.mkdir()
            first = queue / ('a' * 32 + '.json')
            first.write_text(json.dumps({
                'kind': 'futures', 'contract_id': 'ALSI-DEC26.EDM',
                'interval_minutes': 30,
            }), encoding='utf-8')
            second = queue / ('b' * 32 + '.json')

            result = worker._enqueue_request(queue, second, {
                'kind': 'futures', 'contract_id': 'ALSI-DEC26.EDM',
                'interval_minutes': 30,
            })

            self.assertEqual(result['state'], 'DUPLICATE_FUTURES_REQUEST_SUPPRESSED')
            self.assertEqual(result['existing_request_id'], first.stem)
            self.assertFalse(second.exists())

    def test_auto_scheduler_waits_for_any_pending_futures_request(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            worker = collector.ViewPointCollector(SimpleNamespace(folder=root))
            queue = root / 'viewpoint-requests'
            queue.mkdir()
            pending = queue / ('d' * 32 + '.json')
            pending.write_text(json.dumps({
                'kind': 'futures', 'contract_id': 'ALSIMN-DEC26.EDM',
                'interval_minutes': 5,
            }), encoding='utf-8')
            (root / 'viewpoint-chart-targets.json').write_text(json.dumps({
                'futures': {
                    'auto_futures_contracts': ['ALSI-DEC26.EDM', 'ALSIMN-DEC26.EDM'],
                    'isolated_store_path': str(root / 'isolated.sqlite3'),
                },
            }), encoding='utf-8')

            with patch.object(collector, '_isolated_futures_store_path',
                              return_value=root / 'isolated.sqlite3'):
                worker._schedule_futures(
                    queue, datetime(2026, 12, 10, 7, 0, 20, tzinfo=timezone.utc))

            self.assertEqual(
                [path.name for path in queue.glob('*.json')], [pending.name])

    def test_failed_auto_futures_retries_are_spaced_and_bounded_per_source_slot(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            service = SimpleNamespace(folder=root)
            worker = collector.ViewPointCollector(service)
            queue = root / 'viewpoint-requests'
            queue.mkdir()
            (root / 'viewpoint-chart-targets.json').write_text(json.dumps({
                'futures': {
                    'auto_futures_contracts': ['ALSI-DEC26.EDM', 'ALSIMN-DEC26.EDM'],
                    'isolated_store_path': str(root / 'isolated.sqlite3'),
                },
            }), encoding='utf-8')
            now = datetime(2026, 12, 10, 7, 0, 20, tzinfo=timezone.utc)

            def requests():
                return [path for path in queue.glob('*.json')
                        if len(path.stem) == 32 and path.stem != 'futures-auto-status']

            with patch.object(collector, '_isolated_futures_store_path',
                              return_value=root / 'isolated.sqlite3'):
                for attempt in range(3):
                    attempt_time = now + timedelta(minutes=5 * attempt)
                    worker._schedule_futures(queue, attempt_time)
                    pending = requests()
                    self.assertEqual(len(pending), 1)
                    command = json.loads(pending[0].read_text(encoding='utf-8'))
                    self.assertEqual(command['contract_id'], 'ALSI-DEC26.EDM')
                    self.assertEqual(command['interval_minutes'], 30)
                    self.assertEqual(command['acquisition_cadence_minutes'], 30)
                    worker._record_auto_futures(
                        queue, command,
                        {'state': 'REQUEST_UNAVAILABLE', 'error': 'selector failure'},
                        pending[0])
                    pending[0].unlink()
                    status_path = queue / 'futures-auto-status.json'
                    status = json.loads(status_path.read_text(encoding='utf-8'))
                    status['contracts']['ALSI-DEC26.EDM']['checked_at_utc'] = (
                        attempt_time.isoformat())
                    status_path.write_text(json.dumps(status), encoding='utf-8')
                    if attempt < 2:
                        worker._schedule_futures(
                            queue, attempt_time + timedelta(seconds=299))
                        self.assertFalse(requests())
                worker._schedule_futures(queue, now + timedelta(minutes=15))
                pending = requests()
                self.assertEqual(len(pending), 1)
                self.assertEqual(
                    json.loads(pending[0].read_text(encoding='utf-8'))['contract_id'],
                    'ALSIMN-DEC26.EDM',
                )

    def test_auto_futures_consecutive_bar_count_uses_native_interval(self):
        with TemporaryDirectory() as folder:
            queue = Path(folder) / 'viewpoint-requests'
            queue.mkdir()
            status_path = queue / 'futures-auto-status.json'
            status_path.write_text(json.dumps({
                'contracts': {
                    'ALSI-DEC26.EDM': {
                        'history': [{
                            'last_slot': 'bar:30m:2026-12-10T06:30:00+00:00',
                            'state': 'INGESTED_HISTORICAL',
                            'latest_completed_start_utc': '2026-12-10T06:30:00+00:00',
                            'interval_minutes': 30,
                        }],
                    },
                },
            }), encoding='utf-8')
            command = {
                'contract_id': 'ALSI-DEC26.EDM',
                'interval_minutes': 30,
                'auto_slot': 'bar:30m:2026-12-10T07:00:00+00:00',
            }
            collector.ViewPointCollector._record_auto_futures(
                queue, command,
                {'state': 'INGESTED_HISTORICAL',
                 'latest_completed_start_utc': '2026-12-10T07:00:00+00:00'},
                queue / ('c' * 32 + '.json'))
            status = json.loads(status_path.read_text(encoding='utf-8'))
            self.assertEqual(
                status['contracts']['ALSI-DEC26.EDM']['consecutive_completed_bars_observed'],
                2,
            )

    def test_automatic_futures_requests_are_serialized_alsi_before_almi(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            service = SimpleNamespace(folder=root)
            worker = collector.ViewPointCollector(service)
            queue = root / 'viewpoint-requests'
            queue.mkdir()
            (root / 'viewpoint-chart-targets.json').write_text(json.dumps({
                'futures': {
                    'auto_futures_contracts': ['ALSIMN-DEC26.EDM', 'ALSI-DEC26.EDM'],
                    'isolated_store_path': str(root / 'isolated.sqlite3'),
                },
            }), encoding='utf-8')
            now = datetime(2026, 12, 9, 7, 0, 20, tzinfo=timezone.utc)
            with patch.object(collector, '_isolated_futures_store_path',
                              return_value=root / 'isolated.sqlite3'):
                worker._schedule_futures(queue, now)
                requests = list(queue.glob('*.json'))
                self.assertEqual(len(requests), 1)
                first = json.loads(requests[0].read_text(encoding='utf-8'))
                self.assertEqual(first['contract_id'], 'ALSI-DEC26.EDM')
                self.assertEqual(first['interval_minutes'], 30)
                self.assertEqual(first['acquisition_cadence_minutes'], 30)
                worker._record_auto_futures(queue, first, {
                    'state': 'INGESTED_HISTORICAL',
                    'latest_completed_start_utc': '2026-12-09T06:30:00+00:00',
                }, requests[0])
                requests[0].unlink()
                worker._schedule_futures(queue, now)
            requests = [path for path in queue.glob('*.json')
                        if len(path.stem) == 32 and all(
                            character in '0123456789abcdef' for character in path.stem)]
            self.assertEqual(len(requests), 1)
            second = json.loads(requests[0].read_text(encoding='utf-8'))
            self.assertEqual(second['contract_id'], 'ALSIMN-DEC26.EDM')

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
            worker.collect_ost_portfolio = MagicMock(return_value={'state': 'UNAVAILABLE'})
            context = SimpleNamespace(pages=[MagicMock()])

            self.assertEqual(worker.serve(context), 'MAINTENANCE_REQUESTED')
            worker.collect_ost_portfolio.assert_called_once_with(context)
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

    def test_export_receipt_measures_click_to_download_and_file_completion(self):
        with TemporaryDirectory() as folder:
            page = self.export_page()
            dialog = page.get_by_role('dialog', name='Data Table')
            dialog.get_by_role.return_value.is_visible.return_value = True
            artifact = Path(folder) / 'export.csv'
            artifact.write_bytes(b'Date,Open,High,Low,Close,Volume\n')
            download = MagicMock(suggested_filename='capture.csv')
            download.path.return_value = artifact
            with patch.object(collector, '_download_table', return_value=download), \
                    patch.object(collector, 'monotonic', side_effect=[10.0, 12.0, 15.0]):
                _, _, clocks = collector._export(
                    page, 'ALSI-DEC26.EDM', futures=True, capture_clocks=True)

            self.assertEqual(clocks['export_to_download_event_seconds'], 2.0)
            self.assertEqual(clocks['download_event_to_file_complete_seconds'], 3.0)
            self.assertIn('export_action_started_at_utc', clocks)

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
            result_item.count.return_value = 1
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
            result_item.wait_for.assert_called_once_with(state='visible', timeout=10000)
            result_item.click.assert_called_once_with(
                no_wait_after=True, timeout=5000)
            periodicity.click.assert_called_once_with(no_wait_after=True)
            thirty_minutes.click.assert_called_once_with(no_wait_after=True)
            self.assertEqual(chart.wait_for.call_count, 2)
            self.assertEqual(chart.wait_for.call_args_list[0].kwargs['timeout'], 5000)
            self.assertEqual(chart.wait_for.call_args_list[1].kwargs['timeout'], 15000)

    def test_futures_selection_retries_same_exact_result_once_if_dialog_stays_open(self):
        search, result, chart = MagicMock(), MagicMock(), MagicMock()
        search.is_visible.return_value = True
        result.count.return_value = 1
        result.is_visible.return_value = True
        chart.wait_for.side_effect = [
            PlaywrightTimeoutError('chart has not changed yet'), None,
        ]

        collector._wait_for_selected_security(search, result, chart)

        result.click.assert_called_once_with(timeout=5000, no_wait_after=True)
        self.assertEqual(chart.wait_for.call_args_list[0].kwargs['timeout'], 5000)
        self.assertEqual(chart.wait_for.call_args_list[1].kwargs['timeout'], 25000)

    def test_futures_selection_fails_closed_for_ambiguous_exact_results(self):
        search, results, item = MagicMock(), MagicMock(), MagicMock()
        item.count.return_value = 2
        search.get_by_role.return_value = results
        results.get_by_text.return_value = item

        with self.assertRaisesRegex(ValueError, 'missing or ambiguous'):
            collector._select_exact_security_result(search, 'ALSIMN-DEC26.EDM')

        item.wait_for.assert_not_called()
        item.click.assert_not_called()

    def test_futures_selection_does_not_click_again_after_search_dialog_closes(self):
        search, result, chart = MagicMock(), MagicMock(), MagicMock()
        search.is_visible.return_value = False
        result.count.return_value = 1
        chart.wait_for.side_effect = [
            PlaywrightTimeoutError('chart is loading'), None,
        ]

        collector._wait_for_selected_security(search, result, chart)

        result.click.assert_not_called()
        self.assertEqual(chart.wait_for.call_args_list[1].kwargs['timeout'], 25000)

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
