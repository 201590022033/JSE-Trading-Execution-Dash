import hmac
from threading import Lock, Thread

from flask import Blueprint, g, jsonify, request


class DashboardControl:
    def __init__(self, token=''):
        self._token = token
        self._lock = Lock()
        self._active_requests = 0
        self._server = None
        self._stopping = False

    def begin_request(self):
        with self._lock:
            self._active_requests += 1
        g.dashboard_control_request = True

    def end_request(self, error=None):
        if getattr(g, 'dashboard_control_request', False):
            with self._lock:
                self._active_requests -= 1

    def set_server(self, server):
        with self._lock:
            self._server = server
            self._stopping = False

    def _authorized(self):
        supplied = request.headers.get('X-Dashboard-Control-Token', '')
        return (request.remote_addr in ('127.0.0.1', '::1') and
                bool(self._token) and
                hmac.compare_digest(self._token, supplied))

    def blueprint(self):
        bp = Blueprint('dashboard_control', __name__)

        @bp.get('/api/system/control/status')
        def status():
            if not self._authorized():
                return jsonify(error='Local dashboard control authorization required'), 403
            with self._lock:
                active = max(0, self._active_requests - 1)
                state = 'STOPPING' if self._stopping else 'RUNNING'
            return jsonify(state=state, active_requests=active, live_execution=False)

        @bp.post('/api/system/control/shutdown')
        def shutdown():
            if not self._authorized():
                return jsonify(error='Local dashboard control authorization required'), 403
            with self._lock:
                if self._active_requests > 1:
                    return jsonify(error='Dashboard has active requests'), 409
                if self._server is None:
                    return jsonify(error='Dashboard server is not controllable'), 503
                if self._stopping:
                    return jsonify(error='Dashboard shutdown is already in progress'), 409
                self._stopping = True
                server = self._server
            Thread(target=server.shutdown, name='dashboard-shutdown', daemon=True).start()
            return jsonify(state='STOPPING', live_execution=False), 202

        return bp
