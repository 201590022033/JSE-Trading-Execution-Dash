"""Local same-origin controls for the developing daily report."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from threading import Lock, Thread
from urllib.parse import urlsplit
from flask import Blueprint, jsonify, request
from .config import load_mail_env
from .mail import DeliveryError, MailConfig, deliver
from .report import build, render
from .sources import collect
from .storage import delivered_snapshots, last_snapshot, write_report
from .weekly import summarize
from application.opportunities.session_freshness import latest_expected_session


def create_daily_report_blueprint(root):
    bp = Blueprint('daily_report', __name__)
    folder = Path(root) / 'runtime' / 'daily-report'
    settings_file = folder / 'settings.json'
    lock = Lock()
    state = {'status': 'IDLE', 'message': 'No report job running.', 'preview': None}

    def local():
        host = urlsplit('//' + request.host).hostname
        return request.remote_addr in ('127.0.0.1', '::1') and host in ('localhost', '127.0.0.1', '::1')

    def mutation():
        if not local() or not request.is_json:
            return False
        origin = request.headers.get('Origin')
        if origin:
            parsed = urlsplit(origin)
            return parsed.scheme in ('http', 'https') and parsed.netloc == request.host
        return True

    def config_path():
        try:
            value = json.loads(settings_file.read_text(encoding='utf-8'))['env_file']
            return Path(value) if isinstance(value, str) else None
        except (OSError, ValueError, KeyError, TypeError):
            return None

    @bp.get('/api/v1/daily-report/status')
    def status():
        if not local():
            return jsonify(error='Local dashboard only'), 403
        path = config_path()
        try:
            MailConfig.from_mapping(load_mail_env(path)) if path else None
            configured = bool(path)
        except (OSError, UnicodeError, DeliveryError):
            configured = False
        return jsonify(status=state['status'], message=state['message'], configured=configured,
                       preview_available=state['preview'] is not None, scheduled=False,
                       implementation='IN_PROGRESS', live_execution=False)

    @bp.post('/api/v1/daily-report/config')
    def configure():
        if not mutation():
            return jsonify(error='Local same-origin JSON required'), 403
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or set(body) != {'env_file'} or not isinstance(body['env_file'], str):
            return jsonify(error='Provide the local configuration file path.'), 422
        path = Path(body['env_file'])
        if not path.is_absolute() or '.env' not in path.name.lower():
            return jsonify(error='Provide an absolute path to an environment file.'), 422
        try:
            MailConfig.from_mapping(load_mail_env(path))
            folder.mkdir(parents=True, exist_ok=True)
            temporary = settings_file.with_suffix('.tmp')
            temporary.write_text(json.dumps({'env_file': str(path)}), encoding='utf-8')
            temporary.replace(settings_file)
        except (OSError, UnicodeError, DeliveryError):
            return jsonify(error='The file could not be read or mail settings are incomplete.'), 422
        return jsonify(configured=True)

    def run(job):
        try:
            if job == 'test':
                path = config_path()
                if path is None:
                    raise DeliveryError('Select the mail configuration file first.')
                config = MailConfig.from_mapping(load_mail_env(path))
                deliver(config, 'JSE Dash · email setup test',
                        'This is a test of the JSE Dash email connection. The morning report is still being built.\n',
                        '<html><body><p>This is a test of the JSE Dash email connection. The morning report is still being built.</p></body></html>')
                state.update(status='COMPLETE', message='Test email accepted by the mail server.')
            else:
                now = datetime.now(timezone.utc)
                session = latest_expected_session(now)
                if session is None:
                    raise ValueError('JSE calendar not verified for this date.')
                report = build(collect(session), now, last_snapshot(folder))
                report['weekly'] = summarize(delivered_snapshots(folder), now.astimezone(timezone(timedelta(hours=2))).date())
                _, plain, html = render(report)
                write_report(folder, report, plain, html)
                state.update(status='COMPLETE', message='Preview generated. Report features are still being completed.', preview=plain)
        except DeliveryError as exc:
            state.update(status='FAILED', message=str(exc))
        except Exception:
            state.update(status='FAILED', message='Report operation failed. Check local configuration and dashboard availability.')
        finally:
            lock.release()

    @bp.post('/api/v1/daily-report/run')
    def start():
        if not mutation():
            return jsonify(error='Local same-origin JSON required'), 403
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or set(body) != {'action'} or body['action'] not in ('preview', 'test'):
            return jsonify(error='Invalid action.'), 422
        if not lock.acquire(blocking=False):
            return jsonify(error='A report operation is already running.'), 409
        state.update(status='RUNNING', message='Report operation in progress.')
        try:
            Thread(target=run, args=(body['action'],), daemon=True, name='daily-report').start()
        except Exception:
            lock.release()
            state.update(status='FAILED', message='Could not start report operation.')
            return jsonify(error=state['message']), 503
        return jsonify(status='RUNNING'), 202

    @bp.get('/api/v1/daily-report/preview')
    def preview():
        if not local():
            return jsonify(error='Local dashboard only'), 403
        return jsonify(text=state['preview'], implementation='IN_PROGRESS')

    @bp.after_request
    def no_store(response):
        response.headers['Cache-Control'] = 'no-store'
        return response

    return bp
