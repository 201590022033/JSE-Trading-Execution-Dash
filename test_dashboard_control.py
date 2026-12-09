import unittest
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
