# P0 OST live recovery, Monday 14 December 2026

[Portfolio & Demo](http://127.0.0.1:5000/#view=portfolio) runs on this PC.
All times below are South African Standard Time (UTC+2).

## Afternoon release, 14:18 SAST

At 14:12 SAST the latest collector had already exited. The 12:21 audited
recovery timed out at 12:51 and the existing comparison stopped with zero
matching reads. The supervisor used its second ordinary start at 12:55.
That connection expired at 13:25:08. Both timed out before broker access.
Edge was reachable when checked at 14:15. The collector was stopped with
no heartbeat. Both automatic starts and the single audited recovery were
used. No new tab or broker connection was requested during this follow-up.

The last attempt is still the failed 07:50:33 OST read. **There is no
successful native portfolio capture.** The protected API, saved snapshot and
both no-send email formats agree on the unavailable state. The displayed
connection window now comes from the active collector's recorded deadline
and requires a held owner lock. The normal 07:50 SAST start can wait until
17:50 on one connection. Edge may independently close its prompt or socket
earlier. Broker credentials and sign-in are separate from Edge permission.

The guarded restart loaded `12caeac`. Rollback reference
`rollback/pre-ost-daytime-attachment-20261214` points to `7887ff3`.
Dashboard and Project B returned HTTP 200 with one listener on
127.0.0.1:5000 in SHADOW mode, PostgreSQL localhost:5433/trading and
live execution disabled. The protected refresh correctly returned HTTP
409 EDGE_CONNECTION_TIMED_OUT. The page displayed tomorrow's scheduled
window with no JavaScript errors or invented values.

All 274 focused tests, 54 protected file checks, JavaScript syntax and
Git whitespace checks passed. A 125-test subset passed after rounding the
timeout up to the nearest millisecond. Replaying the counters in an isolated
directory blocked another Monday start. With the endpoint ready, Tuesday's
07:50:50 check simulated one start with a 17:50 cutoff. The same owner
remained at 09:50 and 14:12. A missing endpoint produced no start. A full
day waiting for native permission has not been observed.

Additional evidence in the local folder below includes
`release-afternoon.json`, `portfolio-expired.png` and `refresh-expired.png`.

## Morning evidence

| SAST | Verified observation |
| --- | --- |
| 07:50:06 | The scheduled collector started and found an existing signed-in ViewPoint chart. |
| 07:50:19 | The live Edge download capability test passed both the event and file path checks. This establishes the download mechanism only. |
| 07:50:33 | The chart page closed while the equity search was opening. The event preceded collector cleanup. The log cannot establish what closed the chart. |
| 07:50:33 to 07:50:35 | The owner fell back to OST. The regular request recorded OST_PORTFOLIO_READ_UNAVAILABLE after approximately 1.55 seconds. No financial section was accepted. |
| 07:50:40 | The remaining verified broker context was lost. The previous collector recorded exit code zero. CLEAN_EXIT_NO_RESTART then prevented a recovery. There was no 07:58 priority read. |
| 08:00:59 | The scheduled morning report for the 11 December trading session recorded SENT. The delivery, snapshot and both message hashes matched. HTML and text reported the unavailable OST read. This establishes local submission, with no evidence of inbox receipt. |

## Repairs and verification

The single operational checkout is on master. `9110a5d` contains the code
changes below. Rollback reference `rollback/pre-ost-context-recovery-20261214`
points to `0286fd7`. Remote master was `eaac941` at review.

- A due automatic portfolio read precedes the first chart job on an attached
  connection. The remaining queue continues its existing rotation.
- The reader uses the recorded nested menu and its already open data frame.
  It can activate the uniquely identified Portfolio link while the menu is
  covered. It refuses competing or unverified links and unsafe browsing
  targets. It checks the full configured number and label before accepting
  the table. The original frame and account must be restored.
- A blocked menu hover reproduced the earlier delay in isolation. The existing
  receipt cannot identify the exact failed step. New timeouts distinguish the
  menu, navigation, account and table. Failed menu checks retain only structural
  flags. Explicit errors also identify detached frames and closed pages.
- A temporary tab replacement clears the heartbeat and suspends work outside
  the queue locks. The collector waits up to 30 minutes on the same socket.
  A replacement needs a unique verified page in the original context. There is
  no cross-profile reassignment. Ambiguous or unverified tabs cannot admit a
  new manual request. Unplanned context loss now returns exit code one.
- The supervisor recognises the exact older context-loss receipt as well as
  the corrected form. Both admission and launch check the existing browser,
  attach-only mode, owner lock, queue, cooldown, process identity and start
  budget. No counters were reset and no new Windows task was added.
- The dashboard and the email use the same protected OST snapshot. Working
  orders remain unavailable unless separately reported. No pending quantity,
  demonstration balance or strategy simulation supplies broker data. Order
  submission remains manual. This verification sent no additional email.

The collector agent verified recovery rules. The replay agent reproduced the
covered menu and tested nested frames. The runtime agent checked delivery
receipts. The integrated suite passed 272 tests in 24 modules with zero
failures, errors or skips. It covered the stalled connection, tab replacement,
account and row isolation, snapshot reload, the dashboard queue and scheduled
read, no-send reporting, equity, ALSI, ALMI and dashboard control. All 54
protected files matched. JavaScript syntax and Git whitespace checks passed.
The prior full offline run had 2,635 tests with one failure, 22 errors and
five skips, linked to absent 4 December native futures fixtures. That run was
not repeated and no missing evidence was recreated.

## First live release

After the supported preflight and graceful restart, the dashboard and Project B
returned HTTP 200. One listener served 127.0.0.1:5000 in SHADOW mode with
live execution off and PostgreSQL at localhost:5433/trading. The existing
supervisor checks every five minutes in its configured window. The next
morning task is 15 December at 08:00.

At 12:21 the audited dashboard control admitted one request. The existing
supervisor launched the collector with CDP_READY. The virtual environment
wrapper and its Python child belong to one launcher chain. Only one process
owns the collector lock. Edge displayed the debugging permission dialog in
the window containing the OST tab. The protected workspace showed the correct
07:50:33 attempt and 12:51:11 connection deadline, with no JavaScript errors.
The original standalone read failure matched the protected API and the
no-send report in HTML and text.

A separate isolated test ran from 12:27:31 to 12:32:32 using the recorded
nested structure and a synthetic account. The existing serving loop issued
two automatic reads 300.596 seconds apart without a clock override. Changed
portfolio values matched the saved snapshot, dashboard projection and both
report formats. The worksheet was restored, one test tab remained and
working orders stayed unavailable. This fixture never contacted OST.

A temporary local comparison checked the protected API and the report
renderer when the existing collector receipt changed. It had no browser
access, triggered no captures and sent no messages. It finished when the
collector exited at 12:51 SAST. No scheduled job was added.

Local, ignored evidence is under
`runtime/project-b-audit/p0-ost-portfolio-2026-12-14/`. The release check is
`release-verification.json`, the time-stamped snapshot comparisons are
`comparison-*.json` and the dashboard evidence includes
`portfolio-unavailable.png`. The isolated timing receipt is
`synthetic-continuous-refresh.json`. The read-only comparison used
`compare-current-receipts.py` and wrote `recovery-comparison.json` there.
No browser profile, account number, financial
values or credentials are included in this report.

## Files changed across both releases

- `application/strategy_radar/viewpoint_browser_connection.py`
- `test_viewpoint_browser_connection.py`
- `docs/adr/0110-viewpoint-attach-to-owner-edge-session.md`

- `application/daily_report/portfolio_contract.py`
- `application/strategy_radar/ost_portfolio.py`
- `application/strategy_radar/viewpoint_collector.py`
- `application/strategy_radar/viewpoint_export_coord.py`
- `application/strategy_radar/viewpoint_portfolio_requests.py`
- `application/strategy_radar/viewpoint_supervisor.py`
- `connected_portfolio_api.py`
- `static/js/accounts.js`
- `test_ost_portfolio_replay.py`
- `test_portfolio_refresh.py`
- `test_viewpoint_collector.py`
- `test_viewpoint_supervisor.py`
- `docs/email_report/P0_OST_LIVE_RECOVERY_RESULT_2026-12-14.md`
- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`
- `docs/roadmap/CURRENT_MILESTONE.md`

## Earlier collector status, superseded by the afternoon release

At 12:34 SAST the only collector was waiting for Edge to approve the
connection started at 12:21:11. Edge showed the permission dialog in the
window containing the OST tab. The connection deadline is 12:51:11 SAST.
There was no serving heartbeat or successful native OST capture. Broker
authentication remained unverified. No separate broker login was opened.
The two matching simulated reads 300.596 seconds apart are offline evidence.

## Single next executable task

Use the existing Tuesday 15 December 07:50 SAST supervisor run with the
already open OST tab. If Edge requests permission, approve the new prompt
during the active connection window. An available snapshot before the
07:58 priority check gives the 08:00 report the best chance of including
it. A later read can update the dashboard but cannot change a sent report.
Check the protected dashboard and no-send report against the same successful
OST timestamp and the following five-minute receipt.
