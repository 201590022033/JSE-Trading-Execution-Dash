import hmac
from pathlib import Path
import secrets
from threading import Lock, Thread
from urllib.parse import urlsplit

from flask import Blueprint, g, jsonify, request


class DashboardControl:
    def __init__(self, token='', root=None, owner_probe=None, browser_probe=None):
        self._token = token
        self._root = Path(root).resolve() if root else Path(__file__).resolve().parents[1]
        self._owner_probe = owner_probe
        self._browser_probe = browser_probe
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

    @staticmethod
    def _local_browser_request():
        if request.remote_addr not in ('127.0.0.1', '::1'):
            return False
        try:
            host = urlsplit('//' + request.host).hostname
        except ValueError:
            return False
        return host in {'127.0.0.1', '::1', 'localhost'}

    @classmethod
    def _same_origin_browser_request(cls):
        if not cls._local_browser_request():
            return False
        origin = request.headers.get('Origin', '')
        try:
            parsed = urlsplit(origin)
        except ValueError:
            return False
        if (parsed.scheme != request.scheme or parsed.netloc.casefold()
                != request.host.casefold() or parsed.path or parsed.query or parsed.fragment):
            return False
        fetch_site = request.headers.get('Sec-Fetch-Site')
        return fetch_site in (None, 'same-origin')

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

        @bp.get('/api/system/control/viewpoint')
        def viewpoint_status():
            if not self._local_browser_request():
                return jsonify(error='Local dashboard access required'), 403
            from application.strategy_radar.viewpoint_supervisor import (
                failed_collector_recovery_status,
            )
            token = secrets.token_urlsafe(32)
            response = jsonify(**failed_collector_recovery_status(self._root),
                               csrf_token=token)
            response.headers['Cache-Control'] = 'no-store'
            response.set_cookie(
                'viewpoint_recovery_csrf', token, max_age=300, httponly=True,
                secure=request.is_secure, samesite='Strict',
                path='/api/system/control/viewpoint')
            return response

        @bp.post('/api/system/control/viewpoint/recover')
        def recover_viewpoint():
            if not self._same_origin_browser_request():
                return jsonify(error='Same-origin local dashboard request required'), 403
            supplied = request.headers.get('X-ViewPoint-Recovery-CSRF', '')
            cookie = request.cookies.get('viewpoint_recovery_csrf', '')
            if (not supplied or not cookie or not hmac.compare_digest(cookie, supplied)):
                return jsonify(error='Local recovery token is missing or expired'), 403
            body = request.get_json(silent=True)
            if body != {'action': 'recover_failed_collector'}:
                return jsonify(error='Unsupported collector action'), 400
            from application.strategy_radar.viewpoint_supervisor import (
                request_failed_collector_recovery,
            )
            result = request_failed_collector_recovery(
                self._root, owner_probe=self._owner_probe,
                browser_probe=self._browser_probe)
            status = 202 if result.get('state') == 'FAILED_RECOVERY_REQUESTED' else (
                503 if result.get('state') in {
                    'SUPERVISOR_STATE_INVALID', 'RECOVERY_STATE_UNAVAILABLE',
                    'RECOVERY_ADMISSION_LOCK_TIMEOUT',
                } else 409)
            response = jsonify(result)
            response.headers['Cache-Control'] = 'no-store'
            return response, status

        return bp
