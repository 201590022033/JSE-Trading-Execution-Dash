"""Connected account display and authenticated manual journal; no order routes."""
from pathlib import Path
import re
from flask import Blueprint, jsonify, request
from application.dashboard_control import DashboardControl
from application.opportunities.operator_api import has_access
from application.strategy_radar.viewpoint_portfolio_requests import (
    portfolio_collector_status, portfolio_refresh_status, request_portfolio_refresh,
)
from connected_accounts import connected_snapshot
from manual_demo_journal import ManualDemoJournal


_CAPTURE_ERRORS = {
    'COLLECTOR_STARTING': (409, 'The collector is connecting to Edge. Check for a DevTools prompt in the open window.'),
    'BROKER_TAB_UNAVAILABLE': (409, 'Edge connected but the collector could not find an OST or ViewPoint tab.'),
    'BROKER_TAB_PENDING': (409, 'Edge is connected. The collector is waiting for the existing OST or ViewPoint page to finish loading.'),
    'BROKER_CONTEXT_LOST': (409, 'The collector lost its verified broker tab and stopped. The last saved portfolio may be stale.'),
    'EDGE_CONNECTION_TIMED_OUT': (409, 'The Edge connection window expired. An old prompt cannot reconnect the collector.'),
    'EDGE_CONNECTION_UNAVAILABLE': (409, 'The collector cannot reach the open Edge session. Check remote debugging in Edge.'),
    'BROKER_TABS_AMBIGUOUS': (409, 'The collector found competing broker tabs or profiles. It needs one OST session.'),
    'AUTHENTICATION_REQUIRED': (409, 'The existing Standard Bank session requires authentication.'),
    'COLLECTOR_MAINTENANCE': (409, 'The serialized Standard Bank collector is being serviced.'),
    'COLLECTOR_UNAVAILABLE': (409, 'The existing Standard Bank collector has no verified running session.'),
    'COLLECTOR_BUSY': (503, 'The ViewPoint request queue is temporarily busy.'),
    'RATE_LIMITED': (429, 'A manual portfolio capture was requested recently. Wait 30 seconds before retrying.'),
}


def create_connected_blueprint(factory, provider=connected_snapshot, *, root=None):
    bp = Blueprint('connected_portfolio', __name__)
    root = Path(root) if root is not None else Path(__file__).resolve().parent

    @bp.get('/api/portfolio/accounts')
    def accounts():
        result = provider()
        # Future real-account adapters must not expose financial data anonymously.
        access = has_access()
        if not access:
            result = {**result, 'accounts': [a for a in result['accounts'] if a['environment'] == 'DEMO'],
                      'groups': {k: v for k, v in result['groups'].items() if k == 'DEMO'}}
            result.pop('portfolio_snapshot', None)
        else:
            collector = portfolio_collector_status(root)
            state = collector['state']
            result = {**result, 'portfolio_collector': {
                **collector,
                'message': ('Automatic portfolio checks every five minutes.' if state == 'READY'
                            else _CAPTURE_ERRORS[state][1]),
            }}
        response = jsonify(**result, control_access=access)
        response.headers['Cache-Control'] = 'no-store'
        return response

    @bp.post('/api/portfolio/accounts/standard-bank/refresh')
    def refresh_standard_bank_portfolio():
        if not has_access():
            return jsonify(error='Unlock the portfolio with your portfolio access key.'), 401
        if not DashboardControl._same_origin_browser_request():
            return jsonify(error='The capture must be requested from the local dashboard.'), 403
        if request.get_json(silent=True) != {}:
            return jsonify(error='The portfolio capture takes no broker inputs.'), 400
        result = request_portfolio_refresh(root)
        if result['state'] == 'QUEUED':
            status = 202
        else:
            status, error = _CAPTURE_ERRORS[result['state']]
            result['error'] = error
        response = jsonify(result)
        response.headers['Cache-Control'] = 'no-store'
        return response, status

    @bp.get('/api/portfolio/accounts/standard-bank/refresh/<request_id>')
    def standard_bank_portfolio_refresh_status(request_id):
        if not has_access():
            return jsonify(error='Unlock the portfolio with your portfolio access key.'), 401
        if not DashboardControl._local_browser_request():
            return jsonify(error='Local dashboard access required.'), 403
        result = portfolio_refresh_status(root, request_id)
        response = jsonify(result)
        response.headers['Cache-Control'] = 'no-store'
        return response

    @bp.route('/api/portfolio/accounts/<key>/trades', methods=['GET', 'POST'])
    @bp.post('/api/portfolio/accounts/<key>/trades/<trade_id>/close')
    def trades(key, trade_id=None):
        if not has_access():
            return jsonify(error='Unlock the journal with your portfolio access key'), 401
        if not re.fullmatch('[a-f0-9]{24}', key):
            return jsonify(error='Invalid account identity'), 422
        repo = factory()
        try:
            journal = ManualDemoJournal(repo)
            if request.method == 'GET':
                return jsonify(journal.review(key))
            body = request.get_json(silent=True)
            if trade_id:
                result = journal.close(key, trade_id, body)
            else:
                account = next((a for a in provider()['accounts'] if a['key'] == key), None)
                if not account:
                    raise ValueError('Connected account unavailable')
                result = journal.open(account, body)
            return jsonify(record=result, order_submitted=False), 200
        except ValueError as exc:
            return jsonify(error=str(exc)), 422
        finally:
            repo.close()

    @bp.errorhandler(Exception)
    def unavailable(exc):
        from werkzeug.exceptions import HTTPException
        if isinstance(exc, HTTPException):
            return exc
        return jsonify(error='Connected portfolio unavailable; retry with the same trade ID if a save was interrupted'), 503
    return bp
