"""Build a local preview, send a labelled test report, or run a scheduled report."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from application.daily_report.config import load_mail_env
from application.daily_report.mail import DeliveryError, MailConfig, deliver
from application.daily_report.assembly import prepare
from application.daily_report.sources import collect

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
    try:
        path = args.env_file or Path(json.loads((OUTPUT / 'settings.json').read_text(encoding='utf-8'))['env_file'])
        settings = load_mail_env(path)
    except (OSError, ValueError, KeyError, TypeError, UnicodeError):
        settings = {}
    try:
        result = prepare(OUTPUT, journal_token=settings.get('JSE_REPORT_JOURNAL_TOKEN'), test=args.send_test)
    except (ValueError, OSError):
        print('Report could not be built; check the local calendar and output folder.', file=sys.stderr)
        return 1
    if args.send_test:
        try:
            deliver(MailConfig.from_mapping(settings), result['subject'], result['plain'], result['html'])
        except DeliveryError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print('Test report accepted by the mail server.')
    print(f"Preview saved to {result['folder']}; snapshot SHA-256 {result['sha256']}.")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
