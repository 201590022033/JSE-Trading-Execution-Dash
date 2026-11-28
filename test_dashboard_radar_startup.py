"""Dashboard startup must not wait for the research radar to initialize."""
from contextlib import redirect_stderr
from io import StringIO
import json
import os
import socket
import threading
import unittest
from unittest.mock import Mock, patch
from urllib.request import urlopen

import app as dashboard


class DashboardRadarStartupTests(unittest.TestCase):
    def test_local_macro_join_uses_only_expected_local_pair(self):
        legacy='postgresql://user:pass@127.0.0.1:55432/trading_local_20261015'
        macro='postgresql://user:pass@localhost:5433/trading'
        with patch.dict('os.environ', {'DATABASE_URL': legacy}, clear=True), \
             patch('dotenv.dotenv_values', return_value={'DATABASE_URL': macro}):
            self.assertEqual(dashboard.event_preparation_database_url(), macro)
        with patch.dict('os.environ', {'DATABASE_URL': legacy}, clear=True), \
             patch('dotenv.dotenv_values', return_value={'DATABASE_URL': 'postgresql://remote:5433/trading'}):
            self.assertIsNone(dashboard.event_preparation_database_url())
        with patch.dict('os.environ', {'DATABASE_URL': legacy, 'RAILWAY_ENVIRONMENT_ID': 'production'}, clear=True):
            self.assertIsNone(dashboard.event_preparation_database_url())

    def test_slow_radar_initialization_does_not_block_and_still_starts(self):
        entered = threading.Event()
        release = threading.Event()
        radar = Mock()
        screen = Mock(snapshot={'schema': 'fixture'})

        def slow_service():
            entered.set()
            release.wait(5)
            return radar

        with patch.object(dashboard, 'zebra_research_screen', screen), \
             patch.object(dashboard, 'strategy_radar_service', side_effect=slow_service):
            thread = dashboard.start_strategy_radar_background()
            try:
                self.assertTrue(entered.wait(2))
                self.assertTrue(thread.is_alive())
            finally:
                release.set()
                thread.join(5)
            self.assertFalse(thread.is_alive())
        radar.reconcile.assert_called_once_with(screen.snapshot, start_worker=False)
        radar.start.assert_called_once_with()

    def test_no_screen_creates_no_thread(self):
        with patch.object(dashboard, 'zebra_research_screen', None):
            self.assertIsNone(dashboard.start_strategy_radar_background())

    def test_other_server_modes_use_existing_socketio_launcher(self):
        with patch.object(dashboard.socketio.server.eio, 'async_mode', 'gevent'), \
             patch.object(dashboard, 'start_dashboard_workers') as workers, \
             patch.object(dashboard.socketio, 'run') as run:
            dashboard.run_dashboard('127.0.0.1', 5123)
        workers.assert_called_once_with()
        run.assert_called_once_with(dashboard.app, host='127.0.0.1', port=5123,
                                    debug=False, allow_unsafe_werkzeug=True)

    @unittest.skipUnless(os.name == 'nt', 'Windows socket exclusivity')
    def test_existing_reusable_listener_blocks_startup_before_workers(self):
        # The previously deployed Werkzeug listener has SO_REUSEADDR enabled.
        with socket.socket() as legacy:
            legacy.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            legacy.bind(('127.0.0.1', 0))
            legacy.listen()
            with patch.object(dashboard.socketio.server.eio, 'async_mode', 'threading'), \
                 patch.object(dashboard, 'start_dashboard_workers') as workers, \
                 redirect_stderr(StringIO()), self.assertRaises(SystemExit) as failure:
                dashboard.run_dashboard(*legacy.getsockname())
            self.assertEqual(failure.exception.code, 1)
            workers.assert_not_called()

    @unittest.skipUnless(os.name == 'nt', 'Windows socket exclusivity')
    def test_exclusive_listener_rejects_second_bind_and_serves_socketio(self):
        from flask import Flask
        from flask_socketio import SocketIO
        from simple_websocket import Client

        fixture = Flask(__name__)
        SocketIO(fixture, async_mode='threading')
        with dashboard.WindowsDashboardServer('127.0.0.1', 0, fixture) as server:
            with socket.socket() as contender:
                contender.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                with self.assertRaises(OSError):
                    contender.bind(server.server_address)

            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                address = f'127.0.0.1:{server.port}/socket.io/?EIO=4&transport='
                with urlopen(f'http://{address}polling', timeout=3) as response:
                    self.assertTrue(json.loads(response.read()[1:])['sid'])
                client = Client.connect(f'ws://{address}websocket')
                try:
                    self.assertTrue(json.loads(client.receive(timeout=3)[1:])['sid'])
                    client.send('40')
                    self.assertTrue(client.receive(timeout=3).startswith('40'))
                finally:
                    client.close()
            finally:
                server.shutdown()
                thread.join(5)
            self.assertFalse(thread.is_alive())
