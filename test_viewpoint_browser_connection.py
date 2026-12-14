import json
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from importlib.metadata import version as package_version
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from types import SimpleNamespace

from application.strategy_radar import viewpoint_browser_connection as connection


class _Response:
    def __init__(self, value):
        self.value = json.dumps(value).encode('utf-8')

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.value


class EdgeConnectionContractTests(unittest.TestCase):
    def test_one_pending_connection_covers_remaining_supervisor_window(self):
        for utc, expected in (
            ('05:49:59', 1800), ('05:50:00', 36000), ('05:50:51', 35949),
            ('10:21:11', 19729), ('12:12:20', 13060), ('15:19:59', 1801),
            ('15:46:00', 1800), ('15:50:00', 1800), ('21:00:00', 1800),
        ):
            with self.subTest(utc=utc):
                start = datetime.fromisoformat('2026-12-14T' + utc + '+00:00')
                self.assertEqual(connection.edge_wait_seconds(start), expected)
        with self.assertRaises(ValueError):
            connection.edge_wait_seconds(datetime(2026, 12, 14, 7, 50))

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.folder = Path(self.temp.name)
        self.user_data = self.folder / 'edge-user-data'
        (self.user_data / 'Profile 1').mkdir(parents=True)
        (self.user_data / 'Profile 3').mkdir()
        (self.user_data / 'Local State').write_text(json.dumps({
            'profile': {
                'last_used': 'Profile 1',
                'last_active_profiles': ['Profile 1'],
                'info_cache': {
                    'Profile 1': {'name': 'Person 1'},
                    'Profile 3': {'name': 'DeRoux'},
                },
            },
        }), encoding='utf-8')
        self.config_path = self.folder / connection.CONFIG_NAME
        self.config_path.write_text(json.dumps({
            'schema': connection.CONFIG_SCHEMA,
            'endpoint_url': 'http://127.0.0.1:9222',
            'user_data_dir': str(self.user_data),
        }), encoding='utf-8')

    def tearDown(self):
        self.temp.cleanup()

    def test_loads_exact_loopback_profile_contract(self):
        config = connection.load_edge_connection_config(self.folder)
        self.assertEqual(config['endpoint_url'], 'http://127.0.0.1:9222')
        self.assertEqual(config['user_data_dir'], str(self.user_data.resolve()))
        self.assertEqual(config['source'], 'explicit-config')
        self.assertEqual(connection.profile_identity_state(config), 'CDP_PROFILE_READY')

    def test_discovers_edge_inspect_active_port_without_profile_name_pinning(self):
        edge_data = self.folder / 'local-app-data' / 'Microsoft' / 'Edge' / 'User Data'
        (edge_data / 'Profile 8').mkdir(parents=True)
        (edge_data / 'Local State').write_text(json.dumps({
            'profile': {
                'last_active_profiles': ['Profile 8'],
                'info_cache': {'Profile 8': {'name': 'Any profile'}},
            },
        }), encoding='utf-8')
        (edge_data / 'DevToolsActivePort').write_text(
            '49321\n/devtools/browser/test\n', encoding='ascii')
        with patch.dict('os.environ', {'LOCALAPPDATA': str(edge_data.parents[2])}):
            (self.config_path).unlink()
            config = connection.load_edge_connection_config(self.folder)
        self.assertEqual(config['endpoint_url'], 'http://127.0.0.1:49321')
        self.assertEqual(config['user_data_dir'], str(edge_data.resolve()))
        self.assertEqual(config['websocket_path'], '/devtools/browser/test')
        self.assertEqual(config['source'], 'edge-active-port')
        self.assertEqual(connection.profile_identity_state(config), 'CDP_PROFILE_READY')

    def test_rejects_invalid_active_port_file_instead_of_launching_another_profile(self):
        edge_data = self.folder / 'local-app-data' / 'Microsoft' / 'Edge' / 'User Data'
        edge_data.mkdir(parents=True)
        (edge_data / 'DevToolsActivePort').write_text('not-a-port\n', encoding='ascii')
        with patch.dict('os.environ', {'LOCALAPPDATA': str(edge_data.parents[2])}):
            self.config_path.unlink()
            with self.assertRaises(connection.BrowserConnectionError) as raised:
                connection.load_edge_connection_config(self.folder)
        self.assertEqual(raised.exception.state, 'CDP_CONFIG_INVALID')

    def test_rejects_non_loopback_or_malformed_connection_targets(self):
        value = json.loads(self.config_path.read_text(encoding='utf-8'))
        for endpoint in ('http://example.test:9222', 'http://127.0.0.1:abc',
                         'https://127.0.0.1:9222', 'http://127.0.0.1:9222/devtools'):
            with self.subTest(endpoint=endpoint):
                value['endpoint_url'] = endpoint
                self.config_path.write_text(json.dumps(value), encoding='utf-8')
                with self.assertRaises(connection.BrowserConnectionError) as raised:
                    connection.load_edge_connection_config(self.folder)
                self.assertEqual(raised.exception.state, 'CDP_CONFIG_INVALID')

    def test_any_open_profile_is_eligible_but_profile_metadata_must_exist(self):
        config = connection.load_edge_connection_config(self.folder)
        state_path = self.user_data / 'Local State'
        state = json.loads(state_path.read_text(encoding='utf-8'))
        state['profile']['last_active_profiles'] = ['Profile 1', 'Profile 3']
        state_path.write_text(json.dumps(state), encoding='utf-8')
        self.assertEqual(
            connection.profile_identity_state(config), 'CDP_PROFILE_READY')

        state['profile']['last_active_profiles'] = ['Profile 4']
        state_path.write_text(json.dumps(state), encoding='utf-8')
        self.assertEqual(connection.profile_identity_state(config), 'CDP_PROFILE_NOT_FOUND')

    def test_endpoint_pins_verified_loopback_websocket(self):
        config = connection.load_edge_connection_config(self.folder)
        edge_response = {
            'Browser': 'Edg/158.0',
            'webSocketDebuggerUrl': 'ws://localhost:9222/devtools/browser/test',
        }
        state, endpoint = connection.edge_endpoint_info(
            config, open_url=lambda *_args, **_kwargs: _Response(edge_response),
            process_probe=lambda _config: 'CDP_PROCESS_READY')
        self.assertEqual(state, 'CDP_READY')
        self.assertEqual(
            endpoint, 'ws://127.0.0.1:9222/devtools/browser/test')

        edge_response['webSocketDebuggerUrl'] = (
            'ws://192.0.2.1:9222/devtools/browser/test')
        state, endpoint = connection.edge_endpoint_info(
            config, open_url=lambda *_args, **_kwargs: _Response(edge_response),
            process_probe=lambda _config: 'CDP_PROCESS_READY')
        self.assertEqual((state, endpoint), ('CDP_ENDPOINT_MISMATCH', None))

        edge_response['Browser'] = 'Chromium/158.0'
        edge_response['webSocketDebuggerUrl'] = (
            'ws://127.0.0.1:9222/devtools/browser/test')
        state, endpoint = connection.edge_endpoint_info(
            config, open_url=lambda *_args, **_kwargs: _Response(edge_response),
            process_probe=lambda _config: 'CDP_PROCESS_READY')
        self.assertEqual((state, endpoint), ('CDP_BROWSER_MISMATCH', None))

        config['websocket_path'] = '/devtools/browser/test'
        edge_response['Browser'] = 'Edg/158.0'
        edge_response['webSocketDebuggerUrl'] = (
            'ws://127.0.0.1:9222/devtools/browser/other')
        state, endpoint = connection.edge_endpoint_info(
            config, open_url=lambda *_args, **_kwargs: _Response(edge_response),
            process_probe=lambda _config: 'CDP_PROCESS_READY')
        self.assertEqual((state, endpoint), ('CDP_ENDPOINT_MISMATCH', None))

    def test_edge_inspect_active_port_uses_approved_websocket_without_http_discovery(self):
        config = connection.load_edge_connection_config(self.folder)
        config.update({
            'source': 'edge-active-port',
            'port': 49321,
            'websocket_path': '/devtools/browser/approved-instance',
        })
        calls = []
        state, endpoint = connection.edge_endpoint_info(
            config,
            open_url=lambda *_args, **_kwargs: calls.append(True),
            process_probe=lambda _config: 'CDP_PROCESS_READY')
        self.assertEqual(state, 'CDP_READY')
        self.assertEqual(
            endpoint,
            'ws://127.0.0.1:49321/devtools/browser/approved-instance')
        self.assertEqual(calls, [])
        self.assertNotIn('browser_version', config)

    def test_endpoint_redirect_is_not_followed(self):
        config = connection.load_edge_connection_config(self.folder)
        state, endpoint = connection.edge_endpoint_info(
            config,
            open_url=lambda *_args, **_kwargs: (_ for _ in ()).throw(
                HTTPError('http://127.0.0.1:9222/json/version', 302,
                          'redirect refused', {}, None)),
            process_probe=lambda _config: 'CDP_PROCESS_READY')
        self.assertEqual((state, endpoint), ('CDP_ENDPOINT_UNAVAILABLE', None))

    def test_edge_process_probe_requires_the_exact_listener_and_user_data_root(self):
        config = connection.load_edge_connection_config(self.folder)
        scripts = []

        def run_with(output):
            def run(args, **kwargs):
                scripts.append(args[-1])
                return SimpleNamespace(stdout=output, returncode=0)
            return connection.edge_process_state(
                config, powershell='powershell.exe',
                run=run)

        self.assertEqual(run_with('CDP_PROCESS_READY\r\n'), 'CDP_PROCESS_READY')
        self.assertEqual(run_with('CDP_PROCESS_MISMATCH\r\n'), 'CDP_PROCESS_MISMATCH')
        self.assertEqual(run_with('CDP_PROCESS_AMBIGUOUS\r\n'), 'CDP_PROCESS_AMBIGUOUS')
        self.assertEqual(run_with('CDP_PROCESS_PROBE_UNAVAILABLE\r\n'),
                         'CDP_PROCESS_PROBE_UNAVAILABLE')
        self.assertEqual(run_with('CDP_PROFILE_MISMATCH\r\n'), 'CDP_PROFILE_MISMATCH')
        self.assertEqual(run_with('CDP_ENDPOINT_UNAVAILABLE\r\n'),
                         'CDP_ENDPOINT_UNAVAILABLE')
        self.assertTrue(all('Get-NetTCPConnection' in script for script in scripts))
        self.assertTrue(all("LocalAddress -ne '127.0.0.1'" in script
                            for script in scripts))
        self.assertTrue(all('Get-AuthenticodeSignature' in script for script in scripts))
        self.assertTrue(all('WindowsIdentity' in script for script in scripts))

    def test_attached_collector_requires_a_passed_download_canary(self):
        self.assertEqual(
            connection.edge_download_canary_state(self.folder),
            'CDP_DOWNLOAD_CANARY_REQUIRED')
        config = connection.load_edge_connection_config(self.folder)
        config['websocket_path'] = '/devtools/browser/test'
        binding = connection.edge_profile_binding(config)
        (self.folder / connection.DOWNLOAD_CANARY_NAME).write_text(json.dumps({
            'schema': connection.DOWNLOAD_CANARY_SCHEMA,
            'status': 'PASSED',
            'tested_at_utc': datetime.now(timezone.utc).isoformat(),
            'browser_version': 'Edg/158.0',
            'playwright_version': package_version('playwright'),
            'payload_sha256': connection.DOWNLOAD_CANARY_PAYLOAD_SHA256,
            'download_event_verified': True,
            'download_path_verified': True,
            **binding,
        }), encoding='utf-8')
        self.assertEqual(
            connection.edge_download_canary_state(self.folder, config=config),
            'CDP_DOWNLOAD_CANARY_READY')
        self.assertEqual(
            connection.edge_download_canary_state(
                self.folder, browser_version='Edg/other',
                config=connection.load_edge_connection_config(self.folder)),
            'CDP_DOWNLOAD_CANARY_REQUIRED')

        state_path = self.user_data / 'Local State'
        state = json.loads(state_path.read_text(encoding='utf-8'))
        state['profile']['last_active_profiles'] = ['Profile 3']
        state_path.write_text(json.dumps(state), encoding='utf-8')
        self.assertEqual(
            connection.edge_download_canary_state(
                self.folder, config=connection.load_edge_connection_config(self.folder)),
            'CDP_DOWNLOAD_CANARY_REQUIRED')
        state['profile']['last_active_profiles'] = ['Profile 1']
        state_path.write_text(json.dumps(state), encoding='utf-8')

        record = json.loads(
            (self.folder / connection.DOWNLOAD_CANARY_NAME).read_text(encoding='utf-8'))
        record['download_event_verified'] = False
        (self.folder / connection.DOWNLOAD_CANARY_NAME).write_text(
            json.dumps(record), encoding='utf-8')
        self.assertEqual(
            connection.edge_download_canary_state(self.folder),
            'CDP_DOWNLOAD_CANARY_REQUIRED')

    def test_unverified_or_unavailable_process_blocks_endpoint_probe(self):
        config = connection.load_edge_connection_config(self.folder)
        called = []
        state, endpoint = connection.edge_endpoint_info(
            config,
            open_url=lambda *_args, **_kwargs: called.append(True),
            process_probe=lambda _config: 'CDP_PROFILE_MISMATCH')
        self.assertEqual((state, endpoint), ('CDP_PROFILE_MISMATCH', None))
        self.assertEqual(called, [])


if __name__ == '__main__':
    unittest.main()
