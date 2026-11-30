"""Scheduled delivery orchestration; task installation is a separate action."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import os
import time

from .mail import DeliveryError, deliver
from .report import SAST, build, render
from .schedule import freshness, retry_time, run_day
from .sources import collect, read, ENDPOINTS
from .storage import delivered_snapshots, last_snapshot, write_report
from .weekly import summarize
from .tallies import summarize as summarize_tallies
from application.opportunities.session_freshness import latest_expected_session


def run(config, root, *, clock=lambda: datetime.now(timezone.utc), sleep=time.sleep,
        collector=collect, reader=read, sender=deliver, notify=None):
    now = clock()
    day_state = run_day(now)
    if day_state != 'RUN':
        if day_state == 'CALENDAR_UNVERIFIED' and notify:
            notify('JSE Dash email skipped: trading calendar is unverified for this year.')
        return {'state': day_state}
    session = latest_expected_session(now)
    if not session:
        if notify:
            notify('JSE Dash email skipped: previous trading session is unverified.')
        return {'state': 'CALENDAR_UNVERIFIED'}
    folder = Path(root)
    folder.mkdir(parents=True, exist_ok=True)
    def finish(state, path=None):
        outcome = {'state': state, 'updated_at': clock().isoformat()}
        if path is not None:
            outcome['report_folder'] = Path(path).name
        try:
            temp = folder / 'run-state.tmp'
            temp.write_text(json.dumps(outcome), encoding='utf-8')
            temp.replace(folder / 'run-state.json')
        except OSError:
            pass
        return {'state': state, **({'folder': str(path)} if path is not None else {})}
    day = now.astimezone(SAST).date().isoformat()
    marker = folder / ('delivery-attempt-' + day + '.lock')
    if marker.exists():
        return {'state': 'ALREADY_ATTEMPTED'}
    try:
        sources = collector(session)
        fresh = freshness(sources, session, clock())
        while sources.get('health', {}).get('state') == 'AVAILABLE' and fresh != 'FRESH':
            target = retry_time(clock())
            if target is None:
                break
            sleep(max(0, (target - clock().astimezone(SAST)).total_seconds()))
            if clock().astimezone(SAST).date().isoformat() != day:
                return finish('WINDOW_MISSED')
            readiness = reader('/api/v1/daily-report/radar-ready')
            sources['watches'] = (reader(ENDPOINTS['watches'])
                                  if readiness.get('state') == 'AVAILABLE' and readiness.get('data', {}).get('ready') is True
                                  else {'state': 'UNAVAILABLE', 'reason': 'RADAR_SERVICE_NOT_READY'})
            sources['capture'] = reader(ENDPOINTS['capture'])
            fresh = freshness(sources, session, clock())
        # Rebuild the other inputs at the final attempt, if it was delayed.
        if sources.get('health', {}).get('state') == 'AVAILABLE' and clock() - now > timedelta(minutes=1):
            sources = collector(session)
            fresh = freshness(sources, session, clock())
        report = build(sources, clock(), last_snapshot(folder))
        previous_reports = delivered_snapshots(folder)
        report['weekly'] = summarize([*previous_reports, report], clock().astimezone(SAST).date())
        report['tallies'] = summarize_tallies(previous_reports, report)
        subject, plain, html = render(report)
        path, digest = write_report(folder, report, plain, html)
        try:
            try:
                resolved_config = config() if callable(config) else config
            except (OSError, UnicodeError, ValueError, TypeError, KeyError):
                raise DeliveryError('Mail configuration file could not be read.') from None
            # Claim only immediately before sending: a crash during report
            # preparation must not prevent a safe retry. A crash during SMTP
            # can be ambiguous and must not trigger an automatic duplicate.
            try:
                descriptor = os.open(str(marker), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            except FileExistsError:
                return {'state': 'ALREADY_ATTEMPTED'}
            with os.fdopen(descriptor, 'w', encoding='ascii') as stream:
                stream.write('SMTP attempted; inspect the associated report before any retry.\n')
            sender(resolved_config, subject, plain, html)
        except DeliveryError as exc:
            (path / 'delivery-status.txt').write_text('FAILED: ' + str(exc) + '\n', encoding='utf-8')
            if notify:
                notify('JSE Dash email failed; the report is saved locally.')
            return finish('DELIVERY_FAILED', path)
        (path / 'delivered.sha256').write_text(digest + '\n', encoding='ascii')
        return finish('SENT', path)
    except Exception:
        if notify:
            notify('JSE Dash report failed; inspect local report status.')
        return finish('REPORT_FAILED')
