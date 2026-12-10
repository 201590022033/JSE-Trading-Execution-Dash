import unittest
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo
from threading import Event, Thread
from urllib.request import Request, urlopen

from flask import Flask
from werkzeug.serving import make_server

from application.dashboard_control import DashboardControl


class FakeServer:
    def __init__(self):
        self.stopped = Event()

    def shutdown(self):
        self.stopped.set()


def create_client(control):
    app = Flask(__name__)
    app.before_request(control.begin_request)
    app.teardown_request(control.end_request)
    app.register_blueprint(control.blueprint())
    return app.test_client()


class DashboardControlTests(unittest.TestCase):
    def test_control_requires_loopback_and_token(self):
        control = DashboardControl('test-token')
        client = create_client(control)

        self.assertEqual(client.get('/api/system/control/status').status_code, 403)
        response = client.get(
            '/api/system/control/status',
            headers={'X-Dashboard-Control-Token': 'test-token'},
            environ_base={'REMOTE_ADDR': '192.0.2.1'})
        self.assertEqual(response.status_code, 403)

    def test_status_excludes_its_own_request(self):
        control = DashboardControl('test-token')
        client = create_client(control)

        response = client.get(
            '/api/system/control/status',
            headers={'X-Dashboard-Control-Token': 'test-token'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['active_requests'], 0)

    def test_shutdown_refuses_while_another_request_is_active(self):
        control = DashboardControl('test-token')
        control.set_server(FakeServer())
        control._active_requests = 1
        client = create_client(control)

        response = client.post(
            '/api/system/control/shutdown',
            headers={'X-Dashboard-Control-Token': 'test-token'})

        self.assertEqual(response.status_code, 409)

    def test_shutdown_requests_server_stop_on_a_separate_thread(self):
        control = DashboardControl('test-token')
        server = FakeServer()
        control.set_server(server)
        client = create_client(control)

        response = client.post(
            '/api/system/control/shutdown',
            headers={'X-Dashboard-Control-Token': 'test-token'})

        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.get_json()['state'], 'STOPPING')
        self.assertTrue(server.stopped.wait(timeout=1))

    def test_shutdown_releases_a_running_werkzeug_server(self):
        control = DashboardControl('test-token')
        app = Flask(__name__)
        app.before_request(control.begin_request)
        app.teardown_request(control.end_request)
        app.register_blueprint(control.blueprint())
        server = make_server('127.0.0.1', 0, app, threaded=True)
        control.set_server(server)
        serving = Thread(target=server.serve_forever)
        serving.start()
        try:
            request = Request(
                f'http://127.0.0.1:{server.server_port}/api/system/control/shutdown',
                headers={'X-Dashboard-Control-Token': 'test-token'},
                method='POST')
            with urlopen(request, timeout=2) as response:
                self.assertEqual(response.status, 202)
            serving.join(timeout=2)
            self.assertFalse(serving.is_alive())
        finally:
            if serving.is_alive():
                server.shutdown()
                serving.join(timeout=2)
            server.server_close()

    def recovery_fixture(self, root):
        folder = Path(root) / 'runtime' / 'local-swing-data' / 'strategy-radar'
        folder.mkdir(parents=True)
        (folder / 'viewpoint-edge-profile').mkdir()
        (folder / 'viewpoint-requests').mkdir()
        now = datetime.now(timezone.utc)
        today = now.astimezone(ZoneInfo('Africa/Johannesburg')).date().isoformat()
        (folder / 'viewpoint-supervisor-state.json').write_text(json.dumps({
            'schema': 'viewpoint-supervisor-state-v1',
            'date_sast': today,
            'attempts': 2,
            'last_start_at_utc': (now - timedelta(hours=2)).isoformat(),
        }), encoding='utf-8')
        (folder / 'viewpoint-collector-lifecycle.json').write_text(json.dumps({
            'state': 'EXITED',
            'exit_reason': 'COLLECTOR_ERROR',
            'error_type': 'TargetClosedError',
            'process_id': 6160,
            'broker_authentication_state': 'UNVERIFIED',
        }), encoding='utf-8')

    def test_viewpoint_recovery_requires_local_same_origin_csrf(self):
        with TemporaryDirectory() as root:
            self.recovery_fixture(root)
            control = DashboardControl(
                root=root, owner_probe=lambda _path: 'FREE',
                browser_probe=lambda _path: 'NONE')
            client = create_client(control)
            status = client.get('/api/system/control/viewpoint')
            self.assertEqual(status.status_code, 200)
            token = status.get_json()['csrf_token']
            cookie = status.headers['Set-Cookie']
            self.assertIn('HttpOnly', cookie)
            self.assertIn('SameSite=Strict', cookie)

            missing = client.post(
                '/api/system/control/viewpoint/recover',
                headers={'Origin': 'http://localhost',
                         'Content-Type': 'application/json'},
                json={'action': 'recover_failed_collector'})
            self.assertEqual(missing.status_code, 403)

            cross_origin = client.post(
                '/api/system/control/viewpoint/recover',
                headers={'Origin': 'https://attacker.example',
                         'X-ViewPoint-Recovery-CSRF': token},
                json={'action': 'recover_failed_collector'})
            self.assertEqual(cross_origin.status_code, 403)

            accepted = client.post(
                '/api/system/control/viewpoint/recover',
                headers={'Origin': 'http://localhost',
                         'Sec-Fetch-Site': 'same-origin',
                         'X-ViewPoint-Recovery-CSRF': token},
                json={'action': 'recover_failed_collector'})
            self.assertEqual(accepted.status_code, 202)
            self.assertEqual(accepted.get_json()['state'], 'FAILED_RECOVERY_REQUESTED')
            self.assertEqual(len(accepted.get_json()['request_id']), 32)

    def test_viewpoint_recovery_status_rejects_nonlocal_clients(self):
        control = DashboardControl(root='.')
        client = create_client(control)
        response = client.get(
            '/api/system/control/viewpoint',
            environ_base={'REMOTE_ADDR': '192.0.2.1'})
        self.assertEqual(response.status_code, 403)

    def test_viewpoint_recovery_status_rejects_host_header_rebinding(self):
        control = DashboardControl(root='.')
        client = create_client(control)
        response = client.get(
            '/api/system/control/viewpoint',
            headers={'Host': 'attacker.example'})
        self.assertEqual(response.status_code, 403)
