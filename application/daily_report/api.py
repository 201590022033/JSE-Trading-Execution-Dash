"""Local same-origin controls for the developing daily report."""
from datetime import datetime, timezone
import hmac
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
from threading import Lock, Thread
from urllib.parse import urlsplit
from flask import Blueprint, jsonify, request
from .config import journal_token, load_mail_env, scoped_journal_token_from_file
from .mail import DeliveryError, MailConfig, deliver
from .assembly import prepare
from .storage import latest_preview


def _schedule_shell():
    """Prefer the installed PowerShell 7 without changing execution policy."""
    found = shutil.which('pwsh.exe')
    if found:
        return found
    candidates = [Path(os.environ.get('ProgramFiles', 'C:/Program Files')) / 'PowerShell/7/pwsh.exe',
                  Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe']
    return str(next((path for path in candidates if path.is_file()), 'powershell.exe'))


def create_daily_report_blueprint(root, radar_ready=lambda: False, news_peek=lambda: None, repository_factory=None):
    bp = Blueprint('daily_report', __name__)
    folder = Path(root) / 'runtime' / 'daily-report'
    settings_file = folder / 'settings.json'
    lock = Lock()
    state = {'status': 'IDLE', 'message': 'No report job running.', 'preview': None}
    schedule_cache = {'checked_at': 0.0, 'value': None}

    def schedule_status():
        now = time.monotonic()
        if now - schedule_cache['checked_at'] < 30:
            return schedule_cache['value']
        if os.name != 'nt':
            return None
        try:
            command = "$ErrorActionPreference='Stop'; $t=@(Get-ScheduledTask | Where-Object { $_.TaskName -eq 'JSE Dash Morning Report' }); if ($t.Count -eq 0) { 'MISSING' } elseif ($t.Count -ne 1) { 'UNKNOWN' } elseif ($t[0].State -eq 'Disabled') { 'DISABLED' } else { 'PRESENT' }"
            result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', command],
                                    capture_output=True, timeout=5,
                                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            output = result.stdout.strip() if result.returncode == 0 else b''
            value = True if output == b'PRESENT' else False if output in (b'MISSING', b'DISABLED') else None
        except (OSError, subprocess.TimeoutExpired):
            value = None
        schedule_cache.update(checked_at=now, value=value)
        return value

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

    def last_delivery():
        try:
            data = json.loads((folder / 'run-state.json').read_text(encoding='utf-8'))
            return {key: data.get(key) for key in ('state', 'updated_at')}
        except (OSError, ValueError, AttributeError):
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
                       preview_available=state['preview'] is not None or latest_preview(folder) is not None,
                       scheduled=schedule_status(), last_delivery=last_delivery(),
                       schedule_controls_enabled=os.name == 'nt' and os.environ.get('JSE_REPORT_SCHEDULING_ENABLED') == '1',
                       implementation='AVAILABLE', live_execution=False)

    @bp.get('/api/v1/daily-report/capture')
    def capture_status():
        if not local():
            return jsonify(error='Local dashboard only'), 403
        from .capture import latest_capture
        return jsonify(latest_capture(root, datetime.now(timezone.utc)))

    @bp.get('/api/v1/daily-report/monitor')
    def monitor_snapshot():
        if not local():
            return jsonify(error='Local dashboard only'), 403
        from .monitor_snapshot import read_monitor
        return jsonify(read_monitor(root, datetime.now(timezone.utc)))

    @bp.get('/api/v1/daily-report/radar-ready')
    def radar_readiness():
        if not local():
            return jsonify(error='Local dashboard only'), 403
        database = os.environ.get('DATABASE_URL', '').lower()
        return jsonify(ready=bool(radar_ready()),
                       repository_reads_safe=database.startswith(('postgresql://', 'postgres://')))

    @bp.get('/api/v1/daily-report/health')
    def report_health():
        if not local():
            return jsonify(error='Local dashboard only'), 403
        return jsonify(status='ok', scope='DASHBOARD_REACHABLE_DATABASE_NOT_CHECKED', live_execution=False)

    @bp.get('/api/v1/daily-report/news')
    def cached_news():
        if not local():
            return jsonify(error='Local dashboard only'), 403
        return jsonify(news_peek() or {'state': 'NOT_LOADED', 'data': None})

    @bp.get('/api/v1/daily-report/source-policies')
    def retained_source_policies():
        if not local():
            return jsonify(error='Local dashboard only'), 403
        if repository_factory is None or not os.environ.get('DATABASE_URL', '').lower().startswith(('postgresql://', 'postgres://')):
            return jsonify(error='Read-only source registry unavailable'), 503
        repository = None
        try:
            repository = repository_factory()
            rows = repository._job_sql('SELECT source_id,source_name,authority_tier,weight FROM source_policies ORDER BY source_id LIMIT ?', (500,), rows=True)
            return jsonify(policies=[{'source_id': row[0], 'source_name': row[1],
                                     'authority_tier': row[2], 'weight': row[3]} for row in rows],
                           limited=len(rows) == 500)
        except Exception:
            return jsonify(error='Retained source registry unavailable'), 503
        finally:
            if repository is not None:
                repository.close()

    @bp.get('/api/v1/daily-report/journal')
    def retained_journal():
        if not local():
            return jsonify(error='Local dashboard only'), 403
        from application.opportunities.operator_api import has_access
        # A distinct read-only report credential never grants portfolio-control
        # access. The existing operator credential continues to work unchanged.
        header = request.headers.get('Authorization', '')
        supplied = header[7:] if header.startswith('Bearer ') else ''
        try:
            expected_tokens = [os.environ.get('JSE_REPORT_JOURNAL_TOKEN', '')]
            for token_path in (Path(root) / '.env.local', config_path()):
                token = scoped_journal_token_from_file(token_path)
                if token:
                    expected_tokens.append(token)
            report_access = bool(supplied) and any(
                expected and hmac.compare_digest(expected, supplied)
                for expected in expected_tokens)
        except TypeError:
            report_access = False
        if not has_access() and not report_access:
            return jsonify(error='Journal access required'), 401
        if repository_factory is None or not os.environ.get('DATABASE_URL', '').lower().startswith(('postgresql://', 'postgres://')):
            return jsonify(error='Read-only journal repository unavailable'), 503
        from manual_demo_journal import ManualDemoJournal, PREFIX
        import re
        repository = None
        try:
            repository = repository_factory()
            rows = repository._job_sql('SELECT account_id FROM paper_accounts WHERE account_id LIKE ? ORDER BY account_id LIMIT ?',
                                       (PREFIX + '%', 21), rows=True)
            trades, partial = [], len(rows) > 20
            for row in rows[:20]:
                account = row[0]
                key = account[len(PREFIX):] if isinstance(account, str) and account.startswith(PREFIX) else ''
                if not re.fullmatch(r'[a-f0-9]{24}', key):
                    partial = True
                    continue
                items = ManualDemoJournal(repository).review(key).get('trades', [])
                partial = partial or len(items) >= 1000
                for item in items:
                    entry, closure = item.get('entry') or {}, item.get('closure')
                    trades.append({'entry': {k: entry.get(k) for k in ('trade_id', 'instrument', 'direction', 'quantity', 'entry_price', 'opened_at', 'notes', 'account_currency')},
                                   'closure': {k: closure.get(k) for k in ('exit_price', 'closed_at', 'net_pnl', 'notes', 'account_currency')} if closure else None,
                                   'r_multiple': item.get('r_multiple'),
                                   'costs_included_in_net': bool(closure and closure.get('source') == 'USER_REPORTED_NET_OF_ALL_COSTS')})
            return jsonify(state='PARTIAL' if partial else 'AVAILABLE', trades=trades, live_execution=False)
        except Exception:
            return jsonify(error='Retained journal unavailable'), 503
        finally:
            if repository is not None:
                repository.close()

    @bp.get('/api/v1/daily-report/quotes/<instrument>')
    @bp.get('/api/v1/daily-report/intraday/<instrument>')
    def market_snapshot(instrument):
        if not local():
            return jsonify(error='Local dashboard only'), 403
        import sqlite3
        from .market_snapshot import read_intraday, read_quote
        try:
            result = (read_quote(root, instrument, datetime.now(timezone.utc))
                      if '/quotes/' in request.path else read_intraday(root, instrument))
            return jsonify(result)
        except (OSError, sqlite3.Error, ValueError, TypeError, KeyError):
            return jsonify(error='Retained market data unavailable'), 503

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

    @bp.post('/api/v1/daily-report/schedule')
    def schedule():
        if not mutation():
            return jsonify(error='Local same-origin JSON required'), 403
        if os.name != 'nt' or os.environ.get('JSE_REPORT_SCHEDULING_ENABLED') != '1':
            return jsonify(error='Scheduling controls are unavailable until release gates are complete.'), 403
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or set(body) != {'enabled'} or type(body['enabled']) is not bool:
            return jsonify(error='An explicit enable or disable action is required.'), 422
        script = Path(root) / 'scripts' / 'install_morning_report_task.ps1'
        args = [_schedule_shell(), '-NoProfile', '-NonInteractive', '-File', str(script)]
        if not body['enabled']:
            args.append('-Remove')
        try:
            result = subprocess.run(args, capture_output=True, timeout=30,
                                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        except (OSError, subprocess.TimeoutExpired):
            return jsonify(error='Task operation failed; inspect Windows Task Scheduler.'), 503
        schedule_cache['checked_at'] = 0.0
        if result.returncode != 0:
            return jsonify(error='Task operation failed or an existing task needs inspection.'), 409
        return jsonify(scheduled=body['enabled'])

    def run(job):
        try:
            path = config_path()
            try:
                settings = load_mail_env(path) if path else {}
            except (OSError, UnicodeError):
                settings = {}
            if job == 'test':
                if path is None:
                    raise DeliveryError('Select the mail configuration file first.')
                config = MailConfig.from_mapping(settings)
            result = prepare(folder, journal_token=journal_token(settings, root), test=(job == 'test'))
            state['preview'] = result['plain']
            if job == 'test':
                deliver(config, result['subject'], result['plain'], result['html'])
                state.update(status='COMPLETE', message='Test report accepted by the mail server.')
            else:
                state.update(status='COMPLETE', message='Preview generated. Check the report for data warnings.')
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
        return jsonify(text=state['preview'] if state['preview'] is not None else latest_preview(folder), implementation='AVAILABLE')

    @bp.after_request
    def no_store(response):
        response.headers['Cache-Control'] = 'no-store'
        return response

    return bp
