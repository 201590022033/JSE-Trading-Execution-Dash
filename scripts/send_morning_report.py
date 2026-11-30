"""Build a local report preview or send a clearly labelled SMTP setup test."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from application.daily_report.config import load_mail_env
from application.daily_report.mail import DeliveryError, MailConfig, deliver
from application.daily_report.report import build, render
from application.daily_report.sources import collect
from application.daily_report.storage import delivered_snapshots, last_snapshot, write_report
from application.daily_report.weekly import summarize
from application.daily_report.tallies import summarize as summarize_tallies
from application.opportunities.session_freshness import latest_expected_session

OUTPUT = ROOT / 'runtime' / 'daily-report'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--send-test', action='store_true')
    mode.add_argument('--scheduled', action='store_true', help='Run the scheduled report (deployment gates apply)')
    parser.add_argument('--env-file', type=Path, help='Local file containing report settings')
    args = parser.parse_args()
    if args.scheduled:
        from application.daily_report.runner import run
        from scripts.strategy_radar_monitor import windows_notification
        def config():
            if args.env_file:
                path = args.env_file
            else:
                path = Path(json.loads((OUTPUT / 'settings.json').read_text(encoding='utf-8'))['env_file'])
            return MailConfig.from_mapping(load_mail_env(path))
        def sources(session):
            try:
                path = args.env_file or Path(json.loads((OUTPUT / 'settings.json').read_text(encoding='utf-8'))['env_file'])
                token = load_mail_env(path).get('JSE_REPORT_JOURNAL_TOKEN')
            except (OSError, ValueError, KeyError, TypeError, UnicodeError):
                token = None
            return collect(session, journal_token=token)
        result = run(config, OUTPUT, collector=sources, notify=lambda message: windows_notification('Daily email', message))
        print('Scheduled report state: ' + result['state'])
        return 0 if result['state'] in ('SENT', 'SKIP_CLOSED', 'ALREADY_ATTEMPTED') else 1
    if args.send_test:
        if not args.env_file:
            parser.error('--env-file is required for --send-test')
        try:
            config = MailConfig.from_mapping(load_mail_env(args.env_file))
            deliver(config, 'JSE Dash · email setup test',
                    'This is a test of the JSE Dash email connection. The morning report is still being built.\n',
                    '<html><body><p>This is a test of the JSE Dash email connection. The morning report is still being built.</p></body></html>')
        except (DeliveryError, OSError, UnicodeError, ValueError) as exc:
            print(str(exc) if isinstance(exc, DeliveryError) else 'Mail configuration file could not be read.', file=sys.stderr)
            return 1
        print('Test email accepted by the mail server.')
        return 0
    now = datetime.now(timezone.utc)
    session = latest_expected_session(now)
    if session is None:
        print('No verified JSE calendar available for this date.', file=sys.stderr)
        return 1
    previous = last_snapshot(OUTPUT)
    try:
        path = args.env_file or Path(json.loads((OUTPUT / 'settings.json').read_text(encoding='utf-8'))['env_file'])
        journal_token = load_mail_env(path).get('JSE_REPORT_JOURNAL_TOKEN')
    except (OSError, ValueError, KeyError, TypeError, UnicodeError):
        journal_token = None
    report = build(collect(session, journal_token=journal_token), now, previous)
    previous_reports = delivered_snapshots(OUTPUT)
    report['weekly'] = summarize([*previous_reports, report], now.astimezone(timezone(timedelta(hours=2))).date())
    report['tallies'] = summarize_tallies(previous_reports, report)
    subject, plain, html = render(report)
    folder, digest = write_report(OUTPUT, report, plain, html)
    print(f'Preview saved to {folder}; snapshot SHA-256 {digest}.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
