# P0 OST portfolio implementation and acceptance — 11 December 2026

## 12 December 2026, 10:56 SAST implementation follow-through

The standalone OST reader is now wired end to end through the existing
serialized Playwright collector, source-isolated snapshot, Portfolio & Demo
screen, bounded manual refresh, scheduled capture, and morning email. Offline
browser, snapshot, refresh, scheduler, report, and ViewPoint collector
regressions passed **215 focused tests**. See the
[12 December implementation and runtime result](P0_OST_PORTFOLIO_INTEGRATION_RESULT_2026-12-12.md)
and the [current Project B recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md).

The actual OST capture is still blocked by the existing dedicated profile's
authentication form. The collector remains stopped with no heartbeat, no OST
snapshot exists, and no new login or collector launch was attempted. Do not
count fixture results as a native account capture.

## 12 December 2026 SAST scheduled-check follow-through

The disabled 08:00 SAST native-acceptance task was processed manually using
its exact read-only probe for a bounded 15-minute window (09:38–09:54 SAST).
The probe exited with its expected blocked result,
`WAITING_FOR_VERIFIED_COLLECTOR`. At 09:54 SAST the dashboard returned HTTP
200 on revision `9012175`, in `SHADOW` with live execution disabled. The
existing ViewPoint collector was `EXITED`, heartbeat `MISSING`, and
authentication `AUTHENTICATION_REQUIRED`; the supervisor had positively
classified the startup page as `AUTHENTICATION_FORM_VISIBLE`. The last
successful portfolio capture remains none, and accounts, positions and
working orders remain `UNAVAILABLE`. No collector, browser session, broker
data, email delivery or snapshot was changed by the probe.

This scheduled checker covers the older ViewPoint integration, not the
standalone OST route. The standalone OST parser remains fixture-verified, but
there is still no automated native OST read or dashboard/report import. The
31 focused OST, snapshot, browser and refresh checks passed after the account
selection guard was tightened; the probe's blocked result is an operational
status, not a test failure.

