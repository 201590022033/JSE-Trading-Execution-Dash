"""One report assembly path for previews and explicit test messages."""
from datetime import datetime, timezone
from .report import SAST, build, render
from .sources import collect
from .storage import delivered_snapshots, last_snapshot, write_report
from .tallies import summarize as summarize_tallies
from .weekly import summarize
from application.opportunities.session_freshness import latest_expected_session


def prepare(root, *, now=None, journal_token=None, test=False, collector=collect):
    now = now or datetime.now(timezone.utc)
    session = latest_expected_session(now)
    if session is None:
        raise ValueError('JSE calendar not verified for this date')
    report = build(collector(session, journal_token=journal_token), now, last_snapshot(root))
    previous = delivered_snapshots(root)
    report['weekly'] = summarize([*previous, report], now.astimezone(SAST).date())
    report['tallies'] = summarize_tallies(previous, report)
    report['mode'] = 'TEST' if test else 'PREVIEW'
    subject, plain, html = render(report)
    if test:
        subject = '[TEST] ' + subject
        plain = 'TEST EMAIL — development preview; report sections may be incomplete.\n\n' + plain
        pos = html.find('>', html.find('<body')) + 1
        html = html[:pos] + '<p><strong>TEST EMAIL — development preview; report sections may be incomplete.</strong></p>' + html[pos:]
    folder, digest = write_report(root, report, plain, html)
    return {'report': report, 'subject': subject, 'plain': plain, 'html': html, 'folder': folder, 'sha256': digest}
