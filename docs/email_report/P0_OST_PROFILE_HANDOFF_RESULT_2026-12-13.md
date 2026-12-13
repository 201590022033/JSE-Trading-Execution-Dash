# P0 Standard Bank OST integration, 13 December 2026

**The dashboard is available. Native portfolio acceptance is open.**
[Portfolio & Demo](http://127.0.0.1:5000/#view=portfolio) is local to this PC.
There is no successful native capture in `runtime/portfolio/ost-snapshot.json`.
The owner-recorded demonstration established the route and labels. It did
not supply an imported balance. No order was submitted and no email was sent
during these checks.

## What happened in the live session

All times are SAST on Sunday 13 December.

| Time | Evidence |
| --- | --- |
| 07:50 to 08:20 | The legacy separate browser profile showed the OST authentication form. The collector exited with VIEWPOINT_PANEL_NOT_VERIFIED. This was an authentication problem in that context. The owner reported interference with the normal OST to ViewPoint sign-in. Overlap occurred, but the broker-side cause cannot be proven. |
| 10:52 to 10:56 | No safe endpoint was available. The supervisor blocked a further launch. |
| 12:04 | After Edge permission, the one-shot recovery reached one verified browser context. The local download check waited for a Playwright event disabled in the attached browser mode and timed out before the broker read. Two generated test downloads were cleaned up after exact payload checks. |
| 12:40 | The prior supervisor still required the CSV check. Its single recovery count was separate from its two automatic starts. |
| 14:44 | Supported dashboard preflight and restart loaded `e67afeb`. Dashboard and Project B returned HTTP 200. |
| 14:45:02 | The normal supervisor saw CDP_READY, retired a stalled recovery marker and used the second automatic start. It reused the existing Edge connection route. |
| 14:46:39 | The old 90-second connection wait expired with CDP_ATTACH_TIMEOUT before account access. No test of OST login or selectors occurred on this attempt. |
| 14:48 to 14:49 | Edge still displayed an approval prompt after collector exit. The live dashboard correctly rejected the refresh. A later approval could not resume the exited process. |
| 17:50 | Last scheduled check recorded DAILY_ATTEMPT_LIMIT, owner FREE, heartbeat MISSING and zero pending requests. |
| 21:15 onward | Collector still EXITED, authentication UNVERIFIED, no collector process or OST snapshot. Two automatic starts and the one audited recovery were used. The scheduler remains enabled. |

## Implementation and limits

- **Recovery.** One serialized collector verifies the Edge process, owner,
  signed binary, loopback endpoint and a unique broker context. Profiles
  within the running Edge Stable user-data root need no specific display name.
  Once attachment is selected the supervisor remembers it across restarts.
  Ambiguity or a missing endpoint prevents a second login. A verified OST
  session alone can serve the portfolio with a fresh heartbeat. An existing
  verified chart can also serve equity, ALSI and ALMI requests.
- **Browser permission.** Revision `ce5c244` gives the same connection up to
  30 minutes. The protected workspace displays its SAST deadline and the
  automatic start limit. The existing authentication wait is separate.
  Browser permission cannot be reused after a connection ends. The window
  can extend past the morning report. The report will not wait for a login.
- **Recorded navigation.** The preferred route follows the demonstrated
  standalone OST My account > Portfolio menu in the existing nested frames.
  The grey ViewPoint toolbar remains separately tested. The OST reader
  matches the configured account number and label, verifies any account
  change, and restores the prior account and original frame. Ambiguity,
  conflicting amounts or a failed restoration prevent publication.
- **Financial data.** The validated snapshot keeps the labelled cash figures,
  portfolio value, funds, margin, quantities, unit costs, current/bid quotes,
  daily and total movements, broker valuation time and collection time.
  Separate equity, margin used, available margin and realised or unrealised
  amounts require matching labels. The demonstrated table has no verified
  working-order list. Pending quantity is separate from orders. Unit cost and
  current/bid retain the broker's labels. No missing value becomes zero.
- **Integrity.** Source and target checks protect atomic writes and reads.
  Duplicate and foreign rows cannot be counted as new positions or orders.
  Failures retain same-account last-known information with stale or
  unavailable sections. A dated old broker valuation bounds freshness.
  A live page check exposed a placeholder timestamp on first load. An absent,
  rejected or uncollected snapshot now supplies no attempt or retrieval clock
  to the dashboard or scheduler. A stored failed attempt retains its time.
- **Dashboard and report.** Manual refresh requests a bounded capture via the
  shared queue. Automatic reads are due every five minutes while serving,
  with weekday priority at 07:58. The protected dashboard and both email
  formats use the same OST store. IG Demo and internal simulations stay
  separate. Unavailable data cannot establish an empty portfolio.
- **Chart downloads.** The first attached CSV request checks native download
  handling independently of OST. The adapter checks the originating frame,
  expected filename and file identity before cleanup. Normal download policy
  remains intact. The live session's CSV check is still pending.

## Verification

| Check | Result |
| --- | --- |
| Final 23 focused test modules | 250 passed, zero failures or skips. Earlier overlapping groups of 177, 100 and 54 checks are superseded. |
| Isolated Edge replay | Real dashboard button, queue, collector serving loop, nested synthetic OST table, snapshot reopen, then changed data on the scheduled read. Original worksheet restored both times, tab count unchanged, dashboard and both report formats checked. |
| Collector agent | 82 focused checks passed. Same-name concurrent Edge downloads isolated by frame. Delayed handshake with a temporary Edge profile completed after 96.031 seconds and the test tab was readable. This used a loopback proxy with endpoint and broker selection mocked. The full 30 minutes and actual Edge approval were not tested. |
| Replay and runtime agents | 35 isolated replay checks passed. Runtime review identified stale recovery markers and duplicate frame-name restoration risk. Both fixes were integrated. |
| Isolated supervisor replay | Copies of the current lifecycle, counters and markers yielded zero starts today, one simulated start at 07:50:50 Monday with CDP_READY, and zero with endpoint unavailable. No live counter changed. |
| Protected artifacts | 54 file checks passed. JavaScript syntax and Git whitespace checks passed. |
| Earlier broad offline run | 2,635 run, one failure, 22 errors and five skips. Missing ignored 4 December native futures fixtures and provenance prevented replay. The dependent API returned 503. No fixtures were reconstructed. |
| Operational dashboard and no-send preview | SHADOW, live execution false, one 127.0.0.1:5000 listener, localhost:5433/trading. The protected refresh returned HTTP 409 EDGE_CONNECTION_TIMED_OUT. HTML and plain text both showed unavailable. The no-send preview reached the dashboard. |

Local evidence stays outside Git under
`runtime/project-b-audit/p0-ost-portfolio-2026-12-13/`. It includes
`portfolio-unavailable.png`, `collector-status.png`, `refresh-control.png`
and the `no-send/` previews. The post-release identity and checks are recorded
in `release-verification.json` in that folder. The collector lifecycle and
supervisor log remain under `runtime/local-swing-data/strategy-radar/`.
The Windows supervisor runs every five minutes from 07:50 through 17:50.
Task Scheduler showed 07:50:50 on Monday 14 December for its next check and
08:00 for JSE Dash Morning Report.

## Changed files and rollback

Local master includes `e67afeb`, `ce5c244` and the observation clock repair.
The rollback tag `rollback/pre-ost-observation-clocks-20261213` points to
`f0f7636`, the release that exposed the false timestamp. Remote master remained
`eaac941`. Rollback tags `rollback/pre-ost-attached-read-20261213` and
`rollback/pre-ost-attach-window-20261213` identify `f794b8e` and `e67afeb`.
The working set for this recovery includes the following files.

- `application/daily_report/email_layout.py`
- `application/daily_report/portfolio_contract.py`
- `application/portfolio_snapshot.py`
- `application/strategy_radar/ost_portfolio.py`
- `application/strategy_radar/viewpoint_browser_connection.py`
- `application/strategy_radar/viewpoint_collector.py`
- `application/strategy_radar/viewpoint_native_download.py`
- `application/strategy_radar/viewpoint_portfolio_requests.py`
- `application/strategy_radar/viewpoint_supervisor.py`
- `connected_portfolio_api.py`
- `docs/adr/0110-viewpoint-attach-to-owner-edge-session.md`
- `docs/email_report/P0_OST_AUTHENTICATED_RETRY_RESULT_2026-12-12.md`
- `docs/email_report/P0_OST_PROFILE_HANDOFF_RESULT_2026-12-13.md`
- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`
- `docs/roadmap/CURRENT_MILESTONE.md`
- `scripts/viewpoint_edge_download_canary.py`
- `static/js/accounts.js`
- `test_ost_portfolio_replay.py`
- `test_portfolio_refresh.py`
- `test_portfolio_snapshot.py`
- `test_viewpoint_browser_connection.py`
- `test_viewpoint_collector.py`
- `test_viewpoint_edge_download_canary.py`
- `test_viewpoint_native_download.py`
- `test_viewpoint_supervisor.py`

## Single next executable task

Use the existing Monday 14 December 07:50 SAST supervisor run for the first
native OST comparison. Keep one signed-in OST tab available in the current
Edge session. If Edge asks, only a new debugging prompt while the dashboard
shows an active connection window can apply to that run. Aim for connection
before the 07:58 priority read for the 08:00 report. Require a fresh heartbeat,
verified FUT-JACKSON identity, restored account and worksheet, a persisted
OST timestamp shared by the dashboard and no-send preview, and a second
automatic receipt with a later retrieval time.
