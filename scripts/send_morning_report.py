"""Build a local report preview or send a clearly labelled SMTP setup test."""
import argparse
from datetime import datetime, timedelta, timezone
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
from application.opportunities.session_freshness import latest_expected_session

OUTPUT = ROOT / 'runtime' / 'daily-report'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--send-test', action='store_true')
    parser.add_argument('--env-file', type=Path, help='Local file containing report settings')
    args = parser.parse_args()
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
    report = build(collect(session), now, previous)
    report['weekly'] = summarize(delivered_snapshots(OUTPUT), now.astimezone(timezone(timedelta(hours=2))).date())
    subject, plain, html = render(report)
    folder, digest = write_report(OUTPUT, report, plain, html)
    print(f'Preview saved to {folder}; snapshot SHA-256 {digest}.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
