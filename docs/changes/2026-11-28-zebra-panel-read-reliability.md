# Zebra daily field panel read reliability — 28 November 2026

The Sasol Zebra panel could show a timeout even though the daily cache and its
600-session history were present. The compact summary reduced the response to
about 7 KB, but calculating the summary could still take longer than the
browser's former 12-second request timeout. The volume reconciliation ran in
parallel and could independently return a bounded-read timeout. The old UI
state flags let one read's completion suppress the other read's result.

The panel now renders summary and volume reads independently, polls bounded
`READ_TIMED_OUT` responses for up to 90 seconds, and gives each HTTP request a
30-second timeout. Summary calculation also uses the shared bounded-read
executor and 60-second completed-result cache. On Windows threading mode, the
dashboard now binds with `SO_EXCLUSIVEADDRUSE` before starting background
workers, preventing two Werkzeug revisions from accepting traffic on port 5000.

During verification, port 5000 had a stale dashboard process from 27 November
and the current dashboard. The stale dashboard process was retired; the current
process remained running. No collector, ViewPoint/OST session, schedule,
database record, or market data was changed. The current process was not
restarted, so the Python bounded-read and exclusive-bind changes take effect
on its next normal restart; its static JavaScript served the updated panel.

Evidence:

- Live API returned HTTP 200 for the Sasol summary in 7,139 bytes, with 600
  observations and the latest 27 November IRESS close of R210.00.
- A temporary isolated Playwright Edge context loaded the actual local
  dashboard and displayed the IRESS summary plus the volume reconciliation;
  both API reads returned HTTP 200. It did not use the signed-in Edge profile.
- 100 focused Python tests passed, including the bounded-read, startup socket,
  Zebra window, price-only, Sasol refinement/timeline and calendar suites.
- Four JavaScript panel tests passed; JavaScript syntax check passed.
- All 54 protected artifacts passed. The nine Sasol hash-bound files and
  `market_intelligence/research_calendar.py` have no working-tree diff.

The browser check confirms the panel in the existing runtime, but the current
server has not loaded the new Python route cache or exclusive socket binding.
Those changes are committed for the next normal dashboard restart; no restart
was performed during verification.
