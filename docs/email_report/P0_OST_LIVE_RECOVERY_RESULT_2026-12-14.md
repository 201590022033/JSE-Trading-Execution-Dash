# P0 OST live recovery, Monday 14 December 2026

[Portfolio & Demo](http://127.0.0.1:5000/#view=portfolio) runs on this PC.
All times below are South African Standard Time (UTC+2).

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

## Live release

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

A temporary local comparison checks the protected API and the report
renderer when the existing collector receipt changes. It has no browser
access, triggers no captures and sends no messages. It stops when two
distinct native timestamps match, the collector exits or changes, or the
12:59 SAST observation window ends. It is not a scheduled job.

Local, ignored evidence is under
`runtime/project-b-audit/p0-ost-portfolio-2026-12-14/`. The release check is
`release-verification.json`, the time-stamped snapshot comparisons are
`comparison-*.json` and the dashboard evidence includes
`portfolio-unavailable.png`. The isolated timing receipt is
`synthetic-continuous-refresh.json`. The current read-only comparison uses
`compare-current-receipts.py` and writes `recovery-comparison.json` there. No browser profile, account number, financial
values or credentials are included in this report.

## Files changed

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

## Collector and native snapshot status

At 12:34 SAST the only collector was waiting for Edge to approve the
connection started at 12:21:11. Edge showed the permission dialog in the
window containing the OST tab. The connection deadline is 12:51:11 SAST.
There was no serving heartbeat or successful native OST capture. Broker
authentication remained unverified. No separate broker login was opened.
The two matching simulated reads 300.596 seconds apart are offline evidence.

## Single next executable task

Complete the existing Edge permission step before its deadline if the
12:21 connection is still pending. Check the comparison receipt for two
distinct verified native timestamps. If the connection has expired, its old
prompt cannot restore it. Preserve the running supervisor and its limits.
