import json
from importlib.metadata import version as package_version
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from application.strategy_radar.viewpoint_browser_connection import (
    DOWNLOAD_CANARY_NAME,
    DOWNLOAD_CANARY_PAYLOAD_SHA256,
    edge_download_canary,
    edge_download_canary_state,
    edge_profile_binding,
)
from scripts import viewpoint_edge_download_canary as canary


class EdgeDownloadCanaryTests(unittest.TestCase):
    def test_success_record_uses_the_installed_playwright_package_version(self):
        with TemporaryDirectory() as folder:
            user_data = Path(folder) / 'User Data'
            (user_data / 'Default').mkdir(parents=True)
            (user_data / 'Local State').write_text(json.dumps({
                'profile': {
                    'last_active_profiles': ['Default'],
                    'info_cache': {'Default': {'name': 'Open profile'}},
                },
            }), encoding='utf-8')
            config = {
                'user_data_dir': str(user_data),
                'websocket_path': '/devtools/browser/test',
            }
            record = canary._write_canary_record(
                folder, browser_version='Edg/158.0', config=config)

            saved = json.loads(
                (Path(folder) / DOWNLOAD_CANARY_NAME).read_text(encoding='utf-8'))
            self.assertEqual(record, saved)
            self.assertEqual(saved['playwright_version'], package_version('playwright'))
            self.assertEqual(
                saved['payload_sha256'], DOWNLOAD_CANARY_PAYLOAD_SHA256)
            self.assertTrue(all(saved[key] == value for key, value in
                                edge_profile_binding(config).items()))
            self.assertEqual(
                edge_download_canary_state(
                    folder, browser_version='Edg/158.0', config=config),
                'CDP_DOWNLOAD_CANARY_READY')
            self.assertIsNotNone(edge_download_canary(folder, config=config))

    def test_canary_exits_without_connecting_when_edge_debugging_is_disabled(self):
        with TemporaryDirectory() as folder:
            user_data = Path(folder) / 'User Data'
            (user_data / 'Default').mkdir(parents=True)
            (user_data / 'Local State').write_text(json.dumps({
                'profile': {
                    'last_active_profiles': ['Default'],
                    'info_cache': {'Default': {'name': 'Open profile'}},
                },
            }), encoding='utf-8')
            config = {
                'user_data_dir': str(user_data),
                'websocket_path': '/devtools/browser/test',
            }
            canary._write_canary_record(
                folder, browser_version='Edg/158.0', config=config)
            with patch.object(canary, 'load_edge_connection_config', return_value=None):
                result = canary.run_canary(folder)
            self.assertEqual(result, {'state': 'CDP_ENDPOINT_UNAVAILABLE'})
            pending = json.loads((Path(folder) / DOWNLOAD_CANARY_NAME).read_text(
                encoding='utf-8'))
            self.assertEqual(pending['status'], 'PENDING')
            self.assertEqual(edge_download_canary_state(folder, config=config),
                             'CDP_DOWNLOAD_CANARY_REQUIRED')


if __name__ == '__main__':
    unittest.main()