Dashboard [Portfolio & Demo](http://127.0.0.1:5000/#view=portfolio) and
[Project B](http://127.0.0.1:5000/project-b). Operational branch `master`.
Rollback reference `rollback/pre-p0-ost-portfolio-20261211` at `eaac941`.

## Baseline and recovery

The last operational portfolio attempt at 12:51 SAST recorded
`PORTFOLIO_CONTROL_UNAVAILABLE`. The snapshot contained zero captured rows
and no successful retrieval time. At 13:05 SAST the existing collector
exited during ViewPoint navigation with `VIEWPOINT_PANEL_NOT_VERIFIED`.
The sanitized diagnostic recorded a timeout before reaching ViewPoint and
observed neither a broker authentication form nor a worksheet.

The continuation preserved the three interrupted agent changes in the
single operational checkout. The Recovery work covers startup navigation
and supervisor classification. The Extraction work covers exact portfolio
selection, table classification and account-scoped persistence. The
Dashboard work covers authorized capture requests, queue status and the
Portfolio & Demo display. The lead integrates these paths, runs the release
checks and maintains the shared morning-report reader.

## Files and behavior

| Package | Changed files | Delivered behavior |
| --- | --- | --- |
| Recovery | `viewpoint_collector.py`, `viewpoint_supervisor.py`, and their focused tests | One normal OST launcher fallback in the same persistent Edge context after failed direct navigation. Diagnostics separate navigation, visible auth and worksheet verification. |
| Extraction and integrity | `viewpoint_collector.py`, `viewpoint_portfolio.py`, `portfolio_snapshot.py`, `test_portfolio_snapshot.py`, `test_portfolio_browser.py` | Exact designated account identification, ownership checks, separate position and order classification, deduplication, worksheet restoration before atomic publication, and same-account last-known data. |
| Dashboard and scheduling | `viewpoint_export_coord.py`, `viewpoint_portfolio_requests.py`, `connected_accounts.py`, `connected_portfolio_api.py`, `templates/dashboard.html`, `static/js/accounts.js`, `static/css/accounts.css`, `test_portfolio_refresh.py` | Authenticated local request to the serialized collector with coalescing, expiry and a polled receipt. Separate source views, section freshness, last successful update and error messages. |
| Morning email | `application/daily_report/sources.py`, `portfolio_contract.py`, `report.py`, `email_layout.py`, `tests/test_daily_report_email_layout.py` | Shared snapshot in HTML and text, with unavailable and stale sections distinguished from fresh broker-confirmed empty sections. |

## Reporting

The morning report reads the same snapshot as Connected Accounts. It uses
the retained portfolio even when dashboard research endpoints are down.
Both formats label stale retained rows. A broker-confirmed empty section
requires a fresh, complete read. The report omits raw account IDs and broker
order IDs. The current portfolio integration is display-only.

## Regression evidence

- Recovery agent tests passed 95 checks across startup, supervisor,
  collector and equity work roster, including intercepted Edge navigation.
  An exploratory Edge probe exposed a pre-commit Chromium race. The retained
  regression passed after the collector waited for browser navigation to settle.
- The extraction agent passed 49 focused snapshot, browser and reconciliation
  tests. Its initial browser run caught an outdated UI wording assertion.
- The dashboard agent passed 19 focused checks. The synthetic Playwright
  workflow exercised manual click, HTTP 202, queue admission, terminal receipt
  and reread of the newly persisted snapshot.
- Morning-report suite passed 93 checks. Two assertions on the initial run
  caught changed dashboard-unreachable wording. The wording was corrected
  and the suite rerun successfully.
- The protected-artifact checker passed all 54 checks.
- The final focused release suite passed all 162 portfolio, collector,
  supervisor, equity roster and Project B manual-workflow tests.
- The full offline runner executed 2,601 tests. The first run reported one
  failure and 22 errors because the original ALSI and ALMI export and receipt
  files are missing from their legacy folder paths. A second full run used
  temporary fixtures with both exact CSV hashes and the receipts read from
  the retained store. It finished with 2,594 passes, five skips and two
  failures, both requiring the original unnormalized ALMI receipt. The store
  has the normalized receipt with confirmed expiry. The two original-receipt
  tests remain unverified, and the accepted files and receipts were not changed.
- The isolated Project B browser journey reached the frozen hypothesis
  matrix, where the read-only request returned HTTP 503. The same request
  returned 503 from the running baseline `eaac941`. Its retained-data
  evaluator raised `Partial bars cannot masquerade as complete timeframes`.
  The portfolio work leaves that evaluator and its evidence unchanged.

## Operational evidence

- The guarded restart completed at 16:52:02 SAST on code `9012175`.
  `/health` confirmed SHADOW, `live_execution=false`, PostgreSQL
  `localhost:5433/trading` and one listener at `127.0.0.1:5000`.
- An isolated Edge context verified HTTP 200 for Portfolio & Demo, Project B,
  the portfolio unlock and the IG Demo status reader. The displayed manual
  button returned HTTP 409 `COLLECTOR_UNAVAILABLE` from the new capture
  endpoint and surfaced the reason. The browser reported zero page errors.
  The audit browser restricted traffic to the tested loopback routes.
- Both retained futures contracts returned 12 native 30-minute bars after
  the restart, with execution readiness false. The revision-aware ALSI read
  timed out. The ordinary ALSI replay succeeded, and the revision-aware
  ALMI read succeeded.
- Local evidence is in `runtime/project-b-audit/p0-ost-portfolio-2026-12-11/`
  as `live-browser.json` and `portfolio-workspace.png`. The designated portfolio
  and the access key are configured privately on the host. The key uses the
  existing `PAPER_CONTROL_TOKEN` setting in `.env.local`.
- The no-send morning preview completed in `no-send/2026-12-10-20261211T145222999525/`
  under the same evidence folder. It described the unavailable Portfolio
  control and reported no portfolio data. Preview snapshot SHA-256
  `e249c46ce67e730463e01c98936b9188df108446aa843e8d50eadb75c2b78075`.
  Both output formats showed the reason and made no confirmed-empty claim.
- The startup, supervisor and morning report tasks are present and Ready.
  There are zero collector processes and no heartbeat. The last collector
  process exited with `VIEWPOINT_PANEL_NOT_VERIFIED` and authentication
  `UNVERIFIED`. The supervisor retains its daily attempt limits.
- The last successful native portfolio capture is **none recorded**. The
  operational snapshot bytes still match the baseline 12:51 SAST failure
  receipt. Native PB01 and M6 remain open.

## Native acceptance follow-through

The renewed check after the 17:00 SAST supervisor run found the same-day
startup refusal, no heartbeat and no successful portfolio snapshot. Both
one-shot recovery budgets remain spent. The next eligible existing collector
start is 12 December at 07:50 SAST in its interactive Windows session.

The local one-shot task `JSE P0 OST Portfolio Native Acceptance 20261212`
was prepared for 12 December under the same Windows owner. Its
15-minute window checks the automatic collector receipt, verified account,
section freshness, protected dashboard API, and no-send report rendering.
It only reads the existing integration and writes redacted evidence. The
live smoke returned `WAITING_FOR_VERIFIED_COLLECTOR`; the isolated passing
fixture exercised matching account data and rendered both report formats.
The probe and its receipt are `verify-native-portfolio.py` and
`native-acceptance.json` under the local evidence folder listed above.

The owner requested learning from a real navigation demonstration. The
one-shot verifier is now disabled. The local evidence folder contains
`portfolio-navigation-recorder.html`, a recorder for the existing signed-in
ViewPoint chart tab. An isolated Edge test verified a trusted click, native
account selection, the revealed panel, JSON download and redaction of the
account number, table values, typed text and URL query. The live navigation
trace is pending the owner's demonstration.

The owner then selected the standalone Standard Bank OST portfolio for the
demonstration. The local `ost-portfolio-recorder.html` opens a dedicated
recorder for the secure OST site. It records same-origin frame navigation,
read-only section and field labels, and table headings. Clicking the same
favorite after a full page load resumes the trace. The isolated Edge fixture
verified this route, expanded sections, and the redacted JSON export. The
ViewPoint recorder remains available as a separate source workflow.

## Standalone OST demonstration and replay

The 17:51 SAST owner trace identified the exact Portfolio link in the
nested TopMenu frame. The existing signed-in browser confirmed the live
`My Account > Portfolio` frame, its selected-account control, the two-row
positions header and separate JSET cash, available trading funds, portfolio
value, derivatives initial margin and P&L labels. The retained trace is
stored locally in the evidence folder. The recorder has been extended for
this legacy table markup. Real account identifiers and figures are omitted
from this report and the test fixtures.

`application/strategy_radar/ost_portfolio.py` follows the exact recorded
link in the existing OST tab and verifies the destination and selected
account before reading. It parses the observed compact layout and leaves
working orders unavailable because the demonstrated page did not show
them. The existing OST worker's read entry point uses the new path.
`test_ost_portfolio_replay.py` reproduces the verified frame layout and
checks account and route mismatches. The combined OST and existing ViewPoint
portfolio tests passed all 31 checks. The automated replay was exercised on
isolated fixtures. The live browser was inspected read-only, and its data
has not been imported into the operational dashboard or morning report.

**Next executable task** — Run the OST replay in the existing authorized
browser context and verify one source-specific read before wiring OST data
into the shared portfolio display and report.
