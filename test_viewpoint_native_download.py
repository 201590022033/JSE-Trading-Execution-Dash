import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock
from uuid import uuid4

from playwright.sync_api import Error, TimeoutError as PlaywrightTimeoutError, sync_playwright

from application.strategy_radar.viewpoint_native_download import (
    capture_native_edge_download,
)


class _CDPSession:
    def __init__(self):
        self.handlers = {}
        self.commands = []
        self.detached = False

    def on(self, event, callback):
        self.handlers.setdefault(event, []).append(callback)

    def send(self, method, params=None):
        self.commands.append((method, params))
        return {}

    def detach(self):
        self.detached = True

    def emit(self, event, payload):
        for callback in self.handlers.get(event, []):
            callback(payload)


class _Browser:
    def __init__(self, session):
        self.session = session

    def new_browser_cdp_session(self):
        return self.session


class _Page:
    def __init__(self):
        self.session = MagicMock()
        self.session.send.return_value = {'frameTree': {'frame': {'id': 'owner'}}}
        self.context = SimpleNamespace(new_cdp_session=MagicMock(return_value=self.session))

    def wait_for_timeout(self, _timeout_ms):
        return None


class NativeEdgeDownloadTests(unittest.TestCase):
    def test_isolated_edge_cdp_download_uses_only_the_intended_tab(self):
        """Exercise real Edge and two synthetic tabs, with no broker or owner profile."""
        with TemporaryDirectory() as folder, sync_playwright() as playwright:
            profile = Path(folder) / 'TestEdge'
            downloads = Path(folder) / 'Downloads'
            downloads.mkdir()
            preferences = profile / 'Default' / 'Preferences'
            preferences.parent.mkdir(parents=True)
            preferences.write_text(json.dumps({
                'download': {'default_directory': str(downloads), 'prompt_for_download': False},
                'savefile': {'default_directory': str(downloads)},
            }), encoding='utf-8')
            try:
                owner = playwright.chromium.launch_persistent_context(
                    str(profile), channel='msedge', headless=True, downloads_path=str(downloads),
                    args=['--disable-background-networking', '--remote-debugging-port=0',
                          '--remote-debugging-address=127.0.0.1'])
            except Error as exc:
                if 'not found' in str(exc).lower():
                    self.skipTest('Edge is unavailable')
                raise
            try:
                # Only this test's fresh profile can supply the endpoint.
                port, path = (profile / 'DevToolsActivePort').read_text(
                    encoding='ascii').splitlines()[:2]
                self.assertTrue(port.isdigit() and path.startswith('/devtools/browser/'))
                browser = playwright.chromium.connect_over_cdp(
                    f'ws://127.0.0.1:{port}{path}', no_defaults=True, timeout=5000)
                context = browser.contexts[0]
                page, other = context.new_page(), context.new_page()
                filename = f'isolated-ost-{uuid4().hex}.csv'
                for tab, value in ((page, 'collector'), (other, 'other')):
                    tab.set_content(
                        f'<a download="{filename}" href="data:text/csv,{value}%0A">Export</a>')

                def trigger():
                    for tab in (other, page):
                        tab.get_by_role('link').click(no_wait_after=True, timeout=2500)

                result = capture_native_edge_download(
                    browser, page, trigger, expected_filename=lambda name: name == filename,
                    timeout_ms=6000)
                self.assertEqual(result.path.parent.resolve(), downloads.resolve())
                self.assertEqual(result.path.read_bytes(), b'collector\n')
                result.remove_if_unchanged()
                self.assertFalse(result.path.exists())
                self.assertEqual([item.read_bytes() for item in downloads.glob('*.csv')], [b'other\n'])
            finally:
                owner.close()

    def test_capture_uses_default_behavior_and_emits_path_without_playwright_download(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'ABC.JSE (20261213070000000 _ 20261213070500000).csv'
            path.write_bytes(b'header\nrow\n')
            session = _CDPSession()
            browser = _Browser(session)

            def trigger():
                session.emit('Browser.downloadWillBegin', {
                    'frameId': 'owner',
                    'guid': 'download-1',
                    'url': 'http://viewpoint.test/export',
                    'suggestedFilename': path.name,
                })
                session.emit('Browser.downloadProgress', {
                    'guid': 'download-1', 'state': 'completed',
                    'filePath': str(path),
                })

            result = capture_native_edge_download(
                browser, _Page(), trigger,
                expected_filename=lambda name: name == path.name,
            )

            self.assertEqual(result.path, path)
            self.assertEqual(result.suggested_filename, path.name)
            self.assertEqual(path.read_bytes(), b'header\nrow\n')
            self.assertEqual(session.commands, [
                ('Browser.setDownloadBehavior', {
                    'behavior': 'default', 'eventsEnabled': True}),
                ('Browser.setDownloadBehavior', {
                    'behavior': 'default', 'eventsEnabled': False}),
            ])
            self.assertTrue(session.detached)
            result.remove_if_unchanged()
            self.assertFalse(path.exists())

    def test_other_tab_and_missing_frame_are_ignored_even_with_same_filename(self):
        with TemporaryDirectory() as folder:
            original = Path(folder) / 'same.csv'
            original.write_bytes(b'other download')
            session = _CDPSession()
            page = _Page()

            def trigger():
                for guid, frame in [('user', 'other'), ('missing', None)]:
                    session.emit('Browser.downloadWillBegin', {
                        'guid': guid, 'frameId': frame, 'suggestedFilename': original.name})
                    session.emit('Browser.downloadProgress', {
                        'guid': guid, 'state': 'inProgress', 'filePath': str(original)})

            with self.assertRaises(PlaywrightTimeoutError):
                capture_native_edge_download(
                    _Browser(session), page, trigger, timeout_ms=10,
                    expected_filename=lambda name: name == original.name, cancel_on_failure=True)
            page.context.new_cdp_session.assert_called_once_with(page)
            page.session.send.assert_called_once_with('Page.getFrameTree')
            page.session.detach.assert_called_once()
            self.assertNotIn('Browser.cancelDownload', [method for method, _ in session.commands])
            self.assertEqual(original.read_bytes(), b'other download')

    def test_missing_frame_aborts_before_click_or_browser_event_registration(self):
        page = _Page()
        page.session.send.return_value = {}
        session = _CDPSession()
        trigger = MagicMock()
        with self.assertRaisesRegex(ValueError, 'CDP_DOWNLOAD_FRAME_UNAVAILABLE'):
            capture_native_edge_download(
                _Browser(session), page, trigger, expected_filename=lambda name: True)
        trigger.assert_not_called()
        page.session.detach.assert_called_once()
        self.assertFalse(session.commands)

    def test_collision_filename_and_changed_file_are_preserved_on_cleanup(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'expected (1).csv'
            path.write_bytes(b'generated')
            session = _CDPSession()

            def trigger():
                session.emit('Browser.downloadWillBegin', {
                    'guid': 'test', 'frameId': 'owner', 'suggestedFilename': 'expected.csv'})
                session.emit('Browser.downloadProgress', {
                    'guid': 'test', 'state': 'completed', 'filePath': str(path)})

            result = capture_native_edge_download(
                _Browser(session), _Page(), trigger, expected_filename=lambda name: name == 'expected.csv')
            path.write_bytes(b'new user content')
            result.remove_if_unchanged()
            self.assertEqual(path.read_bytes(), b'new user content')
            path = path.rename(Path(folder) / 'different.csv')
            with self.assertRaisesRegex(ValueError, 'CDP_DOWNLOAD_FILENAME_MISMATCH'):
                capture_native_edge_download(
                    _Browser(session), _Page(), trigger,
                    expected_filename=lambda name: name == 'expected.csv', cancel_on_failure=True)
            self.assertTrue(path.exists())

    def test_unmatched_browser_download_is_not_adopted(self):
        session = _CDPSession()

        def trigger():
            session.emit('Browser.downloadWillBegin', {
                'frameId': 'owner',
                'guid': 'unrelated',
                'suggestedFilename': 'personal.pdf',
            })
            session.emit('Browser.downloadProgress', {
                'guid': 'unrelated', 'state': 'completed',
                'filePath': 'C:/unused/personal.pdf',
            })

        with self.assertRaises(PlaywrightTimeoutError):
            capture_native_edge_download(
                _Browser(session), _Page(), trigger,
                expected_filename=lambda name: name.endswith('.csv'),
                timeout_ms=10,
            )
        self.assertTrue(session.detached)
        self.assertEqual(session.commands[-1], (
            'Browser.setDownloadBehavior',
            {'behavior': 'default', 'eventsEnabled': False}))

    def test_missing_download_path_is_reported_and_behavior_is_restored(self):
        session = _CDPSession()

        def trigger():
            session.emit('Browser.downloadWillBegin', {
                'frameId': 'owner',
                'guid': 'download-no-path',
                'suggestedFilename': 'expected.csv',
            })
            session.emit('Browser.downloadProgress', {
                'guid': 'download-no-path', 'state': 'completed',
            })

        with self.assertRaisesRegex(ValueError, 'CDP_DOWNLOAD_PATH_UNAVAILABLE'):
            capture_native_edge_download(
                _Browser(session), _Page(), trigger,
                expected_filename=lambda name: name == 'expected.csv',
            )
        self.assertTrue(session.detached)
        self.assertEqual(session.commands[-1][1]['eventsEnabled'], False)


if __name__ == '__main__':
    unittest.main()
