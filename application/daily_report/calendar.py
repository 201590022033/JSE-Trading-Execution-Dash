"""Report-only session dates; does not change frozen research calendars.

2027 weekday closures agree between the South African government public
holiday calendar and the Freshtimes and Exchanges.com JSE calendars, checked
30 November 2026. Exceptional exchange closures can be added here.
"""
from datetime import timedelta, timezone
from application.opportunities.session_freshness import HOLIDAYS_2026

HOLIDAYS_2027 = frozenset({'2027-01-01', '2027-03-22', '2027-03-26', '2027-03-29',
                           '2027-04-27', '2027-06-16', '2027-08-09', '2027-09-24',
                           '2027-12-16', '2027-12-27'})
HOLIDAYS = {2026: HOLIDAYS_2026, 2027: HOLIDAYS_2027}


def trading_day(day):
    holidays = HOLIDAYS.get(day.year)
    return None if holidays is None else day.weekday() < 5 and day.isoformat() not in holidays


def latest_expected_session(now):
    # Keep the dashboard's next-UTC-day completion rule for consistency.
    day = now.astimezone(timezone.utc).date() - timedelta(days=1)
    while True:
        state = trading_day(day)
        if state is None:
            return None
        if state:
            return day.isoformat()
        day -= timedelta(days=1)
