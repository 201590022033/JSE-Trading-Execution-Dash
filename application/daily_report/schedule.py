"""Clock and freshness decisions for the future scheduled report."""
from datetime import datetime, time, timedelta
from .report import SAST, trading_day


def run_day(now):
    local = now.astimezone(SAST)
    state = trading_day(local.date())
    if state is None:
        return 'CALENDAR_UNVERIFIED'
    return 'RUN' if state else 'SKIP_CLOSED'


def freshness(sources, session, as_of=None):
    """Compare radar session with its ShareData receipt; unknown is not fresh."""
    entry = sources.get('watches') or {}
    if entry.get('state') != 'AVAILABLE':
        return 'UNKNOWN'
    watches = [w for w in entry.get('data', {}).get('watches', []) if w.get('in_top5') or w.get('pinned')]
    if not watches:
        return 'UNKNOWN'
    captured = sources.get('capture') or {}
    if captured.get('state') != 'AVAILABLE' or captured.get('data', {}).get('state') != 'AVAILABLE':
        return 'UNKNOWN'
    capture_data = captured['data']
    if as_of is not None:
        try:
            started = datetime.fromisoformat(capture_data['started_at'].replace('Z', '+00:00'))
            finished = datetime.fromisoformat(capture_data['finished_at'].replace('Z', '+00:00'))
            local_start, current = started.astimezone(SAST), as_of.astimezone(SAST)
            if (started.utcoffset() is None or finished.utcoffset() is None or
                    local_start.date() != current.date() or local_start.time().replace(tzinfo=None) < time(7, 30)
                    or finished > as_of or finished < started):
                return 'UNKNOWN'
        except (KeyError, ValueError, TypeError, AttributeError):
            return 'UNKNOWN'
    for watch in watches:
        daily = watch.get('daily') or {}
        receipt = (capture_data.get('instruments') or {}).get(watch.get('instrument')) or {}
        latest = receipt.get('last_session')
        if receipt.get('state') != 'CAPTURED' or receipt.get('capture_file_verified') is not True or not latest or not daily.get('latest_session'):
            return 'UNKNOWN'
        if daily['latest_session'] != latest or daily['latest_session'] != session:
            return 'STALE'
    return 'FRESH'


def retry_time(now):
    local = now.astimezone(SAST)
    for clock in (time(8, 10), time(8, 20)):
        target = datetime.combine(local.date(), clock, tzinfo=SAST)
        if target > local:
            return target
    return None
