## 14 December 2026, 14:18 SAST - OST connection window

The supported restart loaded `12caeac` after a clean preflight. All 274
focused checks and 54 protected file checks passed. The dashboard and
Project B returned HTTP 200. See the [dated result](../../email_report/P0_OST_LIVE_RECOVERY_RESULT_2026-12-14.md)
for the schedule replay, evidence and rollback tags.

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

### Single next executable task

Use the existing Tuesday 15 December 07:50 SAST supervisor run with the
already open OST tab. If Edge requests permission, approve the new prompt
during the active connection window. An available snapshot before the
07:58 priority check gives the 08:00 report the best chance of including
it. A later read can update the dashboard but cannot change a sent report.
Check the protected dashboard and no-send report against the same successful
OST timestamp and the following five-minute receipt.

## 14 December 2026 - earlier live OST recovery

The 07:50 run connected to Edge and the native download check passed. The
chart closed during an equity request. The OST fallback read failed at
07:50:35 and the collector lost the remaining verified context at 07:50:40.
The earlier clean exit code prevented recovery. The 08:00 morning message
recorded delivery and marked the failed portfolio unavailable.

The dashboard loaded `9110a5d` after its guarded restart. A due portfolio
read takes priority over the first chart export on attachment. The collector
checks the recorded nested menu, waits on the original connection during
temporary tab changes and reports context loss as a failure. All 272 focused
tests and 54 protected file checks passed. The audited recovery began at
12:21 SAST on the existing Edge session. No other collector or scheduled
verification job is needed.

See the [dated recovery result](../../email_report/P0_OST_LIVE_RECOVERY_RESULT_2026-12-14.md)
for detailed evidence and rollback. Earlier entries below are historical.

At 12:34 SAST the only collector was waiting for Edge to approve the
connection started at 12:21:11. Edge showed the permission dialog in the
window containing the OST tab. The connection deadline is 12:51:11 SAST.
There was no serving heartbeat or successful native OST capture. Broker
authentication remained unverified. No separate broker login was opened.
The two matching simulated reads 300.596 seconds apart are offline evidence.

## 13 December 2026, evening SAST - OST read and Edge connection recovery

**Native acceptance remains open.** The last collector exited at 14:46:39
with CDP_ATTACH_TIMEOUT, before it could evaluate the OST login or account.
The 17:50 supervisor check recorded DAILY_ATTEMPT_LIMIT. At 21:15 the owner
lock was free, the heartbeat was missing and no native OST snapshot existed.
The later approval could not restart the expired connection. Do not open a
second broker tab, reset the counters or repeat the portfolio recording.

The single master checkout contains `e67afeb` and `ce5c244`. The first
removed the unrelated download check from the portfolio read and verified
the configured account number and name. The second gives an existing Edge
connection 30 minutes and shows the SAST deadline and automatic start limit
in [Portfolio & Demo](http://127.0.0.1:5000/#view=portfolio). Read-only
capture, SHADOW mode and the existing 08:00 report are unchanged. All 250
focused tests and 54 protected artifact checks passed. The broader run still
has missing native futures fixtures. See the [dated result](../../email_report/P0_OST_PROFILE_HANDOFF_RESULT_2026-12-13.md)
for runtime evidence, agent findings, rollback references and limitations.

The live dashboard check exposed a false attempt time on first load. A read
without a saved observation no longer advances the displayed collection clock
or postpones scheduled capture. The no-send preview showed unavailable in
both HTML and plain text. The post-release evidence is in the dated result.

### Single next executable task

Use the existing Monday 14 December 07:50 SAST supervisor run for the first
native OST comparison. Keep one signed-in OST tab available in the current
Edge session. If Edge asks, only a new debugging prompt while the dashboard
shows an active connection window can apply to that run. Aim for connection
before the 07:58 priority read for the 08:00 report. Require a fresh heartbeat,
verified FUT-JACKSON identity, restored account and worksheet, a persisted
OST timestamp shared by the dashboard and no-send preview, and a second
automatic receipt with a later retrieval time.

### Historical evidence

The entries below describe earlier revisions and checks. The current
recommendation above supersedes their retry instructions.

## 13 December 2026, 14:44 SAST — OST reader released

The operational dashboard loaded `e67afeb` after the supported preflight and
graceful restart. One loopback listener serves port 5000 in SHADOW against
PostgreSQL localhost:5433/trading. Both the dashboard and /project-b returned
HTTP 200. Rollback tag `rollback/pre-ost-attached-read-20261213` identifies
the prior code. The attached collector now reads the recorded OST account
menu and table independently of CSV exports. It checks the full configured
number and name and restores the starting account and worksheet. Manual
capture accepts a verified OST session with a fresh heartbeat.

The previous claim that the automatic limit was exhausted was incorrect.
One regular start and the separate one-shot recovery had been used. The
ordinary scheduler still had a second start after its cooldown. Follow the
[dated result](../../email_report/P0_OST_PROFILE_HANDOFF_RESULT_2026-12-13.md)
for the latest native status. Earlier entries below are historical.

## 13 December 2026, 12:25 SAST — Edge attachment and download recovery

The owner enabled Edge remote debugging and approved the attachment. The
existing serialized collector connected to the owner’s default Edge user-data
root, passed process/profile verification, and selected one unique broker
context. It stopped before broker navigation at the local download canary.

The earlier 07:50 VIEWPOINT_PANEL_NOT_VERIFIED failure was an unavailable
authentication session in the separate collector profile. The later attached
run did not fail authentication or a UI selector. It timed out because
Playwright 1.65.1 with no_defaults=True intentionally does not enable Playwright
Download events on Edge’s native default download context. The canary incorrectly
waited for that event.

The collector now uses Browser.downloadWillBegin and Browser.downloadProgress
through a browser CDP session on the same WebSocket, with behavior=default and
events briefly enabled. This preserves Edge’s native download policy and target
folder. Equity and futures exports use the same adapter, read the completed
file path, and remove only their own completed download after reading it. The
canary uses a unique local filename and cleans its own successful or failed
download. Offline tests pass; no native download has yet verified this adapter.

The supervisor blocks same-day routine retry while the canary is pending. The
13 December counters remain one automatic attempt and one failed recovery.
The existing daily supervisor schedule starts at 07:50 SAST and repeats every
five minutes through 17:50. A single next-day scheduled retry is allowed within
that window and uses the same Edge profile; it does not launch the dedicated
collector profile. If authentication has expired, the collector records that
state and stops without opening another login context.

Current runtime: dashboard http://127.0.0.1:5000/#view=portfolio, health HTTP
200, revision 5270530f6f24e87e53bb6d0e3c5c388a4beef818, SHADOW, live execution
false, PostgreSQL localhost:5433/trading. Supervisor task is enabled and Ready.
Collector lifecycle is EXITED at the download-check stage with TimeoutError;
heartbeat is MISSING; supervisor state is CDP_DOWNLOAD_CANARY_REQUIRED. The
canary marker is PENDING. Two earlier generated canary files were removed only
after matching the exact payload. The OST snapshot is absent; last successful
native portfolio capture remains none. No email was sent.

Focused ViewPoint connection, canary, collector, supervisor and native-download
tests: 100 passed after scheduled-retry marker coverage was added. Portfolio,
account-isolation, dashboard-refresh and reporting regression tests: 54 passed.
Compilation and git diff --check passed. The
previous full suite remains 2,635 run, 1 failure, 22 errors, and 5 skipped;
the failures depend on absent ignored native futures fixtures and were not
modified.

## 12 December 2026, 09:54 SAST — scheduled acceptance check processed

The disabled 08:00 SAST native-acceptance task was run manually with its
existing read-only probe for the full bounded 15-minute window. It exited
`WAITING_FOR_VERIFIED_COLLECTOR` (expected blocked status, process exit 1).
Dashboard `/health` was HTTP 200 on revision `9012175`, `SHADOW`,
`live_execution=false`. The existing ViewPoint collector was `EXITED`, its
heartbeat was `MISSING`, and its authentication state was
`AUTHENTICATION_REQUIRED` with startup failure `AUTHENTICATION_FORM_VISIBLE`.
No successful portfolio snapshot exists; all snapshot sections remain
`UNAVAILABLE`. The probe did not start a collector, change browser state,
write a portfolio snapshot, or send email. Its receipt is the ignored local
`runtime/project-b-audit/p0-ost-portfolio-2026-12-11/native-acceptance.json`.

This scheduled check targets ViewPoint and does not perform the standalone
OST replay. The OST parser, account-selection guard and dashboard fixture
checks remain offline-verified only. See the [dated P0 OST result](../../email_report/P0_OST_PORTFOLIO_IMPLEMENTATION_2026-12-11.md).

**Single next executable task:** run the standalone OST replay in the existing authenticated browser context, persist one source-identified read, and verify the same snapshot in the dashboard and morning report.

## 11 December 2026 — P0 OST Portfolio continuation

The interrupted session left collector, portfolio parser and storage, queue,
dashboard API, and report changes in the single operational checkout. The
continuation preserved these changes on `master`. Rollback reference
`rollback/pre-p0-ost-portfolio-20261211` points at the original clean base
`eaac941`.

The recovery agent repaired the startup path in the existing persistent
browser context. A failed pre-commit ViewPoint navigation can fall back
once through the normal OST launcher. Diagnostics distinguish navigation,
the visible broker authentication form and worksheet discovery. Its 95
focused collector, recovery, supervisor and equity roster tests passed.
The previous failed process remains `EXITED` with an unverified session
and no heartbeat. The supervisor's 11 December restart limits still apply.

The morning report reads the shared protected snapshot and retains the
portfolio section if the dashboard research endpoints become unavailable.
Stale sections are labelled in both output formats, and only a fresh,
complete section can establish an empty portfolio section. The 93 focused
morning-report tests passed after restoring the existing unreachable-status
wording expected by two assertions on the initial run.

The extraction package verifies the designated account before publishing an
atomic snapshot. Positions and orders have separate classification and
same-account retention. The browser fixture verified delayed account
selection and worksheet restoration. The dashboard package uses an
authenticated, bounded collector request. Its Playwright fixture verified
the click, queue admission, receipt polling and rendering of the newly
persisted snapshot. The scheduled request uses the same collector and store.

The guarded restart loaded `9012175` at 16:52 SAST. The protected
workspace, unlock, IG Demo status and Project B pages responded successfully.
The new manual action returned `COLLECTOR_UNAVAILABLE`. The isolated
no-send report showed the retained portfolio failure. All 162 focused
release checks passed. The broader suite still has two legacy original ALMI
receipt failures after recovering the exact accepted CSV bytes to temporary
fixtures. The existing Project B frozen matrix returned HTTP 503 on the
unchanged baseline as well.

The ViewPoint collector remains exited with no heartbeat and unverified
authentication. There is no successful native portfolio capture. The next
eligible startup is the existing 12 December 07:50 SAST supervisor cycle.
The 17:00 SAST check confirmed the same-day restriction. The one-shot native
verifier was subsequently disabled at the owner's request to learn from the
actual Portfolio navigation. The local click recorder saves a redacted trace
from the existing ViewPoint chart tab. The isolated Edge test verified the
click, native account choice, revealed panel and downloaded JSON. The live
trace is pending the owner's demonstration.
The owner selected the standalone Standard Bank OST portfolio for the next
demonstration. The separate `ost-portfolio-recorder.html` in the local
evidence folder records its read-only section and field structure and can
resume across full OST page navigation. The Edge fixture passed, including
redaction of account identifiers, financial values and session URL contents.
The owner completed the standalone OST demonstration at 17:51 SAST. The
trace and the open native page identified the nested Portfolio route,
selected-account control and labelled balances and positions. The legacy
OST worker's read entry point now uses the verified route and typed parser.
The combined OST and ViewPoint focused tests passed 31 checks. Automated
OST replay against the native browser and dashboard import remain open.
See the [dated implementation and acceptance report](../../email_report/P0_OST_PORTFOLIO_IMPLEMENTATION_2026-12-11.md).

## 11 December 2026: Portfolio and morning report follow-up

The 08:00 SAST report went out with no portfolio data. The recovered collector
later recorded `PORTFOLIO_CONTROL_UNAVAILABLE` and never produced a successful
snapshot. The toolbar and panel fallback, dashboard refresh, and email state
corrections passed the isolated Playwright collector-to-dashboard and email
test. The guarded restart loaded `e22fbde`. Retained ALSI and ALMI raw bytes
and normalized 30-minute bars matched the operational replay API. Both sources
remain stale research data.

See [the repair and same-day test record](../../email_report/PB01_PORTFOLIO_REPAIR_AND_TEST_2026-12-11.md)
for release evidence and the next native portfolio comparison. PB01 and
overall M6 acceptance remain open.

## 11 December 2026, 13:25 SAST - collector restart and selector recovery

The final guarded dashboard restart returned `RESTARTED` at `95a6ac8`,
`SHADOW`, port 5000, `localhost:5433/trading`, live execution false. Health
reported one port-5000 listener. Operational `master` contains the reviewed
code and this documentation. An earlier preflight stopped at the active local
request guard; after requests drained, the standard preflight and graceful
restart both passed.

The existing collector first recovered to `PANEL_VERIFIED` with fresh
heartbeat. A natural ALSI request retained native 30-minute bytes with SHA-256
`c1f8ef89236a424f2e8c71b1a126b8f50c92d8a506dfd28d9703965eff657ac5` (1,319
bytes; 14 source rows, 12 eligible). The read-only SQLite record and
`/api/project-b/replay` agree; latest eligible interval 09:30-10:00 UTC is
labelled `STALE`/`RESEARCH_DATA`, with live-versus-delayed status unknown,
`execution_ready=false`, and trade workflow disabled. `/project-b` returned
200; the chart was not visually inspected.

ALMI failed three times within one bounded slot: once while clearing search
and twice while verifying the selected chart. No ALMI receipt was produced in
that slot. The same planned maintenance request ID
`0495c46e127e19b0e1a1e3ca05231f96` first failed its release handshake because a
handled restore `TimeoutError` remained in the lifecycle. The narrow correction
accepted only the same request/process with exit code 0, clean serve exit,
verified panel and no pending requests; counters were not incremented again.
That request launched one new process, which exited at 13:05 SAST with
`VIEWPOINT_PANEL_NOT_VERIFIED`. The safe diagnostic records a navigation
timeout before the page reached the ViewPoint host; no authentication form was
visible. The 13:15, 13:20 and 13:25 tasks returned exit code 2 and did not
relaunch; the supervisor task is `Ready` for its 13:30 check.
Current status: collector `EXITED`, authentication unverified, heartbeat
missing, pending requests zero; daily counters are automatic 1, failed
recovery 1 and planned maintenance 1.

The final isolated branch passed 85 focused tests and the safe full suite
passed **2,583 tests with five skipped**. Protected artifacts passed **54/54**.
See the [11 December result](../../m6/PROJECT_B_COLLECTOR_RESTART_AND_SELECTOR_RECOVERY_RESULT_2026-12-11.md),
[ADR 0109](../../adr/0109-viewpoint-recovery-after-handled-timeout.md), and
[M6 acceptance review](../../m6/M6_ACCEPTANCE.md).

M6 remains open: stable current ALSI/ALMI collection, current equity
continuity, native PB01, formal M3 and empirical M4 acceptance remain
unverified. Do not manually start the collector or sign in; leave the existing
scheduled supervisor and its recorded daily caps in control.

**Single next executable task:** at the first normal supervisor check on the
next SAST day, verify startup of the existing dedicated profile. If it reaches
`PANEL_VERIFIED` with a fresh heartbeat, observe one natural 30-minute futures
slot and validate raw bytes, read-only storage, replay API and visible chart.
Do not request another login or manual capture.

## 11 December 2026, 09:16 SAST - native 30-minute collection partial

The naturally scheduled futures cycle failed ALSI at `verify selected
security` after its 15-second wait, then retained a native ALSIMN/ALMI
30-minute CSV at 09:16:42 SAST. Read-only verification confirmed the raw
SHA-256, 1,113-byte payload, 12 source rows, 10 eligible rows, and matching
stored receipt. The latest completed bar ended at 09:00 SAST; the following
09:00-09:30 bar was incomplete at acquisition. Its source publication clock
is absent, delay is unverified, the replay API labels it stale/historical,
and execution readiness is false. The replay API and Project B page returned
HTTP 200; a visual chart check was not performed.

The dev-only selector candidate extends the futures identity wait to 30
seconds; equity remains at 15 seconds and exact security/table checks remain
mandatory. It is based on `origin/master` `d61d0c1`; the prior documentation
branch remains preserved. Focused tests: 162 passed. Full offline suite: 2,574
passed, five skipped. Nothing was promoted or restarted, and the authenticated
collector/profile was not touched.

M6 is still open: stable ALSI collection, current equity continuity, PB01,
formal M3 acceptance, and M4 empirical acceptance remain unverified. Preserve
manual-only broker submission and the unknown live-versus-delayed status.

**Single next executable task:** review the 30-second futures selector wait
candidate and, only after a controlled release, observe a natural ALSI slot
and validate its receipt through provenance, storage, API, and chart. Do not
request another login, manual capture, or duplicate collector session.

## 10 December 2026, 16:18 SAST - dashboard active, collector authentication pending

Final verification passed: **91 focused tests** and **2,559 full offline tests (five skipped)**. The headless terminal journey and read-only API checks passed; the futures-store SHA-256 is unchanged. Development commits `132b4d6`, `805582e` and `7630fad` are pushed, and operational `master` is fast-forwarded to `7630fadca073c267a3ebed05fa4baaa2b0cb73c1`. The guarded dashboard restart returned `RESTARTED`. Current `/health` reports `SHADOW`, `live_execution=false`, port 5000, `localhost:5433/trading`, revision `7630fadca073c267a3ebed05fa4baaa2b0cb73c1`.

The supervisor used the same authorized maintenance request exactly once. Collector setup stopped at `MAINTENANCE_AUTHENTICATION_REQUIRED` during `restore ViewPoint session`; lifecycle is `EXITED` and heartbeat is missing. The daily counters remain automatic starts 2, failed recoveries 1, planned maintenance 1. No additional restart or login was attempted.

The 16:20 scheduled supervisor tick returned exit code 2 without a collector launch. Final read-only `/health` still reports revision `7630fadca073c267a3ebed05fa4baaa2b0cb73c1`, `SHADOW`, live execution disabled, collector `EXITED`, and heartbeat `MISSING`.

Read-only `30m` replay GETs report ALSI and ALMI as five-minute historical sources aggregated for 30-minute display (14 and 11 eligible five-minute bars; 0 native 30-minute bars for either). No native 30-minute CSV receipt exists yet. No live-data claim is made. M3/M4 acceptance and overall M6 remain open.

See the [native interval result](../../m6/PROJECT_B_NATIVE_30M_INTERVAL_RESULT_2026-12-10.md), [ADR 0107](../../adr/0107-bounded-operator-maintenance-restart.md), and [M6 acceptance review](../../m6/M6_ACCEPTANCE.md).

**Single next executable task:** diagnose and repair reuse of the existing signed-in ViewPoint session without another login request, then verify one native 30-minute receipt through storage, API and chart.

## 10 December 2026, 16:06 SAST - same-request release recovery

The single authorized maintenance invocation used request `3927b71b5dd01d2d431a60547f415d8a` for collector PID 2768. The owner exited with code 0 from `serve chart requests` and retained the verified-at-startup authentication state. The caller then timed out and recorded `RELEASE_TIMEOUT`; the 16:00 supervisor correctly failed closed, with automatic attempts still 2 and the maintenance quota still 1. Operational `/health` remains `SHADOW`, `live_execution=false`, revision `ca12be520e68e5b8ba7eef4e0e009cba52db5181`; the collector is exited with a missing heartbeat. Edge process 24128 remains running; no browser process was stopped.

The isolated correction accepts a `RELEASED` or caller-written `RELEASE_TIMEOUT` only when request IDs and collector PID match, the lifecycle is a clean authenticated `serve` exit, and the supervisor's queue/profile checks pass. It reuses the already-spent maintenance authorization and leaves automatic retries unchanged. **91 focused ViewPoint/data-path tests passed.** Python compilation and `git diff --check` passed. Full-suite rerun after this correction remains pending; native 30-minute capture remains unverified.

See the [native interval result](../../m6/PROJECT_B_NATIVE_30M_INTERVAL_RESULT_2026-12-10.md), [ADR 0107](../../adr/0107-bounded-operator-maintenance-restart.md), and [M6 acceptance review](../../m6/M6_ACCEPTANCE.md).

**Single next executable task:** run the full offline suite for this final correction, then promote it and let the scheduled supervisor recover only this matching maintenance request; restart the dashboard through its passing preflight and verify a naturally scheduled native 30-minute ALSI/ALMI receipt end to end.

# Current Project B recovery checkpoint - 12 December 2026

## 12 December 2026, 11:01 SAST - OST integration deployed; native capture blocked

The controlled dashboard restart returned `RESTARTED` on application commit
`076e6c12b412534a438effddc7fe3bb38b4982f0`. A fresh `/health` check returned
`ok`, `SHADOW`, live execution false, PostgreSQL `localhost:5433/trading`,
and exactly one listener on port 5000. The actual dashboard route returned
HTTP 200. Read-only Edge verification opened Portfolio & Demo without page
errors; it correctly shows Standard Bank unavailable because no OST snapshot
has been captured. The screen evidence is
`runtime/project-b-audit/p0-ost-portfolio-2026-12-12/dashboard-after-deploy.png`.

The collector remains `EXITED`, `AUTHENTICATION_REQUIRED`, with
`AUTHENTICATION_FORM_VISIBLE` and heartbeat `MISSING`. Scheduled tasks remain
Ready. No browser session was launched or changed. The OST snapshot is still
absent and there is no successful native portfolio capture.

**Single next executable task:** when the existing dedicated Edge profile has
its authenticated OST session, request one bounded dashboard capture and
verify the exact native snapshot in the dashboard and morning email.

## 12 December 2026, 10:56 SAST - OST reader integrated; live capture unavailable

The standalone OST route now runs through the existing serialized ViewPoint
collector's persistent Edge context and request queue. The reader follows the
observed nested `My account > Portfolio` link, verifies the selected
`FUT-JACKSON` label before reading, maps the observed summary and position
labels, and restores the prior worksheet after both successful and failed
reads. Working orders remain `UNAVAILABLE` because the OST Portfolio page does
not display them.

OST is stored at `runtime/portfolio/ost-snapshot.json`, separate from the
legacy ViewPoint `snapshot.json`. Writes are atomic and reject a missing or
mismatched portfolio label, an unverified account, or rows assigned to another
account. Failed attempts retain same-account successful rows as stale. The
Portfolio & Demo screen, bounded manual refresh, five-minute/morning/close
scheduler, and morning email now consume the OST store. IG Demo and strategy
simulation remain separate sources; broker orders are never submitted.

The final focused cross-package run passed **215 tests**, including the nested
OST route, exact account selection, field extraction, failure-time worksheet
restoration, account separation, persistence through a new store instance,
dashboard manual-refresh queue through the existing collector, scheduled
refresh and report rendering. Python compilation, `node --check` and
`git diff --check` passed. A broader Project B native replay attempt remains
blocked by missing ignored 4 December capture and receipt files under
`runtime/project-b-audit`; its matrix read returned HTTP 503 on the unchanged
baseline. No source evidence was recreated or modified.

At 10:50 SAST, the live dashboard returned HTTP 200 in `SHADOW`, with live
execution disabled, PostgreSQL `localhost:5433/trading`, and one listener on
port 5000. It was still serving revision `9012175bf443c6511906e8548efae0b19b4d9f70`
before the controlled restart of this implementation. The supervisor task was
`Ready`; the collector was `EXITED`, startup failure
`AUTHENTICATION_FORM_VISIBLE`, authentication `AUTHENTICATION_REQUIRED`, and
heartbeat `MISSING`. The existing dedicated profile directory is present, but
there is no authenticated collector context to reuse. No collector retry,
browser launch, or login was triggered. The OST target is configured; no OST
snapshot exists and the last successful native portfolio capture is **none**.

Dashboard address: [Portfolio & Demo](http://127.0.0.1:5000/#view=portfolio).
The dated implementation and runtime result is
[P0_OST_PORTFOLIO_INTEGRATION_RESULT_2026-12-12.md](../../email_report/P0_OST_PORTFOLIO_INTEGRATION_RESULT_2026-12-12.md).

**Single next executable task:** when the existing dedicated Edge profile next
has its authenticated OST session, issue one bounded dashboard capture and
verify that exact native snapshot in the dashboard and morning email.

# Current Project B recovery checkpoint - 10 December 2026

## 10 December 2026, 17:52 SAST — interval, retry, and timeframe reconciliation

The owner's ViewPoint observation places ALSI/ALMI publication on an apparent
30-minute cycle. Retained evidence still proves only native five-minute CSVs:
199 provenance receipts (ALSI 98, ALMI 101), each with matching raw bytes and
hashes. The operational futures database has 91 ALSI and 46 ALMI five-minute
capture versions and zero native 30-minute rows. Publication frequency and
provider delay remain unverified; historical five-minute exports do not prove
that new data was published every five minutes.

The development candidate keeps native 5m and 30m intervals available per
contract, defaults collection to 30m every 30m, serializes ALSI before ALMI,
suppresses duplicate pending requests, and spaces failed-slot retries by five
minutes with a three-attempt cap. The previous 30-second same-slot retry
produced three requests per contract about 46 seconds apart. ALSI failed while
verifying the selected security and ALMI while clearing search, both before a
CSV event; excess retries wasted work but did not cause those selector errors.
New receipts will measure export-start-to-download and event-to-file-complete
durations; no new export occurred to measure them.

Native five-minute bars remain intact. The terminal allows 5m/15m/30m display
from a five-minute source, labels aggregation, preserves incomplete windows,
and keeps frozen hypothesis evaluation on five-minute bars. If native 30m
data is later retained, it remains native and smaller display intervals are
disabled; frozen five-minute rules are explicitly unavailable on 30m inputs.
No strategy parameters were changed.

The focused suite passed **113 tests**. The integrated headless Edge terminal
journey passed, including native 5m ALSI rendering and 30m aggregation; the
read-only source-store hash was unchanged. Python compilation, JavaScript
syntax, and `git diff --check` passed. The ALMI 8 December as-of selection was
unavailable because its retained capture followed the requested cutoff; no
source capability was inferred from it.

The operational dashboard remains on loaded revision
`7630fadca073c267a3ebed05fa4baaa2b0cb73c1`, `SHADOW`, live execution false,
PostgreSQL 5433. The collector remains `EXITED` at `restore ViewPoint session`,
authentication `UNVERIFIED`, heartbeat missing, and the dedicated Edge
process absent. The legacy maintenance marker says
`AUTHENTICATION_REQUIRED` / `VIEWPOINT_PANEL_NOT_VERIFIED`, which is not
authentication proof. The one maintenance restart has already been used; no
additional recovery or login was attempted. Native 30m, current equity, and
PB01 captures remain unverified. The 08:00 report task is enabled/Ready; no
email or broker action occurred. The 55432 research database was not written.

Details: [interval/cadence result](../../m6/PROJECT_B_INTERVAL_CADENCE_RESULT_2026-12-10.md),
[native interval history](../../m6/PROJECT_B_NATIVE_30M_INTERVAL_RESULT_2026-12-10.md),
and [ADR 0108](../../adr/0108-futures-source-interval-and-acquisition-cadence.md).

**Single next executable task:** selectively release the reviewed candidate
through the existing fast-forward and guarded dashboard restart, then use the
next eligible supervisor startup for one controlled native 30m ALSI receipt
and end-to-end verification before attempting ALMI.

## 10 December 2026, 15:22 SAST — native futures interval corrected to 30 minutes

The owner clarified that ALSI/ALMI candles are published in ViewPoint at
30-minute intervals. The previous collector had selected `5 Min`, queued
five-minute requests, and required five-minute CSV timestamps. This was an
unverified implementation assumption. The isolated development candidate now
requests 30-minute futures candles, validates and stores the declared native
interval, uses it in replay/timeline APIs, and selects a 30-minute display for
the native futures contracts. The equity collector remains five-minute.

A read-only inspection of the operational futures store found only five-minute
captures for both exact contracts. ALSI's latest retained capture was acquired
on 8 December. ALMI's latest retained capture was acquired at
`2026-12-10T13:10:31Z` and its latest eligible source interval ended at
`2026-12-10T12:35:00Z`; provider publication delay is unknown. No 30-minute
capture exists yet. These rows remain historical evidence, not live data.

Focused tests passed (**89**); the full offline suite passed (**2,557**, five
skipped). The isolated headless Edge journey verified 30-minute selection and
disabled smaller intervals for both futures while labelling the available
legacy replay as five-minute source data. Its development source-store hash
was unchanged. `/health` read-only verification still reports operational
revision `ca12be520e68e5b8ba7eef4e0e009cba52db5181`, `SHADOW`,
`live_execution=false`, port 5000 and `localhost:5433/trading`; the existing
collector is `PANEL_VERIFIED` with a fresh heartbeat. The 30-minute change is
not yet operationally active at this checkpoint. M3/M4 and overall M6 remain
open.

Details: [native 30-minute result](../../m6/PROJECT_B_NATIVE_30M_INTERVAL_RESULT_2026-12-10.md)
and [ADR 0106](../../adr/0106-native-viewpoint-futures-interval.md).

**Single next executable task:** selectively promote the reviewed change by
the established release and maintenance path, then verify the next naturally
scheduled native 30-minute ALSI/ALMI receipt through storage, API and chart.
Do not request another login, manual CSV, recapture or screenshot.

## 10 December 2026, 15:44 SAST — maintenance restart guard separated

The first controlled operational maintenance invocation returned
`DAILY_ATTEMPT_LIMIT` before changing the collector marker or stopping the
healthy owner. Read-only checks confirmed the existing collector PID remained
`PANEL_VERIFIED` with a fresh heartbeat, no queued request and the authenticated
collector state intact. Operational `/health` remained on loaded revision
`ca12be520e68e5b8ba7eef4e0e009cba52db5181`; the code promoted moments earlier
was not yet active in either process.

The cause was confirmed in the supervisor: an explicit, graceful maintenance
restart shared the two-start automatic failure budget. The isolated fix now
uses a distinct one-per-day maintenance counter and request ID, preserves the
automatic attempt count, requires the existing verified owner and cooldown,
checks the drain/queue/profile conditions, and prevents a second launch while
startup is in progress. **90 focused tests** and the **2,558-test full offline
suite (five skipped)** passed. Python compilation and `git diff --check` also
passed. Overall M6 remains open; no native 30-minute capture has yet been
received.

See the [updated native interval result](../../m6/PROJECT_B_NATIVE_30M_INTERVAL_RESULT_2026-12-10.md),
[ADR 0107](../../adr/0107-bounded-operator-maintenance-restart.md), and
[M6 acceptance review](../../m6/M6_ACCEPTANCE.md).

**Single next executable task:** promote the maintenance-guard correction,
then invoke the guarded collector maintenance and dashboard restart once and
verify the next naturally scheduled native 30-minute receipt end to end. Keep
the automatic retry counter, authenticated session and market data intact.

## 10 December 2026, 14:32 SAST — third automatic slot repeats selector failure

The next natural slot (`bar:2026-12-10T12:25:00Z`) exhausted all three
automatic attempts for both registered contracts. ALSI timed out at `verify
selected security`; ALSIMN timed out at `clear security search`, matching the
previous 14:15 and 14:20 SAST slots. The queue returned to zero. No manual
chart request, counter reset, or recovery retry was made.

The collector remains `PANEL_VERIFIED` and serves chart requests with a fresh
heartbeat. The 14:30:30 scheduled supervisor cycle returned `0` /
`OWNER_RUNNING`; automatic starts remain 2 and the operator recovery count
remains 1. `/health` at 14:31:10 reports loaded executable revision
`ca12be520e68e5b8ba7eef4e0e009cba52db5181`, `SHADOW`, live execution disabled,
`localhost:5433/trading`, and one listener. Subsequent master commits contain
records only; no restart was needed for those documentation changes.

No newer capture succeeded after the one integrity-verified 14:10 slot. That
`ALSIMN-DEC26.EDM` receipt remains historical with live-versus-delayed status
unknown. The automatic portfolio refresh remains unavailable, no PB01 snapshot
has a successful retrieval, and the PB01 consumer remains disabled. M3, M4,
native M5, and overall M6 remain open.

**Single next executable task:** diagnose and repair the pinned-chart
search/selection path offline using the three repeated sanitized failure
stages and integrity-verified native capture. Preserve retry caps and source
lineage, run focused and full offline suites, then observe a later natural
slot. Do not request another login, CSV, screenshot, or manual recapture.

---

## 10 December 2026, 14:28 SAST — selector failure reproduced in second slot

The automatic futures collector reproduced the selector failure in its next
natural slot. For both `bar:2026-12-10T12:15:00Z` and
`bar:2026-12-10T12:20:00Z`, each registered contract exhausted the three
permitted attempts. `ALSI-DEC26.EDM` timed out at `verify selected security`;
`ALSIMN-DEC26.EDM` timed out at `clear security search`. The source-delay
classification remains unverified. No manual request, repeated recovery, or
counter reset occurred.

The same collector remains `PANEL_VERIFIED` at `serve chart requests` with a
fresh heartbeat and no pending requests. The 14:25:25 supervisor cycle
reported `OWNER_RUNNING` with result `0`. Automatic starts are still 2 and the
operator recovery count is 1. `/health` at 14:28:41 reports loaded code
revision `ca12be520e68e5b8ba7eef4e0e009cba52db5181`, `SHADOW`, live execution
disabled, `localhost:5433/trading`, and one listener. The documentation-only
master HEAD is `764a4ee27fe52e3983f42fc037143f6e68629131`; it was not restarted.

The successful 14:10 slot remains the only new accepted capture: one
integrity-verified `ALSIMN-DEC26.EDM` historical capture with unknown
live-versus-delayed status. No later slot has been accepted as current data.
PB01 remains unavailable, with no successful snapshot and its consumer
disabled. M3 formal acceptance, M4 empirical acceptance, native M5, and overall
M6 remain open.

**Single next executable task:** diagnose and repair the pinned-chart search
and selection timeouts offline using the sanitized failure stages and the
verified capture. Preserve the three-attempt automatic cap and source lineage;
run focused and full offline suites, then observe a later natural slot. Do not
request another login, CSV, screenshot, or manual recapture.

---

## 10 December 2026, 14:23 SAST — native receipt and selector status

The owner confirmed completing normal sign-in in the collector's dedicated
Edge window. The same verified Python collector remains at `PANEL_VERIFIED`,
stage `serve chart requests`, with a fresh heartbeat. Supervisor cycles at
14:10:10, 14:15:15, and 14:20:20 SAST reported `OWNER_RUNNING`; there was no
second launch. Automatic starts remain 2 and the single operator recovery
remains 1.

The already configured automatic futures lane ingested one
`ALSIMN-DEC26.EDM` five-minute capture at 14:17:12 SAST. Its raw CSV and
provenance receipt both match SHA-256
`9a6b611947a7c5abda5d930a4e2528a6f7637073c12079d7da2a4bade345693b`. A
read-only, query-only SQLite inspection confirmed the matching stored capture:
503 rows, 490 eligible for replay, 13 outside the session, contract expiry
17 December 2026, and raw index-point units. The latest source interval began
at 14:00 SAST; acquisition completed at 14:17:12 SAST. The stored status is
`Historical capture; live versus delayed status unknown`, with the original
provider publication clock unavailable and `execution_ready=false`. It is
historical research evidence, not a live quote.

For the following slot beginning 14:15 SAST, the automatic lane exhausted its
three permitted attempts for both registered contracts. ALSI timed out at
`verify selected security`; ALSIMN timed out at `clear security search`. Their
source-delay classification remains unverified. The automatic portfolio
refresh returned `UNAVAILABLE` / `PORTFOLIO_CONTROL_UNAVAILABLE`; the shared
snapshot still has no successful retrieval and the PB01 consumer remains
disabled. This audit did not read account or position values. No manual
request, CSV import, screenshot, database write, order, email, or broker
mutation occurred.

Detailed evidence is in the [takeover report](../../m6/CODEX_TAKEOVER_AND_INTEGRATION_REPORT_2026-12-10.md),
[M6 acceptance review](../../m6/M6_ACCEPTANCE.md), and [package results](../../m6/PROJECT_B_TAKEOVER_RESULT_2026-12-10.md).
M3, M4, native M5, and overall M6 remain open on their recorded evidence
gates.

**Single next executable task:** diagnose and repair the pinned-chart search
and selection timeouts offline using the sanitized error stages and the
integrity-verified native capture. Keep the three-attempt automatic slot cap
and preserve source lineage; run focused and full offline suites before
observing a later naturally scheduled slot. Do not request another login, CSV,
screenshot, or manual recapture.

---

## 10 December 2026, 14:10 SAST — controlled release and recovery verified

The reviewed `codex/project-b-takeover-20261210` candidate was fast-forwarded
to operational `master` and pushed at
`ca12be520e68e5b8ba7eef4e0e009cba52db5181`. The pre-release commit
`9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7` is retained remotely as
`codex/pre-takeover-master-20261210`. `scripts/restart_dashboard.ps1 -WhatIf`
passed its full preflight; the supported graceful restart returned
`RESTARTED`. The running dashboard reports the new revision, `SHADOW`, live
execution disabled, operational PostgreSQL `localhost:5433/trading`, and one
port-5000 listener.

The existing dashboard recovery control accepted exactly one CSRF-protected
recovery request after showing an exited `COLLECTOR_ERROR`, two automatic
starts, no operator recovery, no heartbeat, no queued requests, and no active
marker. The scheduled 14:05:05 supervisor launched the verified collector
under its dedicated Edge profile. Its lifecycle moved from
`AUTHENTICATION_REQUIRED` to `PANEL_VERIFIED`, reached `serve chart requests`,
and produced a fresh heartbeat. The 14:10:10 scheduled supervisor check
reported `OWNER_RUNNING`, with no pending requests or second launch. Automatic
starts remained at 2 and the operator recovery count is 1. No credentials
were entered.

All four key scheduled tasks still use the same interactive user SID. The
07:30 swing-data task returned `2` through its existing stale OST export
refusal; the normal morning report schedule remains intact and no email was
sent. `/health` confirms the new executable revision. The retained research
database remains isolated and read-only on port 55432.

No current ALSI/ALMI bar capture or validated PB01 snapshot was produced in
this bounded verification. The snapshot remains unavailable with
`VIEWPOINT_WORKSHEET_STATE_UNKNOWN`, and its consumer stays disabled. M3 formal
acceptance and IT01–IT14 allocation, M4 empirical acceptance, native M5
account/fill verification, and overall M6 acceptance remain open. Historical
data is not presented as live. No order, broker mutation, email, database
migration, or database write occurred.

Detailed results are in [the takeover report](../../m6/CODEX_TAKEOVER_AND_INTEGRATION_REPORT_2026-12-10.md)
and [the package results](../../m6/PROJECT_B_TAKEOVER_RESULT_2026-12-10.md).

**Single next executable task:** use the already authenticated collector for
one bounded read-only current ALSI/ALMI capture; preserve source clocks and
validate its saved receipt and visible chart path. Verify PB01 only if that
same collector produces a validated snapshot. Do not issue another recovery
request or label retained history as live.

---

## 10 December 2026, 13:50 SAST — final recovery candidate verified

The isolated `codex/project-b-takeover-20261210` candidate remains based on
`origin/master` at `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`. It now preserves
a committed OST login page when DOM navigation stalls, reports an explicit
authentication state, and keeps the existing 30-minute normal owner window.
This addresses a code path that could close a committed login page after a
navigation timeout; it does not prove that this caused the earlier
`TargetClosedError`.

Final offline verification passed **2,553 tests with five skips**; the focused
collector/supervisor/dashboard/research/replay group passed **113 tests**.
The isolated headless Edge journey covered five replay modes, nine synthetic
lifecycle steps, and swing return navigation with zero page, console, request,
unexpected HTTP, or external-network errors. Temporary synthetic data was
removed, and the retained store hash was unchanged. `git diff --check` passed.

The pre-promotion operational runtime remained `SHADOW`, live execution
disabled, revision `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`, database port
5433. The historical retained reader remains isolated and read-only on port
55432. The 07:30 swing task's result `2` reflects stale OST export refusal;
fresh independent source receipts remain separate. PB01 is still unavailable
with `VIEWPOINT_WORKSHEET_STATE_UNKNOWN`, and the snapshot consumer remains
disabled. No email, order, broker mutation, data import, or DB write occurred.

Transcript recovery, selective branch review, package evidence, and milestone
disposition are in [the takeover report](../../m6/CODEX_TAKEOVER_AND_INTEGRATION_REPORT_2026-12-10.md),
[the transcript index](../../m6/COPILOT_TRANSCRIPT_RECOVERY_INDEX_2026-12-10.md),
and [the package result](../../m6/PROJECT_B_TAKEOVER_RESULT_2026-12-10.md).
M3 formal acceptance, M4 empirical acceptance, native M5 verification, and
overall M6 acceptance remain open on their recorded evidence gates.

**Single next executable task:** commit and normally push the reviewed
candidate; tag the clean operational baseline; run
`scripts/restart_dashboard.ps1 -WhatIf`; then promote and restart once. Verify
the loaded revision and scheduled-task state before using one audited
failed-collector recovery request.

---

## 10 December 2026, 13:07 SAST — P03B worktree amalgamation review

The six-file dirty `codex/p03b-mtn-recovery` worktree is based on a commit 26
commits behind current `master`. Its chart-candle reader and rendering,
per-symbol partial receipt handling, 150-second collection window,
blank-previous-chart handling, monitor cadence, and associated native-bar test
are already present in the current checkout. Current-master regression checks
passed: 14 intraday integration tests, 14 monitor tests, and the previously
reported 42 collector/supervisor/dashboard tests. No P03B hunks needed porting.

A whole-branch merge would remove newer M6 recovery, supervisor, dashboard,
portfolio and authentication safeguards. One remaining API delta removes the
current trade-plan instrument eligibility check; it is excluded. The original
dirty worktree and branch remain untouched. At 13:07, operational health is
`ok` on `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`, `SHADOW`, live execution
false, PostgreSQL `localhost:5433/trading`; collector auth is `UNVERIFIED`,
heartbeat `MISSING`. The 13:05:05 supervisor check still returned scheduler
result `0`; current code remains undeployed.

Result details: [`PROJECT_B_TAKEOVER_RESULT_2026-12-10.md`](../../m6/PROJECT_B_TAKEOVER_RESULT_2026-12-10.md).

**Single next executable task:** trace the 10 December 07:30 swing-data task
failure and Project B snapshot gates using redacted metadata and read-only
queries, then decide whether any retained-input handoff fix is safe to promote.

---

## 10 December 2026, 13:03 SAST — browser-close diagnostics

The candidate instruments the existing collector context with page-close,
page-crash and context-close events. It stores only UTC time, current
collector stage, event type, process ID, a broker-host allowlist label, and
whether normal cleanup had begun. URLs, page text, cookies, credentials and
filesystem paths are not recorded. A cleanup `TargetClosedError` no longer
masks the original collector exception. One additional sanitizer regression
test passes; 42 focused collector, supervisor and dashboard-control tests
pass in total, and Python compile checks pass.

Operational `/health` remains `ok` on master `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`,
`SHADOW`, live execution false, database port 5433; collector auth is
`UNVERIFIED` and heartbeat `MISSING`. The diagnostics and recovery panel are
not deployed and no recovery was requested. The separate `codex/p03b-mtn-recovery`
worktree remains dirty with six files; it has not been changed.

Result details: [`PROJECT_B_TAKEOVER_RESULT_2026-12-10.md`](../../m6/PROJECT_B_TAKEOVER_RESULT_2026-12-10.md).

**Single next executable task:** review the six-file dirty P03B diff against
current master and port only compatible, tested hunks into the takeover
branch, leaving the original worktree untouched.

---

## 10 December 2026, 12:59 SAST — dashboard recovery request implemented

The isolated candidate now has a local-only ViewPoint collector panel in the
System tab and a CSRF-protected one-shot failed-collector request. It queues a
request for the existing five-minute supervisor; it never starts a second
supervisor, clears a request, or changes the automatic attempt counter. Before
acceptance and again before launch it requires an exited collector error, a
free owner lock, a missing or stale heartbeat, an available dedicated profile,
no pending UUID export request, a passed cooldown, and an unused daily
operator-recovery allowance. The dashboard displays collector lifecycle,
authentication and heartbeat state, and queued request count, with no
portfolio values.

Forty-one focused tests passed, including owner/profile/heartbeat/queue/cooldown
guards, one-shot counter preservation, loopback/host validation, and
same-origin CSRF. The dashboard template rendered with the new panel and
script; the new JavaScript passed `node --check`. Playwright is unavailable in
the checkout and the computer-use browser host is unavailable, so no visual
browser journey was completed. Operational runtime remains on
`9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`: health `ok`, `SHADOW`, live
execution false, database `localhost:5433/trading`; collector auth is
`UNVERIFIED` and heartbeat `MISSING`. No operational changes were made.

Result details are in [`PROJECT_B_TAKEOVER_RESULT_2026-12-10.md`](../../m6/PROJECT_B_TAKEOVER_RESULT_2026-12-10.md).

**Single next executable task:** add sanitised Edge/page-close and browser
crash events to the collector lifecycle record, then use the one authorized
recovery request in the operational runtime to determine whether the error
repeats and verify the post-restart owner/auth/heartbeat state.

---

## 10 December 2026, 12:41 SAST — isolated supervisor diagnostics package

On `codex/project-b-takeover-20261210`, the first isolated recovery package
removes the visible PowerShell console flag from the ViewPoint setup helper
(its output was already redirected to the startup log) and maps blocked
supervisor states such as `DAILY_ATTEMPT_LIMIT` to a non-zero scheduled-task
result. Five focused supervisor tests pass. This code is not yet deployed.

The operational dashboard was rechecked at 12:41 SAST: `/health` is `ok`,
loaded revision `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`, `SHADOW`, live
execution false, and PostgreSQL `localhost:5433/trading`. Collector
authentication remains `UNVERIFIED` and heartbeat `MISSING`. No operational
process, task, database, or broker session was changed. The desktop launch
cause is bounded: the app opened two setup helpers before reaching its daily
attempt limit; no further setup launch occurred after the limit, and the exact
actor behind the collector's `TargetClosedError` remains unknown. At 12:42,
the supervisor task's last run was 12:40:40 with scheduler result `0`, while
its persisted state was `DAILY_ATTEMPT_LIMIT` (2 automatic attempts); the
candidate exit-code correction is not live yet.

Result: [`PROJECT_B_TAKEOVER_RESULT_2026-12-10.md`](../../m6/PROJECT_B_TAKEOVER_RESULT_2026-12-10.md).

**Single next executable task:** add and test a dashboard-visible, one-shot
failed-collector recovery request that preserves the daily automatic attempt
count, requires the dedicated profile and request queue to be clear, and
cannot launch a second collector owner.

---

# Prior Project B recovery checkpoint — 9 December 2026

## 9 December 2026, 18:30 SAST — targeted release deployed

The accepted OST launcher fallback and narrowly scoped read-only retained
research reader are now deployed with dashboard restart control on operational
`master`. Loaded revision and pushed operational commit:
`9dcc6afcd7eeb470fc0de8684d6b71bf23ef7d63`. `/health` returned `ok` on port
5000, checkout `JSE-Trading-Execution-Dash`, `SHADOW`, live execution disabled,
and `localhost:5433/trading`. The existing one-shot
`Trading System Local PC Startup` task was used; its last result was `0`.
The 07:50:50 supervisor and 08:00 report schedules remain unchanged and Ready.

The old dashboard predated the control endpoint and its detached console could
not receive the earlier control signals. After confirming no established
clients, active same-user database work, queued/running Radar jobs, monitor
worker, supervisor run, or email run, only the positively identified legacy
dashboard wrapper and listener were stopped once. No other process or
scheduled-task definition was changed. The new
[`restart_dashboard.ps1`](../../../scripts/restart_dashboard.ps1) performs
bounded operational-identity and idle-work checks, requests an authenticated
loopback drain, waits for port 5000 to release, starts the existing task, and
verifies the new revision. It counts active HTTP requests rather than idle
keep-alive connections, so a passive dashboard tab is not a permanent
deployment blocker. Its live `-WhatIf` preflight authenticated successfully
and left the listener unchanged. The token provider is idempotent and keeps
the token under the current user's protected LocalAppData directory; the
token itself is not recorded here.

The learning projection is `AVAILABLE` and explicitly reports read-only
source `localhost:55432/trading_local_20261015`. The retained dataset remains
`LOCAL_DATA_RECEIVED` / `HISTORICAL_NOT_CURRENT`, observed
`2026-10-30T05:30:03Z`; current research inputs are `UNAVAILABLE`. It is not
live research. The existing `Trading System Local Swing Daily Data` task runs
`trading-system-complete/scripts/collect_swing_data.py` at 07:30. Its 9
December run returned result `2` (`OST_EXPORTS_EXPIRED`); the scheduled action
has no `--upload` argument, and its stale OST branch deliberately does not
upload. That task is the existing local daily source-refresh mechanism, not a
writer to the read-only 55432 database. No refresh or database write was
started here.

The collector startup fallback and reader implementation are deployed, but
there is still no verified current broker authentication, collector heartbeat,
fresh ALSI/ALMI or equity collection, or native PB01 snapshot. The supervisor
remains available for its next scheduled invocation; it was not manually
restarted. No email, login, manual export, database mutation, or broker action
occurred. Five dashboard-control unit tests passed; the token helper was
repeated successfully, relevant PowerShell files parsed, the restart
`-WhatIf` check passed, and the operational release diff passed `git diff
--check`. Previously accepted 41 focused tests and 54 protected-artifact
checks were preserved, not repeated. The operational branch was pushed
normally; a verified rollback bundle of `9dcc6af` was retained locally
(SHA-256 `808DF0123A4334241EB866EC62EE9015091A0F633563D7709013FBD9FFEF33AF`).

**Single next executable action:** after the 10 December 07:30 daily refresh
and 07:50:50 supervisor have run normally, inspect one bounded set of their
receipts; if the existing collector authenticates normally, verify fresh
ALSI/ALMI and equity persistence, and inspect PB01 only if a validated shared
snapshot already exists. Do not manually rerun either task or request another
login.

## 9 December 2026, 16:41 SAST — OST launcher timeout and retained research access

The one supervisor invocation remains the only operational collector attempt.
Its collector reached the OST sign-in prompt, then exited at `OST launch` with
`TimeoutError` after the ViewPoint launch link's explicit 2,000 ms Playwright
click timed out. The original sanitized receipt does not retain the pointer
actionability detail, so it does not establish whether the link was
intercepted or unstable. Browser launch and OST navigation completed; broker
authentication, ViewPoint readiness and network health were not verified.

The recovery branch now contains development-only fix
`eca60d71701c496954b726e754ede43e42713fae`: reuse the existing
focus/Enter fallback after the same bounded pointer attempt. The focused
recovery module passed **15 tests** on Python 3.12.2; Python compilation and
`git diff --check` passed. This fix is **not activated operationally**.
Operational code remains `f966eb801edcbcbf4b5b793902ce90b9dcab8af6`;
operational master documentation is at `127c156827fdceeefc1f39365141e4ad7dc88e75`.

At 16:41 SAST the installed supervisor task was `Ready`, last run at 15:53:53
with result `0x00000000`, and next run at 07:50:50 SAST on 10 December. No
collector process or heartbeat was present. A single bounded loopback check
confirmed the dashboard remained `SHADOW` on 5433/trading. Its local learning
projection reported missing research data and unavailable research inputs;
the local Radar and data-freshness routes responded. The projection follows
the active `DATABASE_URL` and does not expose the preserved
55432/trading_local_20261015 history. Those records remain intact. The
smallest correction is a narrowly scoped, explicit read-only reader for the
historical research projection, with operational writes remaining on 5433;
no reader or cross-database writes were added here.

Native ALSI/ALMI collection, operational persistence, chart refresh,
hypothesis consumption, equity recovery, authenticated ViewPoint access, and
PB01 snapshot retrieval remain unverified. The 07:30 equity failure remains
`OST_EXPORTS_EXPIRED`; no collection or email task was changed, and no email
or broker action occurred. See the [targeted recovery result](../../m6/PROJECT_B_M6_TARGETED_SUPERVISOR_RECOVERY_RESULT_2026-12-09.md)
and [M6 operational result](../../m6/PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md).

**Single next executable action:** inspect the next naturally scheduled
supervisor receipt once at/after 07:50:50 SAST on 10 December. Do not manually
restart the collector. If the ViewPoint panel is normally authenticated and
verified, perform one bounded read-only check of fresh ALSI/ALMI persistence
and, only if a validated portfolio snapshot exists, confirm its shared
dashboard/report read.

## 9 December 2026 — Database, dashboard, and supervisor reconciliation

This follow-up supersedes the earlier “single database authority remains
undetermined” and “do not start/restart the collector” statements below. It
does not merge or restore over either PostgreSQL database. The comparison
connections were read-only; no DDL, migration, or direct database write was
performed by this recovery.

### Database ownership and retained records

Both databases have the same 27 public tables, six migrations, and matching
migration checksums. Their cluster identifiers and record lineages differ.
Their shared table inventory is:

`adaptive_evidence`, `adaptive_evidence_contributions`, `audit_log`,
`clustered_events`, `document_analyses`, `documents`, `documents_v2`,
`evidence_records`, `intelligence_snapshots`, `market_narratives`,
`observations`, `outcome_labels`, `paper_accounts`, `paper_record_archives`,
`paper_records`, `postgres_schema_migrations`, `provenance_edges`,
`reliability_outcomes`, `reliability_sources`, `shadow_decisions`,
`source_policies`, `strategy_definitions`, `strategy_record_refs`,
`ticker_selections`, `watchlists`, `worker_jobs`, and `worker_status`.

| Record family | PostgreSQL 5433 / `trading` | PostgreSQL 55432 / `trading_local_20261015` |
|---|---:|---:|
| `paper_records` | 5,237 | 19,061 |
| `market_narratives` | 112 | 174 |
| `paper_accounts` | 10 | 10 |
| `source_policies` | 19 | 19 |
| `audit_log` | 14 | 19 |
| `strategy_definitions` / `strategy_record_refs` | 0 / 0 | 4 / 64 |
| `worker_jobs` / `worker_status` | 0 / 0 | 10 / 12 |
| `reliability_sources` / `reliability_outcomes` | 0 / 0 | 1 / 1 |
| `observations` / `shadow_decisions` / `clustered_events` | 0 / 0 / 0 | 0 / 0 / 0 |

Stored timestamp ranges (ISO timestamps below are UTC; explicit `+02`
timestamps are SAST):

- `paper_records.available_at`: 5433,
  `2026-10-19T08:11:00.122025Z`–`2026-12-09T10:06:56.526748Z`; 55432,
  `2026-10-05T09:07:06.330504Z`–`2026-12-09T10:06:26.883809Z`.
- `market_narratives.generated_at`: 5433,
  `2026-09-18T13:04:15.272248Z`–`2026-12-09T10:37:39.674070Z`; 55432,
  `2026-10-15T12:30:01.750465Z`–`2026-12-03T14:51:32.201457Z`.
- `audit_log.occurred_at`: 5433, 18 Sep 15:48:11–15:48:30 +02; 55432,
  15 Oct 09:22:34–19 Oct 13:21:00 +02.
- `source_policies.created_at`/`updated_at`: 5433,
  `2026-09-18 14:57:32`–`2026-11-10 09:11:34` +02; 55432,
  `2026-10-15 09:22:34`–`2026-10-19 13:21:00` +02. The 55432
  `worker_jobs` and `worker_status` were last updated
  `2026-10-29 10:46:49` +02. Strategy definitions/references have no date
  field suitable for ordering them as “latest”.

Neither PostgreSQL database contains OHLCV rows, backtest results, signal
history, or dedicated position/journal tables. The market-data tables
`observations` and `shadow_decisions` are empty in both. `documents`,
`documents_v2`, `evidence_records`, and `clustered_events` are also empty;
news-like narrative records are the 112/174 `market_narratives` above.
Therefore there is no earliest/latest market-data date in either PostgreSQL
database. The separate retained futures SQLite store remains historical
evidence only (2,545 bars, 130 capture receipts, SHA-256
`49aa73f0a31680aab8383e1fbda7c002c0fd7845aa5fa7ee4698badba4dc2371`).

Record-key comparison found 4,912 shared paper-record keys, 325 keys unique
to 5433 and 14,149 unique to 55432; two shared records differ in content.
All 112 narratives in 5433 and 174 in 55432 are distinct. Four account IDs
overlap; all 19 shared source-policy IDs have different contents. Shared
SENS source/attempt/result records matched; 5433 has 38 SENS bridge receipts,
while the 55432 research lineage has 37 newer Hermes inputs plus its distinct
strategy/worker history.

The evidence supports **per-lane authority, not a single replacement
database**: 5433 is the SHADOW/calendar/SENS-bridge lane; 55432 is the local
RESEARCH/radar history lane. Before this transition the owner-facing dashboard
used the 55432 research configuration. It now uses the documented 5433 SHADOW
configuration. Keep both stores and their unique records. The separate
PostgreSQL 17 service on 5432 remains unclassified because its configured
role was rejected; no further credential attempt was made.

### Runtime and native status

The existing `Trading System Local PC Startup` task now invokes
`scripts/start_dashboard.ps1 -Background -JoinLocalMacroEvents`; its logon
trigger and interactive limited-user context were preserved. The old dashboard
was stopped with one `CTRL_BREAK_EVENT` only after confirming zero connected
clients and that its console group contained only the identified dashboard
parent/child and the temporary control helper. No Edge process was signalled.
The task was started once. At 15:51 SAST, port 5000 `/health` returned 200:
`SHADOW`, `localhost:5433/trading`, revision
`f966eb801edcbcbf4b5b793902ce90b9dcab8af6`, and `live_execution=false`.
The post-change task XML backup is
`%LOCALAPPDATA%\JSE-M6-activation\20261209-1530SAST\dashboard-startup-operational-launcher.xml`
(SHA-256 `54D7525297AE4C009535DF1D98BE84B3E0590DECCF3EDEC40F601646B6BD0B5E`).

The existing `JSE ViewPoint Collector Supervisor` remains a single task under
the interactive limited-user context, using the operational `.venv` and
dedicated Edge profile. Its daily 07:50 SAST boundary, `PT5M` repetition for
`PT10H`, `StartWhenAvailable`, `IgnoreNew`, `PT2M` limit, and battery settings
were preserved. Two installer runs were idempotent and produced the same task
XML SHA-256 `2C3B03EC596D92F654C5E111B45136EA8F69FB303F42DC684B3F8517607D85B8`.
The task was invoked once at 15:53 SAST and returned `0x00000000` because the
supervisor completed its decision. Its receipt was `START_REQUIRED`,
`collector_owner=FREE`, `edge_state=UNRELATED_EDGE_PRESENT`,
`heartbeat=MISSING`, and authentication `UNVERIFIED`; it launched setup PID
once. The collector then exited with code 1, `stage=OST launch`,
`error_type=TimeoutError`, before login or a ViewPoint panel was verified.
There is no collector process, dedicated-profile Edge process, or heartbeat
now. The supervisor policy permits one second start after a 30-minute
cooldown, but the 16:41 SAST task query showed no further run that day; its
next scheduled run is 07:50:50 SAST on 10 December. No manual retry or login
was attempted.

The 07:30 equity task's prior exit code 2 is confirmed as
`OST_EXPORTS_EXPIRED`: source data was last acquired 30 Oct and its five
series ended 29 Oct, so the four-day freshness guard rejected it. No concrete
equity-code defect was found, and the task was not rerun or changed.

PB01 implementation is integrated and the dashboard and 08:00 report read
the same `PortfolioSnapshotStore` file. No validated
`runtime/portfolio/snapshot.json` exists. The previous no-send report preview
rendered the portfolio as unavailable; the 08:00 task remains `Ready`, its
9 Dec run returned 0, and no additional or test email was sent. Native
portfolio collection, fresh ALSI/ALMI observations, automatic chart refresh,
and hypothesis consumption remain unverified. Broker execution remains
manual-only.

The focused supervisor/runtime/local-runtime checks previously passed 36
tests; Project B replay/report-store checks passed 13; protected-artifact
verification passed 54/54. The accepted full suite remains 2,483 passed and
five skipped (before the final installer idempotence correction). The
correction was verified by two real no-op installer runs with identical task
XML; no unchanged full suite was rerun.

Operational master `f966eb801edcbcbf4b5b793902ce90b9dcab8af6` and the
M6 recovery branch `aae16ff0504e7f0534ac666e0b26ba74d3042280` were pushed
normally and their remote references verified. No credentials, account
values, runtime databases, logs, or broker exports were committed.

**Action recorded at the 15:53 checkpoint:** inspect the next naturally
scheduled supervisor receipt after cooldown. The later 16:41 SAST check
established that the next run is 07:50:50 SAST on 10 December; the current
next action is recorded at the top of this checkpoint. Do not trigger another
manual start, request a login, or perform broker actions.

## 9 December 2026 — M6 controlled operational activation

The owner-authorized controlled transition completed on operational `master`.
The active payload is `15155c95cd2ab5983c00aa72da67e104805b48ec`, based on
rollback baseline `a242c24ed34e2691d238e09270cacf2ac0e763a9`; operational
HEAD at activation was documentation follow-up
`c6057e01b1ab0ba300d7d357433836a425664e71`. This checkpoint update is
documentation-only. No GitHub push was made. The development branch was not
merged. The full 51-file code inventory remains
in the [M6 candidate result](../../m6/PROJECT_B_M6_RELEASE_CANDIDATE_RESULT_2026-12-09.md).

**Backups:** the immutable baseline Git bundle, consistent PostgreSQL dump,
nine SQLite online backups and 15 scheduled-task exports were created before
transition and verified. Receipts and hashes are in the
[activation result](../../m6/PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md).
The rollback Git bundle SHA-256 is
`6534302e33054f6be0524d153d3f1f08dfa3b9c9e196412f87ce0ca54fae02d6`.

**Runtime:** the existing dashboard was stopped at the controlled transition
and started once through its existing launcher at 07:03:50 SAST.
`/health` returned 200 with PostgreSQL `AVAILABLE`, mode `SHADOW` and live
execution disabled. PostgreSQL services remained running. The monitor lease
was present with last status `CLOSED`; the morning-report and SENS scheduled
tasks remained `Ready` at their unchanged 08:00 and 08:10 schedules. The
serialized ViewPoint owner/profile and collector were not restarted.

The retained futures store was installed through SQLite's online backup API.
Its SHA-256 is
`49aa73f0a31680aab8383e1fbda7c002c0fd7845aa5fa7ee4698badba4dc2371`;
integrity and foreign-key checks passed and ordered-row parity was exact for
2,545 bars and 130 capture receipts. This is historical evidence only. No
current ALSI/ALMI five-minute collection or live/delayed state was verified.

A fresh headless operational Edge context verified swing/Project B
navigation, historical charts and controls, empty manual-ledger states, and
the 12-row frozen matrix. The cold matrix computation exceeded the initial
wait but later completed; a subsequent request rendered the populated matrix
with the operational store hash. No external requests or page exceptions
occurred. Two expected 403s confirmed the Project B portfolio-reader gate
remains disabled; one expected 404 was an unsaved position detail. No
synthetic positions or trades were created.

No validated native PB01 snapshot was present. A no-send morning-report
preview rendered the portfolio as unavailable without fabricated account
values; delivery state and the last-delivery record were unchanged. No email
was sent. Actual-account sizing and empirical strategy performance remain
unverified; formal M3/M4 acceptance remains open. Manual-only broker
execution remains in force.

**Disposition:** engineering and integrated synthetic verification are
complete; controlled operational activation is complete; native futures and
native portfolio verification are not complete. The [M6 acceptance record](../../m6/M6_ACCEPTANCE.md),
[activation result](../../m6/PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md),
[release procedure](../../m6/PROJECT_B_M6_INTEGRATED_RELEASE_PROCEDURE_2026-12-09.md),
and [milestone disposition](PROJECT_B_MILESTONE_DISPOSITION.md) carry the
detailed evidence and rollback reference.

**Single next executable task:** when the existing authorized collector and
normal market session permit, perform one bounded read-only verification of
fresh ALSI/ALMI five-minute collection and, only if already available, the
validated shared PB01 snapshot. Keep the Project B snapshot-read flag off
until the snapshot is validated. Do not start/restart a collector, request
another login or perform broker actions.

## 9 December 2026 — M6 selective integrated release candidate

Prepared a selective Project B candidate in
`JSE-Trading-Execution-Dash-pb01-release`, based on operational master
`a242c24ed34e2691d238e09270cacf2ac0e763a9`. The operational checkout was
verified clean at that commit and was not modified. The candidate preserves
the baseline PB01/swing application, collector, schedules and PostgreSQL
configuration; it adds Project B dependencies and a direct dashboard link.
The 51-file selective release payload is committed locally as
`15155c95cd2ab5983c00aa72da67e104805b48ec` on
`project-b-m6-release-candidate-20261209`; a separate documentation-only
handoff commit records this final hash. Neither commit is pushed.
Project B's PB01 snapshot reader now fails closed unless the explicit
read-only flag is enabled; a configured override must be an absolute path.

The consolidated isolated headless Edge journey passed against the integrated
`app.py` dashboard. It covered swing-to-terminal and return navigation,
retained ALSI/ALMI historical modes, matrix, worksheet, manual fills/exits,
synthetic PB01 reconciliation, local alerts and persistence across a fresh
application instance. Non-loopback browser requests were blocked. There were
zero page errors, unexpected console/HTTP/request failures or external
requests; five fixture 404s, two isolated no-summary `UNAVAILABLE` 503s, and
15 local request cancellations during explicit navigation/refresh were
classified. The browser context/server stopped and temporary stores were
removed.

The full safe offline suite passed **2,483 tests, five skipped** in 185.652
seconds; protected artifacts passed **54 checked, zero failures**. The
candidate SQLite copy passed `integrity_check` and exact ordered-row parity:
2,545 bars and 130 capture receipts. Its SHA-256 is
`49aa73f0a31680aab8383e1fbda7c002c0fd7845aa5fa7ee4698badba4dc2371`; the
development source remains
`63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.
The private runtime DB is ignored by Git and is not included in the release
commit; its activation handling is in the release procedure.

**Disposition:** implementation and synthetic integrated verification are
complete for this candidate. Native broker/snapshot verification, formal M3/M4
acceptance and operational activation are not complete. No operational
database, service, scheduler, broker session/account, email or order route was
accessed or changed. The morning email schedule is unchanged; the existing
PB01 report records the synthetic no-send preview, not live portfolio proof.

See the [M6 candidate result](../../m6/PROJECT_B_M6_RELEASE_CANDIDATE_RESULT_2026-12-09.md),
[release procedure](../../m6/PROJECT_B_M6_INTEGRATED_RELEASE_PROCEDURE_2026-12-09.md),
[M6 acceptance](../../m6/M6_ACCEPTANCE.md), and
[milestone disposition](PROJECT_B_MILESTONE_DISPOSITION.md).

**Single next executable task:** after separate owner authorization, perform
the controlled operational activation in the release procedure. Keep native
portfolio reading disabled until the existing authorized provider has
produced a validated snapshot; do not start a competing session or collector.

---

## 8 December 2026 — M5 manual workflow complete; M6 prepared

The authorized M5 manual execution-assistance path is implemented in the
isolated Project B terminal: retained observation and hypothesis, signal
rationale, entry conditions, research-only sizing, an informational worksheet,
owner-entered fills, read-only snapshot reconciliation, position monitoring,
manual partial/full exits and a final journal. The worksheet cannot populate
or submit a broker ticket. Owner-entered records are not broker-confirmed;
advisory stops never change broker orders.

Local alerts are deduplicated and distinguish signal, owner-recorded condition
state, threshold-based proximity, research risk limits, stale/unavailable
data and portfolio discrepancies. The terminal does not claim that crossing a
level executed a stop/target. Dated public contract/cost references are
available for the exact retained DEC26 identities only. Current tick terms,
account margin/fees and all-in cost remain unknown, and affected actual-account
calculations remain disabled.

**Verification:** 115 focused Project B, snapshot and email-layout tests
passed; protected artifacts passed **54/54**. The consolidated isolated,
headless Edge journey exercised both retained contracts, worksheet, all three
replay modes, owner-entered fills, synthetic PB01 reconciliation, alerts,
manual closing fills, journal, browser refresh and persistence across a fresh
Flask application/server instance. There were zero page/console errors,
unexpected HTTP errors or unexpected request failures. Five expected fixture
404s and two `ERR_ABORTED` portfolio reads during explicit partial/full-close
refreshes were recorded separately. The temporary server stopped, the synthetic store was
removed, and retained futures-store SHA-256 remained
`63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.
`node --check` and `git diff --check` passed.

**Status:** M5 functional implementation and synthetic verification are
complete for this candidate. Native broker verification and operational
activation are **not** complete; no live account, operational PB01 runtime,
database, service or broker action was accessed. Formal M3/M4 acceptance
remains open because detailed approved criteria and IT01–IT14 allocation were
not recovered. This is not a blocker to the owner's authorized isolated
development.

Changed M5 implementation/evidence includes
`project_b_manual_positions.py`, `project_b_research_risk.py`,
`project_b_specs.py`, `project_b_costs.py`, `project_b_paper.py`,
`project_b_store.py`, `static/js/project-b-terminal.js`,
`templates/project_b_terminal.html`,
`static/css/project-b-terminal.css`, focused Project B tests and
`scripts/check_project_b_frozen_terminal.py`. The
[M5 completion report](PROJECT_B_M5_MANUAL_ASSISTANCE_COMPLETION_RESULT_2026-12-08.md)
records the full scope and evidence. The
[M6 acceptance work package](../../m6/M6_ACCEPTANCE.md) separates synthetic
functional checks from future native checks.

**Single next executable task:** when the existing authorized serialized
collector has already produced a snapshot through the controlled read-only
interface, perform one bounded native comparison of its labelled account,
positions, working orders and section freshness against the terminal. Do not
start/restart the collector, request another login, access operational PB01,
or prepare/change/submit orders. If no such snapshot exists, keep native
verification pending.

## 8 December 2026 — M5 portfolio reconciliation and review assistance

The existing isolated Project B ledger is now connected read-only to the
development-side `PortfolioSnapshotStore`. The terminal compares manual
owner-entered positions with broker-reported positions and working orders,
including exact identity, account/contract/direction, quantity, entry,
protective levels, collection completeness and freshness. Unmatched, ambiguous
and conflicting rows remain distinct. Partial, stale and unavailable
collections do not imply closure or confirm absent protection. No snapshot
fact imports into or overwrites the owner ledger.

Broker-only positions and actionable reconciliation discrepancies appear in
the local alert panel. Alert identities are deduplicated and scoped to their
position. The terminal allows an owner-entered append-only review receipt; it
acknowledges a discrepancy without resolving it or changing either broker or
owner facts. The receipt follows the broker position identity if a later
manual record is matched. No external notification is sent.

The terminal shows broker-reported price/P&L only with the snapshot's
retrieval/freshness context. Contract terms and actual-account risk are not
inferred from research assumptions. Existing manual fills, partial/full
closes, journal, advisory stops and risk scenarios remain intact. One test
found and fixed the broker-only alert's missing position identity and the
review form's missing submit handler; neither defect changed broker data.

**Verification:** 36 focused `unittest` cases passed across manual positions,
Project B API and research-risk tests. The isolated headless Edge journey
covered synthetic snapshot matching, working orders and broker values,
partial-quantity reconciliation, confirmed-empty handling, a broker-only
alert, review receipt, and subsequent identity match; it also reran the
signal-to-position lifecycle. Browser page errors, unexpected console errors,
request failures and unexpected HTTP errors: **0**. Two 404s were expected:
the initial unsaved synthetic position and a legacy-recovery instrument with
no eligible bars. Protected artifacts: **54/54**. The retained futures-store
SHA-256 remained
`63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.
Temporary server, browser context and stores were closed or removed. No
operational PB01 runtime, database, broker session, account or order was used.

**M5 status: PARTIAL.** Implementation and synthetic verification of the
owner-entered and snapshot-reconciliation workflows are complete for this
package. Native broker verification and operational activation are not
complete. Authenticated current prices, verified current contract terms,
complete costs and actual-account risk calculations remain unavailable.
Formal M3/M4 acceptance remains open because the original detailed criteria
and IT01–IT14 allocation were not recovered. Retained native ALSI/ALMI data
remain accepted for isolated development; no further acceptance exercise is
required.

Changed files: `project_b_manual_positions.py`, `project_b_store.py`,
`project_b_paper.py`, `templates/project_b_terminal.html`,
`static/js/project-b-terminal.js`, `static/css/project-b-terminal.css`,
`test_project_b_manual_positions.py`, `scripts/check_project_b_frozen_terminal.py`,
`docs/m5/M5_EXECUTION.md`, `docs/project_b/recovery/PROJECT_B_MILESTONE_DISPOSITION.md`,
this checkpoint and
`PROJECT_B_M5_PORTFOLIO_RECONCILIATION_RESULT_2026-12-08.md`.

**Single next executable task:** when the existing authorized serialized
collector has already produced a development-side portfolio snapshot, perform
one bounded read-only comparison of its labelled positions/orders and section
freshness against the rendered reconciliation. Do not request another login,
start or restart a collector, alter operational PB01, or submit/change orders.
If no such snapshot is available, retain native verification as pending and
continue independently authorized M5 development.

## 8 December 2026 — M5 manual fill reconciliation and position management

The existing isolated Project B store now has a separate append-only
owner-entered ledger for exact ALSI/ALMI contract entries, partial/full closing
fills, advisory trailing-stop updates and saved research-risk scenarios.
Position and fill identifiers are stable UUIDs/content identities; duplicate
submissions are idempotent and conflicting fill references fail without
overwriting records. Records remain explicitly `OWNER_ENTERED` and
`NOT_INDEPENDENTLY_VERIFIED`. They are separate from synthetic replay
positions and are never imported from a broker.

The existing research-assumption model compares intended and actual fill
risk, entry slippage, stop distance, modeled exposure, estimated margin,
round-trip cost and remaining manually configured daily risk. All contract
terms remain labelled unverified research assumptions, not account sizing.
Known closing fills produce gross realised P&L estimates; net P&L is withheld
unless actual costs are present for every fill. Advisory stop events are
append-only and never change a broker order. A closed position produces a
final owner-entered journal summary.

The terminal shows the latest retained close for the exact contract with its
source event/retrieval timestamps and explicit stale/non-live status. Stop and
target distances, when available, are labelled as stale historical references.
No current/unrealised P&L is calculated because no authenticated current-price
source is connected. Missing price and contract terms remain visible.

This earlier package implemented the comparison helper before its integration
with `PortfolioSnapshotStore`. It is superseded by the reconciliation update
above. The separate [manual fill result](PROJECT_B_M5_MANUAL_FILL_RECONCILIATION_RESULT_2026-12-08.md)
records its original evidence.

## 8 December 2026 — frozen comparison and M5 risk-scenario slice

The existing terminal now has a read-only frozen-hypothesis comparison for
ALSI and ALMI. It provides four base hypotheses per exact contract, the
exact-time ALSI-confirmation variants, distinct signal/neutral/unavailable
counts, coverage and rejection reasons across all three replay modes. The
browser receives summary-only responses. A selected row retrieves a bounded
decision detail with cutoff, observation IDs, revision status and acquisition
clocks; numeric signal values remain redacted. Cached evidence is used only
when its saved SHA-256 matches the current isolated futures store; otherwise
the existing read-only evaluator is called.

The independently authorized M5 slice adds an explicitly labelled research
contract-assumption model. It calculates whole contracts using a tick-rounded
stop, position-risk budget, manually entered remaining daily risk, round-trip
cost/slippage assumptions and available scenario capital versus assumed
margin. It has no broker-term defaults, does not connect to an account or
journal, and cannot create or prepare an order. The isolated browser test
returned five contracts from invented test-only values; this is a software
calculation check, not an actual-account size or trading result.

**M3/M4 disposition:** detailed approved M3/M4 acceptance criteria and an
IT01–IT14 allocation remain unrecovered, so formal milestone acceptance cannot
be asserted or reconstructed from the provisional planning seed. This does
not block owner-authorized offline engineering. The 5 December owner directive
accepts retained native ALSI/ALMI captures for isolated development and
supersedes repeat login/export/CSV acceptance requests. It does not establish
provider publication time, live status, current contract terms, complete
account costs, profitability or point-in-time market availability.

**Verification:** 15 focused tests passed; the fresh headless Edge journey
rendered all three comparison modes, ALSI and ALMI hypotheses, bounded
provenance, the unavailable risk state and an explicitly labelled calculator
scenario. Existing synthetic signal/entry/monitoring/exit/review/report
behavior also passed. There were no unexpected browser, console, network or
HTTP errors; two expected 404s were the initial absent synthetic position and
the retained ALMI legacy-recovery selection with no eligible bars. The
temporary browser context, server and synthetic SQLite store were closed or
removed. Protected artifacts: **54/54**. Python and JavaScript syntax checks
and `git diff --check` passed. The retained futures-store SHA-256 remained
`63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.
No operational store, broker session, account or PB01 code path was changed.

Changed code: `project_b_paper.py`, `project_b_research_risk.py`,
`templates/project_b_terminal.html`, `static/js/project-b-terminal.js`,
`static/css/project-b-terminal.css`, `test_project_b_paper.py`,
`test_project_b_research_risk.py` and
`scripts/check_project_b_frozen_terminal.py`. M4/M5 records and the concise
[matrix and risk result](PROJECT_B_M4_MATRIX_M5_RISK_RESULT_2026-12-08.md)
were updated.

The next-action recommendation recorded here was superseded by the M5 manual
fill implementation above. M3/M4 formal acceptance remains open for the
reasons above. PB01 native portfolio verification remains an independent
operational task.

## 8 December 2026 — frozen-hypothesis evaluation and synthetic lifecycle

The read-only M4 evaluator processed the accepted retained contracts separately:
304 ALSI and 81 ALMI decisions across `LATEST_RETAINED`,
`ACQUISITION_AS_OF` and `LEGACY_RECOVERY_AS_OF`, using all four frozen
hypotheses. Latest-retained ALSI diagnostics produced 3 opening-range longs,
1 opening-range short, 36 impulse longs and 43 impulse shorts; VWAP remained
unavailable. No ALMI directional signal or exact-time ALSI-confirmation
signal was produced. Acquisition-aware and legacy-recovery decisions had no
eligible current candles at their original decision times.

The saved detail contains 5,592 evaluation rows, 36 summaries and 2,043
provenance entries. Available older context IDs/clocks are retained separately
from inputs actually evaluated. Persisted evidence redacts numeric market and
indicator values. The native source-store SHA-256 remained
`63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.

The fresh headless Edge check passed native historical mode/display and the
synthetic-only signal → next-bar-close entry → stop/target exit → review →
report lifecycle. Risk sizing remained unavailable without terms. No
unexpected browser errors or HTTP failures occurred; two expected 404s were
the initial absent synthetic position and an ALMI no-eligible-observation
selection. The temporary server/store were stopped/removed. Focused tests:
**59 passed**; protected artifacts **54/54**; syntax and `git diff --check`
passed. No native broker, order, operational database or process was touched.

Full matrix, rejection reasons, changed files and limits:
[M4 frozen-hypothesis result](PROJECT_B_M4_FROZEN_HYPOTHESIS_EVALUATION_2026-12-08.md);
[decision-level evidence](PROJECT_B_M4_FROZEN_HYPOTHESIS_EVALUATION_2026-12-08.json.gz).

M4 remains active, not complete: approved M4 acceptance criteria were not
recovered and M3 foundation acceptance remains open. Statistical and
point-in-time performance claims remain unsupported.

**Single next Project B executable action:** expose the verified frozen matrix
in the existing terminal via a read-only comparison view with replay mode,
cutoff and provenance, preserving manual-only broker actions. PB01 native
portfolio verification remains an independent pending operational item.

## 8 December 2026 — M4 revision-aware retained timeline

Implemented the read-only, deterministic historical timeline over all 130
accepted ALSI/ALMI captures. It preserves source/capture identity, exact
contract, candle timestamps, OHLCV version hashes, receipt clocks, effective
eligibility basis and provenance. The API and terminal support `LATEST_RETAINED`,
`ACQUISITION_AS_OF` and explicitly limited `LEGACY_RECOVERY_AS_OF` modes.
Acquisition-aware selection requires a cutoff and excludes later or incomplete
observations; same-time conflicting versions are reported, not selected.
Identical numeric observations retain all distinct capture provenance.

Latest retained coverage is 304 ALSI and 81 ALMI candles, with zero unresolved
equal-clock conflicts. At `2026-12-08T12:16:00Z`, acquisition-as-of selection
returns 151 ALSI and 81 ALMI candles; the separate legacy-recovery-only view
returns 153 ALSI and no ALMI candles. The API returned HTTP 200 for both latest
selections. Chart and hypothesis inputs share the same selected 5-minute
series; no future event or capture clock enters an as-of selection.

Revision-count reconciliation: the prior 154 timestamp count reflects
different serialized OHLCV text. Decimal-normalized evidence contains 87
distinct numeric revisions (81 ALSI, six ALMI); 67 of the previous text
differences were formatting-only. The original source rows remain untouched.
Focused tests: 68 passed; protected artifacts: 54/54. Python compilation,
JavaScript syntax and `git diff --check` passed. The isolated futures-store
SHA-256 remained
`63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.
Changed files: `project_b_revision_timeline.py`, `project_b_futures_store.py`,
`project_b_paper.py`, `intraday_data.py`,
`static/js/project-b-terminal.js` and
`test_project_b_revision_timeline.py`; the M4 record and retained-replay
summary were updated. Provider publication/live status, unresolved gaps,
volume semantics, licensing, contract terms and complete costs remain unknown.
No operational process, store or broker state was changed.

Full findings, version-selection examples, changed files and limitations:
[M4 revision-aware timeline result](PROJECT_B_M4_REVISION_AWARE_TIMELINE_RESULT_2026-12-08.md).

**Next Project B executable action:** run the broader frozen-hypothesis replay
against this verified timeline, preserving acquisition cutoffs and unresolved
gaps without tuning or profitability claims. PB01 native portfolio
verification remains a separate pending operational item.

## 8 December 2026 — M4 retained native futures replay

The bounded replay used the accepted retained ALSI/ALMI captures and the
isolated Project B SQLite store only. All 130 stored captures (91 ALSI, 39
ALMI; 2,545 capture-row observations) reparsed under the corrected clock rule;
raw identities and normalized bars matched for all 130. The store contains
304 unique eligible ALSI intervals across four sessions and 81 unique eligible
ALMI intervals across three sessions. These distinct counts exclude repeated
snapshots; 228 timestamps repeat across captures. The previous report counted
154 differences in serialized OHLCV text (104 ALSI, 50 ALMI); numeric
normalization identifies 87 true value revisions (81 ALSI, six ALMI), with 67
formatting-only differences. The original rows and all capture versions remain
retained.

The pinned ALSI capture has 153/154 eligible rows and no within-session gap;
its sole excluded row is after the regular session. The pinned ALMI capture
has 11/13 eligible rows, two after-session rows, and four same-session gaps
covering eight absent five-minute slots. Across unique stored intervals,
within-session gaps remain visible (50 absent slots over two ALSI gap
boundaries; 91 over 33 ALMI boundaries). These may reflect sparse
contract-specific trading or incomplete exports; the retained evidence cannot
distinguish them, so no bars were filled or rows silently suppressed.

OHLC consistency, ascending timestamps, per-capture duplicate rejection,
volume-field parsing and contract attribution passed. No incomplete-at-capture
rows were found. Nine unique intervals have at least one out-of-session source
observation (five ALSI, four ALMI); five ALSI and four ALMI intervals have a
zero-volume version. Volume semantics remain unverified. Of the 130 receipts,
129 select download completion and one legacy ALSI receipt selects audit
recovery; no retained receipt requires acquisition-time fallback. The
acquisition fallback and malformed-priority-clock failure were additionally
exercised in-memory without changing any source file.

Frozen hypothesis evaluations were diagnostic only. On the pinned ALSI
archive, opening-range breakout produced two long signals from 50 available
evaluations; impulse-long produced 25 long and impulse-short 24 short signals
from 122 available evaluations each. VWAP was unavailable because source VWAP
is absent/unverified. All 11 pinned ALMI bars were unavailable for evaluation
(incomplete session prefix or impulse warm-up); no ALMI signal was produced.
The current API's latest capture is only 14 eligible bars per contract, so all
four hypotheses are unavailable there (session-prefix or warm-up); no signal
was produced. None of these counts is a trade, fill, performance result or
profitability claim. No source-publication clock exists to prove historical
point-in-time availability.

The read-only API returned HTTP 200 for both latest contracts. Its 5-minute
bar payload and chart bars matched parser timestamps/OHLCV exactly; hypothesis
input IDs were present in those bars and did not exceed the decision time.
The API now exposes the selected capture cutoff and clock basis. Existing
persisted source-metadata JSON predates this field for all 130 captures, but
reparsing each raw receipt and checking all normalized rows matched; no
backfill or database write was made. Runtime store SHA-256 stayed
`63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.

**Validation:** 50 focused replay, collector-integration and export-coordinator
tests passed; 54 protected artifacts passed with zero failures; Python
compilation, JavaScript syntax and `git diff --check` passed. No operational
database, process, broker session, order path, PB01 release or retained source
file was changed.

Full findings and limitations: [M4 retained replay result](PROJECT_B_M4_RETAINED_REPLAY_RESULT_2026-12-08.md).

The next action from this replay was the revision-aware timeline; it is now
complete. See the [timeline result](PROJECT_B_M4_REVISION_AWARE_TIMELINE_RESULT_2026-12-08.md)
and current next action above.

**Historical-entry note:** this current action supersedes older dated Project B
“next” items below, including historical requests for another login, export or
CSV. Those requests are not prerequisites and must not be repeated. The
separate PB01 native-verification action remains pending as documented below.

## 8 December 2026 — capture-clock eligibility correction

The replay importer now bounds completed-bar eligibility by the recorded
`download_completed_at_utc`, falling back to `acquired_at_utc` and only then to
the labelled audit-recovery clock for legacy receipts. A malformed or
timezone-naive preferred clock fails closed. The selected cutoff and clock
basis are included in replay metadata and persisted source metadata.

The new regression reproduces a late-recovered capture whose final bar was
not complete at download; that bar is excluded from replay and storage. Legacy
receipts retain their prior recovery-time behavior, now explicitly identified.
The isolated SQLite futures store was read-only during this work and remains
2,379,776 bytes, SHA-256
`63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.
Earlier read-only retained-store analysis found no currently persisted rows
inside the interval between download completion and later audit recovery.

**Validation:** 48 focused replay, collector-integration and export-coordinator
tests passed; 54 protected artifacts passed with zero failures; Python
compilation and `git diff --check` passed. No operational process, broker
session, source file or database was changed. No empirical performance claim
was made. PB01 native portfolio verification remains independently pending as
documented below.

Details and the next action: [capture-clock result](PROJECT_B_CAPTURE_CLOCK_ELIGIBILITY_RESULT_2026-12-08.md).

The next action in this section was completed in the [M4 retained replay
result](PROJECT_B_M4_RETAINED_REPLAY_RESULT_2026-12-08.md).

## 8 December 2026 — PB01 controlled release and native-authentication blocker

The tested PB01 candidate is released locally on operational `master` at
`a242c24ed34e2691d238e09270cacf2ac0e763a9`, parent
`b8bb2950f5ec9eca1df325b9d5b19f56ccf2b8ca`. Pre-release tag
`pb01-pre-release-2026-12-08-1705` points to the parent. The 17:05 SAST
backup/preflight and release are complete; the release is unpushed. Exact
15-file inventory, hashes, backups, and rollback notes are in the
[PB01 result report](../../email_report/PB01_PORTFOLIO_INTEGRATION_RESULT_2026-12-08.md).

**Implementation:** complete and released locally.
**Synthetic browser verification:** complete.
**Native broker verification:** incomplete. The retained dedicated profile
reached normal OST sign-in. No credentials were entered, no actual account
fields were read, and no portfolio snapshot exists.
**Operational portfolio activation:** incomplete. The dashboard service and
monitor were restored, but the PB01 collector is not authenticated/running.
The dashboard health endpoint is HTTP 200; mail status and the scheduled
08:00 task are Ready. The monitor reports an active worker and
`START_OST_SETUP` collection status. The 07:58 priority is implemented but
not confirmed operational.

A no-send preview was generated successfully and states “Portfolio snapshot
unavailable. No balance or position is assumed.” No delivery marker was
created; no email was sent. The existing email schedule, database, monitor,
equity/futures collection and manual-only broker boundary remain intact. No
order operation occurred. The unknown `contracts`-shaped queue request remains
untouched.

Candidate evidence: released commit validation **2,378 passed, five skipped;
41 focused tests; 54 protected checks**. Accepted development evidence:
**2,444 passed, five skipped; 24 focused tests; 54 protected checks**. No
unchanged suite was repeated for this status update.

**Single next executable action:** when the existing dedicated browser
profile is already normally authenticated to ViewPoint, perform one bounded
read-only collection through the single operational owner, compare the values
with labelled broker fields, persist the first snapshot, and verify dashboard
and no-send email from that snapshot. Do not request another login, launch a
competing browser, or perform broker actions.

## Historical 8 December 2026 — PB01 development candidate verification

The PB01 implementation is complete in the isolated `email-report-phase2`
checkout at base `68c9f0aa6b5e2ee56642e86b625a457b08a4dd67`. It uses one
validated persistent snapshot for the authenticated dashboard and 08:00
email; the collector selects the Portfolio worksheet through the serialized
owner, validates account identity, reads labelled balances and headed position
/ working-order tables, restores the prior worksheet, and persists atomically.
Startup and five-minute refresh, 07:58 SAST email priority, explicit completeness
and failure-tolerant report rendering are covered. The email schedule was not
changed.

**Implementation:** complete in the development candidate.
**Synthetic browser verification:** complete. Isolated headless Playwright/Edge
covered fresh, stale, unavailable, partial account, confirmed-empty and
uncollected positions, working orders/protective stops, collector panel
selection/restoration and persistence. Browser console, page, request and HTTP
error checks were empty; the test server, browser context and process were
closed.
**Native broker verification:** incomplete. The operational owner heartbeat
was current and its Edge profile existed, but its request protocol accepts
only equity/futures; no portfolio request was sent and no native account data
was read. Authentication and actual ViewPoint DOM compatibility remain
unverified. Neither checkout had a portfolio snapshot.
**Operational activation:** incomplete. No operational process, profile,
session, email or broker action was changed.

The synthetic no-send preview is stored at
`runtime/daily-report/pb01-synthetic-no-send-preview-2026-12-08.html` and `.txt`;
both explicitly say not live. Final offline suite: **2,444 passed, five
skipped**; focused portfolio/browser/email tests: **24 passed**; protected
artifacts: **54 checked, zero failures**. Python compile, JS syntax and
`git diff --check` passed. The earlier 2,437/5 full-suite run and 76-test
post-renderer run are retained as historical evidence. No email was sent and
no order was submitted, cancelled or amended.

The operational coordinator does not support portfolio requests, so do not
enqueue against it, launch a competing browser, or restart it silently. The
safe activation procedure preserves the existing operational Edge profile,
waits for an approved idle transition, gracefully stops the single current
owner, and restarts the selectively updated owner from the operational
checkout using its existing interpreter/profile. Full evidence and the exact
command are in the [PB01 result report](../../email_report/PB01_PORTFOLIO_INTEGRATION_RESULT_2026-12-08.md).

**Single next executable action:** after an approved idle transition, perform
that controlled single-owner activation, then capture one bounded read-only
native portfolio observation and verify the shared snapshot against labelled
broker values. Until then, do not call the integration operational.

The binding owner directive is [Issue #1](https://github.com/201590022033/JSE-Trading-Execution-Dash/issues/1): no further owner-assisted login, CSV, recapture, screenshot or historical acceptance exercise. The [implementation result](PROJECT_B_IMPLEMENTATION_RESULT_2026-12-05.md) is the current source of truth; older sections below are historical snapshots.

The isolated terminal is running at `http://127.0.0.1:5001/project-b` with its browser-free futures ingestion watcher. Accepted ALMI and ALSI native captures are in isolated SQLite and reach the API and visible historical chart. Final focused tests: 79 passed. The full offline run executed 2,420 tests with five skips and zero failures before the last narrow edits; protected artifacts: 54 checked, zero failures. A live browser journey on the running isolated server passed for both contracts, ALMI OHLCV tooltip, Fibonacci, illustrative whole-contract risk, stale label and disabled execution.

The authenticated operational collector and dashboard were not restarted or changed by this work. The collector heartbeat and dashboard health were current at the last read-only check. The development search recovery and equity restoration code is not yet loaded by the operational collector. Native live/delayed status, consecutive open-market futures bars, post-integration equity export performance and account-specific trading terms remain unproven. No manual CSV or repeated login is a prerequisite for continued software work. Broker orders and Project A remain outside scope.

**Next executable task:** prepare a hash-recorded, file-level selective promotion comparison for the development collector, coordinator, parser, store and target manifest against the running operational version, without installing or restarting anything. Preserve the existing operational equity repairs. The later authorized/natural collector update should load this patch into the same browser owner; ordinary market-session observation can then record automatic equity/futures continuity. See the [result report](PROJECT_B_IMPLEMENTATION_RESULT_2026-12-05.md#recommended-next-executable-action). No further owner-assisted data exercise is required.

## 5 December 2026, 16:41 SAST — data acceptance audit

The detailed [implementation audit and completion plan](PROJECT_B_M3_DATA_ACCEPTANCE_AUDIT_AND_COMPLETION_PLAN_2026-12-05.md) verifies the corrected four-file packet against current development source and operational snapshots. The isolated correction remains uninstalled. The operational dashboard returned HTTP 200, collector heartbeat was 0.3 seconds old, and the closed-market five-minute monitor had no error; none proves futures coexistence. **Next independent task:** record browser download-event/completion clocks separately in the isolated collector, add focused failure/clock tests, and refresh the review packet. The later controlled switchover for authenticated equity/futures/monitor proof requires operational authorization. M3 stays open; no separate written export permission gate, Project A work, or new milestone.

## 5 December 2026 — owner correction to M3 futures export

The owner withdrew the separately written futures export/storage permission requirement. The isolated collector no longer checks `automated_storage_permission` or `permission_evidence_ref`; both old status and instructions are superseded wherever they occur below. The observed ALMI chart code may now be exported through the single owner for isolated raw-source review; ingestion still needs its own verified expiry and CSV semantics. **110 relevant tests and 54 protected checks passed.** The corrected four-file/config packet is review-only; the running operational collector has not loaded this repair. Current implementation and M3 disposition: [PROJECT_B_M3_EXPORT_GATE_CORRECTION_2026-12-05.md](PROJECT_B_M3_EXPORT_GATE_CORRECTION_2026-12-05.md). **Next:** review the corrected packet against current operational files, then execute the controlled open-market continuity canary under existing deployment authorization. Project A untouched; M3 remains open.

## 5 December 2026, 16:14 SAST — additional M3 acceptance

The owner added collector restart recovery, dynamic chart discovery, before/after equity performance, contract rollover isolation and independent source/acquisition/ingestion clocks to existing M3 acceptance. Isolated opt-in chart rediscovery and explicit contract-scoped store reads are implemented; 109 relevant tests and 54 protected checks passed. The operational heartbeat and closed-market monitor were healthy at about 16:09 SAST; no restart or futures integration ran. The historical GFI equity canary took 7.3 seconds, but there is no post-futures performance comparison. Permission, real DOM discovery, live/delayed status, ALMI CSV/expiry and open-market continuity remain unverified, so M3 stays open and futures automation disabled. The refreshed four-file packet is review only. Evidence and exact next action: [PROJECT_B_M3_ADDITIONAL_ACCEPTANCE_2026-12-05.md](PROJECT_B_M3_ADDITIONAL_ACCEPTANCE_2026-12-05.md). Project A was untouched.

## 5 December 2026, 07:37 SAST — independent weekend M3 work

Consolidated owner feedback, exact four-file patch hashes and the copyable Monday prompt: [PROJECT_B_FEEDBACK_PATCH_AND_CONTINUATION_2026-12-05.md](PROJECT_B_FEEDBACK_PATCH_AND_CONTINUATION_2026-12-05.md).

Historical ALSI raw CSV → normalized bars → isolated SQLite → API → visible tooltip and eligible hypothesis input was reverified. The final isolated Playwright journey matched O/H/L/C/V 101522/101552/101488/101501/48, rendered RSI/Fibonacci, blocked mismatched contract and unknown data state, recovered on a valid source, and made no non-GET request or page error. The isolated parser/store/API/collector now use an explicit reviewed-contract registry (ALSI only); off-grid, weekend, missing, incomplete, stale-receipt, duplicate-conflict and revised-bar behavior is covered. A startup packet race was repaired. **104 focused tests passed; 54 protected artifacts passed.** Operational source and processes remained unchanged; the temporary development server was stopped. The four-file collector review packet is prepared but not installed. ALMI native CSV/expiry, data-use permission, live/delayed status and open-market continuity remain external. M3 formal acceptance stays open. Full evidence, files, rollback and Monday steps: [PROJECT_B_M3_WEEKEND_COMPLETION_2026-12-05.md](PROJECT_B_M3_WEEKEND_COMPLETION_2026-12-05.md).

## 4 December evening continuation: one-browser export coordinator

**19:44 SAST narrow follow-up:** `application/strategy_radar/viewpoint_collector.py` now resolves the unique ViewPoint page before switching to the pinned worksheet, so an active portfolio/non-chart worksheet no longer prevents reaching a configured chart. Multiple ViewPoint pages fail closed. A locally intercepted headless Edge Playwright fixture exercised portfolio-to-ALMI tab activation; it is not authenticated ViewPoint evidence. The futures path now requires an explicit absolute isolated SQLite store path before downloading and saves raw captures beside that store, preventing the old checkout-relative default. Startup reuses one restored ViewPoint tab with worksheet tabs without navigating to OST. Focused suite: **39 passed**; Python compilation and `git diff --check` passed; protected artifacts: **54 checked, zero failures**. A read-only operational-interpreter compatibility probe ingested the retained ALSI file to a temporary SQLite store: 154 source rows, 153 eligible. Production Edge uses a private Playwright debugging pipe without an exposed CDP port, so a separate Playwright process cannot validate the development locator within its running owner. The production collector and source were unchanged; its heartbeat updated at 19:43 SAST. Live proof therefore needs a separately authorized controlled single-owner canary/switchover before full promotion. See [feedback and next actions](PROJECT_B_FEEDBACK_AND_NEXT_TODO_2026-12-04.md) and [canary packet](PROJECT_B_SINGLE_OWNER_CANARY_PREP_2026-12-04.md).

Next-session handoff: [PROJECT_B_COORDINATOR_CONTINUATION.md](PROJECT_B_COORDINATOR_CONTINUATION.md). Concise owner feedback and prioritized actions: [PROJECT_B_FEEDBACK_AND_NEXT_TODO_2026-12-04.md](PROJECT_B_FEEDBACK_AND_NEXT_TODO_2026-12-04.md). The current sanitized ViewPoint target evidence is [VIEWPOINT_TARGET_OBSERVATION_2026-12-04.md](VIEWPOINT_TARGET_OBSERVATION_2026-12-04.md).

The isolated collector now has a fair equity/futures request queue, an OS export lock, fail-closed worksheet/widget pinning, GUID download attribution, receipted ALSI ingestion and incomplete-bar exclusion. Production collector repairs were reconciled into the development file before modification. Focused offline tests: **36 passed** after the target correction, role/ID fallback and scoped-modal handling; broad offline suite: 2,390 passed and five skipped (started before the final narrow edits, which the focused rerun covered); protected artifacts: 54 checked, zero failures. The retained ALSI SHA-256 was rechecked. A later owner-assisted read-only accessibility inspection found `COLLECTOR` / `Chart_48` as the five-minute equity target, `ALMI` / `Chart_67` showing five-minute `ALSIMN-DEC26.EDM`, and `SHARES` / `Chart_46` as a separate thirty-minute analysis chart. The isolated coordinator now expects `COLLECTOR` for equity, correcting the earlier `SHARES` assumption, and offers a fail-closed role/ID locator. Browser input still returns Windows access denied; live Playwright locator proof, ALMI CSV/expiry, data-use permission, live/delay state and alternating open-market exports remain unverified. The operational collector heartbeat and processes were present at 19:20 SAST; the running process is unchanged and does not yet run the coordinator. See [coordinator evidence and selective promotion plan](PROJECT_B_EXPORT_COORDINATOR_2026-12-04.md). Next: verify the locator and permission, create the isolated target manifest, perform one-owner alternating market-session exports, then seek separate selective-promotion authorization.

## 4 December continuation: shared Top 40 universe

See `docs/changes/2026-12-04-top40-universe.md`. Policy is wired into both worktrees;
Project B files and native ALSI persistence remain intact. The next acquisition
repair is named worksheet/widget ownership and serialized exports. Automatic
ALMI and live futures collection remain unverified. No full Project B promotion.

# Project B recovery checkpoint

**5 December 2026, ~07:16 SAST weekend continuation:** The collector-owned signed-in ViewPoint session showed `ALMI/Chart_15`, five-minute `ALSIMN-DEC26.EDM`. Its Table View exposed OHLCV (for example 4 December 17:25 SAST 101800/101800/101599/101798, volume 13). The owner restored `COLLECTOR`; `Chart_14` five-minute GFI was independently read back. No futures CSV/export, permission, expiry or live/delayed status was established. The inactive development review manifest records the current profile IDs with permission false; the operational futures manifest remains disabled and its `Chart_67` ID is stale. Development-only early permission/store preflight now rejects a store path inside the operational equity collector folder. After the final regression edit, 57 focused `unittest` tests passed, 54 protected artifacts passed, and targeted diff check passed. Dashboard HTTP 200 and collector/monitor processes remained present at 07:15. Exact evidence, rollback and Monday action: [PROJECT_B_WEEKEND_NATIVE_VALIDATION_2026-12-05.md](PROJECT_B_WEEKEND_NATIVE_VALIDATION_2026-12-05.md). Do not send futures requests to the still-running operational collector or infer automated data-use rights from chart visibility.

**5 December 2026, 06:55 SAST canary update:** The owner completed normal sign-in in the collector-owned Edge profile. Read-only screenshot and accessibility inspection confirmed `COLLECTOR` selected with the five-minute `GFI.JSE` chart at `Chart_14`; the previous `Chart_48` observation was from a different profile. The operational runtime target manifest was backed up and corrected to `Chart_14`, with futures permission still false. A bounded single-owner historical GFI request then returned `CHECKED` / `IMPORTED` in 7.3 seconds: raw CSV SHA-256 `5f932ccfc70ad1aced408bee218fc317645ccc85f20a9f8b1dc334c4b682fd0a`, 9,128 bytes and 103 linked SQLite rows. Acquisition/receipt was 06:53:46.095837 SAST; latest eligible source bar end was 4 December 16:50 SAST. Collector heartbeat, monitor lease/status (`CLOSED` on Saturday) and dashboard HTTP 200 were verified after the request. No futures request, broker order or live-execution change. The exact operational canary, backup and remaining open-market/permission boundaries are in [the execution record](PROJECT_B_CANARY_EXECUTION_2026-12-05.md). The 06:35 waiting-session status below is historical.

**06:57 SAST isolated safety follow-up:** Futures requests now check the permission reference and absolute isolated store path before any worksheet activation in the development collector. A new test verifies denied requests never call the chart resolver. The development focused suite passed 41 tests; compilation and targeted diff check passed. The running operational process has not loaded this change, so futures requests remain disabled there. Next: confirm account/platform retention rights and the ALMI widget in this collector-owned profile, then run the controlled futures canary and open-market alternating proof without changing the working equity path.

**5 December 06:35 SAST canary state:** The owner authorized a controlled operational collector canary. Four reviewed collector dependencies are staged in the operational checkout with an original-file rollback copy; the runtime target manifest pins observed worksheets but keeps futures retention disabled. The old collector stopped cleanly, dashboard and monitor remained up, and offline focused checks passed. The candidate's retained-profile attempt did not find an authenticated worksheet. Read-only UI inspection found ViewPoint Online in a separate Edge profile while the collector-owned window is at OST Login. The candidate is waiting for the owner's single-owner session switch; no heartbeat, live export, futures CSV or automatic collection proof exists yet. See [canary execution checkpoint](PROJECT_B_CANARY_EXECUTION_2026-12-05.md). The historical notes below precede this authorized canary.

**Updated:** 4 December 2026, 12:46 SAST
**Worktree:** isolated development checkout, branch `email-report-phase2`, HEAD `40c3dc2ec2572f079cc1d8b6e69d11ce1c52a966`.
**Current package:** MTN equity CSV revisions reconciled; the retained ALSI 1-minute sample now loads as a read-only historical chart with verified 1mâ†’5m OHLCV aggregation and API-to-visible-chart equality. R3.2/R3.3/R4 illustrative risk/R6 synthetic in-app notices remain isolated; native ViewPoint futures access and execution terms remain unverified.

## Completed

- Read the seven 4 December Project B audit reports, AGENTS.md, email-report CONTEXT/PLAN, and targeted M3â€“M6 records.
- Verified the development worktree identity and existing dirty paths; preserved them. Operational master remains at `7d1cbd046306e2bb1073a3841f96bb9ca120880e` with its existing six edits.
- Reused recorded OST exports and verified their stored hashes/receipt metadata; they are 60-row daily history files, not intraday bars.
- Earlier browser evidence captured a ViewPoint 5-minute MTN chart. In the latest `@oai/sky` read-only tree, the current chart was GPL.JSE, consistent with the owner's warning that another process reuses the chart. Input to add a separate widget was denied by Windows; no chart was changed and no screenshot was used as market-price evidence. The chart observations are separate snapshots, not a claim that either is currently selected.
- Reconciled the current read-only operational SQLite records with the existing CSV parser: 25 merged MTN bars, 24 five-minute gaps from 09:00â€“11:00 SAST, 170 retained row records across rolling imports, raw cents normalized to rand, and the newest still-forming bar correctly marked provisional. See `PROJECT_B_FUTURES_DATA_EVIDENCE.md` for source hash, clocks, and limits. The focused 13-test CSV integration suite passed.
- Replayed an untouched 12 November MTN CSV against its retained rows and exact five-minute API bars. Its eight UTC `Date` rows are five minutes apart; raw cents-to-rand conversion and volume units are correct. Two bars differ numerically from the current API because a later full-range CSV revision was received on 4 December; source hashes and both receipt clocks are recorded in `PROJECT_B_FUTURES_DATA_EVIDENCE.md` and `runtime/project-b-audit/viewpoint-csv-reconciliation.json`. The merge retains revision data but the evidence line does not show it; provider-side reason for those changed values remains unresolved. No source file or operational data was changed.
- Fixed the retained Portara/CQG ALSI sample loader defect: its real one-minute bars were rejected because `intraday_data.TIMEFRAMES` lacked `1m`. Added `1m=60s` and a separate `ALSI2026M` historical research choice. The local source hash verifies; 1,068 1m rows produce 211 complete 5m bars, with five incomplete buckets omitted. First-complete-bar OHLCV independently recalculates exactly from its five 1m rows. Raw ALSI values remain index points; the MTN cents conversion is not applied.
- Read-only isolated browser journey on 4 Dec 12:19:53 SAST rendered all 211 5m bars. The final visible tooltip matched its API OHLCV (`104818/105000/104792/104908`, volume `192`) exactly. Every 30m bar spans 1,800 seconds; longer gaps are omitted incomplete buckets or the overnight session break. Historical position, notice, report and order-note writes are disabled; no non-GET request was issued. No page errors; two console 404s came from expected missing-position checks on the synthetic fixture.
- Implemented isolated R3.2 replay persistence and workflow sequencing: a dedicated Project B SQLite store, stable replay identity, append-only synthetic position/report receipts, duplicate checks, persisted simulation review, and report creation blocked until review. The UI no longer calls this an approved ticket or uses browser localStorage for reports. The browser journey below verifies the implemented sequence and reload behavior.
- Re-ran the isolated full-dashboard Playwright journey on `127.0.0.1:5001`, with a dedicated `PROJECT_B_STORE_PATH` at `runtime/project-b-audit/project_b_browser_20261204.sqlite3`; other dashboard APIs were blocked. Review/copy/report began disabled, the simulated lifecycle was stored, the persisted review acknowledgement unlocked only the simulation note and report, and both position and report survived page reload. The synthetic report appeared in the UI. Page errors: 0. Console `ERR_FAILED` entries were intentionally blocked unrelated dashboard API requests. Return to the swing Trading Strategies workspace passed. No screenshot supplied market values.
- Read-only verification of that SQLite store found one synthetic position and one report with the same replay/trade identity. Both payload SHA-256 values match the stored JSON. Position receipt: 4 Dec 11:34:15.562599 SAST; review acknowledgement: 11:34:15.633599 SAST; report receipt: 11:34:15.813598 SAST. The isolated development server was stopped and port 5001 is clear.
- Corrected the R4 worksheet lower-bound mismatch: the calculation now uses the same 0.01%â€“5% range advertised by the numeric field and slider and marks invalid numeric input with `aria-invalid`. Isolated Playwright at 12:30:08.942641 SAST rejected 0.001% and 5.01%, accepted 2.5% of R50,000 as an illustrative R1,250 budget, and confirmed contract sizing unavailable; only GET requests, no page errors. Evidence: `runtime/project-b-audit/project_b_risk_ui_audit.py` and `project-b-risk-ui-audit.json`.
- R3.3 browser failure injection: valid 5m series loaded; empty 15m response was labelled `UNAVAILABLE`; malformed OHLC, HTTP 503 and network abort were labelled `ERROR`; stale candles cleared in all failure states; simulation remained disabled; valid bars returned after recovery. Zero uncaught page errors. Machine evidence is `runtime/project-b-audit/project-b-ui-failure-audit.json`; reproducer is `project_b_ui_failure_audit.py`. A first run caught a missing DOM-map reference, which was fixed before the passing rerun.
- Added the R4 risk/aggression percentage slider to the isolated terminal and linked it to the numeric field and risk-budget formula. Playwright verified R50,000 Ã— 1% = R500, slider selection 2.51% = R1,255, and numeric 0.5% = R250. The control changes only the illustrative budget; contract count, margin, gearing and monetary stop risk remain unavailable. The risk percentage is stored as a local preference, not a trade record.
- Expanded Playwright rerun at 4 Dec 11:51:10 SAST verified the R3.3 empty, malformed, HTTP and network failure paths, no stale chart or enabled simulated trade in the failed states, 7 valid 15m bars after recovery, and zero uncaught page errors.
- Added R6 isolated synthetic replay notice storage and API. A directional replay can be explicitly evaluated into an in-app-only candidate notice; no-signal cases are refused; duplicates return the original receipt; GET remains read-only and handles pre-migration databases without creating tables.
- Full isolated Edge journey on 4 Dec 11:58 SAST verified the alert appears after explicit evaluation, survives refresh, and coexists with the review/position/report workflow. The same browser check returned to swing Trading Strategies. `browser-journey-r6-after.json` records the journey; `verify_project_b_r6_store.py` read the isolated SQLite in `mode=ro` and verified one alert, one position and one report, linked by replay/trade identity. Alert receipt 11:58:07.643091 SAST; alert content hash `97291e501b7d753e4ea554d2a78792d5543d8542150e8be1ecdc0a176bbc517a` verified; external notification and broker action flags are false. Page errors: 0. Only unrelated dashboard APIs were blocked by the isolated browser guard.
- Final focused verification after the historical and risk UI guards: **47 passed** (34 Project B and 13 Strategy Radar CSV integration tests); JavaScript syntax, Python compilation and `git diff --check` passed.
- Fresh full development regression: **2,363 passed, 5 skipped** in 185.388 seconds using the development `.venv`; protected-artifact check: **54 checked, 0 failures**. Expected failure-injection tests logged unavailable/disk-full conditions; all tests passed. These local suite results do not establish native futures entitlement or live readiness.
- Rechecked the signed-in ViewPoint Edge window through the `@oai/sky` computer-use surface. Its embedded ViewPoint page reported Online, exposed `Add widget`, `Security Search` and `Table View`, and showed GPL.JSE on the existing chart. Opening the separate chart and activating the window both returned `GetCursorPos failed: Access is denied (0x80070005)`. A fresh tree still showed the existing layout; no account or chart change, CSV download, or data extraction occurred. This is an input-path limit, not evidence that futures entitlement is absent. The raw accessibility tree was not saved because it contained unrelated account/contact details.
- Reviewed official/public product references. Older exchange contract details conflict on tick/display semantics and are not actionable current terms. Public OST page describes ALMI/ALSI point values but does not establish this accountâ€™s current entitlement, margin, data rights, or costs.
- Current application listeners: operational dashboard port 5000, PostgreSQL 5433 and 55432; isolated Project B port 5001 had no listener after its temporary browser audit. No operational service was started or stopped.

## R1 evidence disposition

See `PROJECT_B_FUTURES_DATA_EVIDENCE.md`. ViewPointâ€™s equity CSV path is active in the operational cache, but the futures account, native ALMI/ALSI 5-minute history, quote status, export rights, active contract/rollover, tick, margin and complete costs remain unverified. The ViewPoint checks did not touch OST or submit orders. The native interaction permission prevented selecting the futures account; continue independent isolated repairs while awaiting a usable read-only UI action path.

## In progress / next

1. R5â€“R6 disposition and user-journey results are recorded. Remaining live monitoring and empirical futures backtesting depend on permitted native data and verified contract/cost inputs; do not substitute synthetic data for them.
2. Resume read-only ViewPoint discovery when the existing Edge window accepts native input: select the owner's futures account and add a separate chart widget, leaving the background-mutated chart alone; inspect CSV/table rows, not screenshots. This run's UI tree showed GPL.JSE and did not verify futures data.
3. Preserve distinct source conventions: MTN equity export uses cents-to-rand, and each timestamped five-minute `Date` row contains OHLC together; the ALSI historical sample uses Chicago-local 1m timestamps converted to SAST, raw index points, and complete 1mâ†’5m OHLCV aggregation. Retain both MTN revisions until the provider explains the change.
4. When native sample/terms are obtained, implement only the supported isolated adapter, then repeat the chart/hypothesis journey and regression suite. M3 formal criteria remain unrecovered. No commit, promotion, or Project A work is authorized.

## Files changed and commits

The existing Project B implementation and owner changes remain uncommitted on the isolated worktree. This package touched the Project B terminal UI, browser evidence scripts, and isolated recovery reports; existing R3.2 API/store/tests remain as previously recorded. Operational SQLite, PostgreSQL, collectors, schedulers, broker sessions and operational source were not modified. No recovery commit exists.

## Boundaries

No operational master/database/collector/scheduler/runtime change; no broker interaction beyond read-only existing UI inspection; no order submission; live execution remains disabled; no Project A work; no P0/M0 reopening or new preparation milestone.

## 4 December 2026, 13:59 SAST â€” Native ALSI export recovery update

This addendum supersedes the earlier R1 statements above that no native ViewPoint CSV had been recovered. The native table evidence and raw CSV are now correlated, and a historical-only isolated Project B path has been implemented and verified. The older entries remain an accurate record of what was known at their recorded times.

- Recovered the opaque ViewPoint-associated CSV artifact `runtime/project-b-audit/evidence/native-futures/2026-12-04/530d62e6-259e-4abf-a101-7bdaf61f2b3a` (13,468 bytes; SHA-256 `44865911b1bb130ec2de4bbd8b9e0b68e171f10bd573e5bb81634cbad08d5ec4`). Its 12:45 SAST row exactly matches the previously observed `ALSI-DEC26.EDM` ViewPoint Table View row. The file was recovered to the audit directory at 13:42:24.049826 SAST. Edge's download database remained locked, so no native receipt/completion clock was verified.
- Implemented isolated captured-replay parsing/API/chart wiring in `project_b_viewpoint_replay.py`, `project_b_paper.py`, `static/js/project-b-terminal.js` and `templates/project_b_terminal.html`. It retains index-point units, labels the source as historical replay, excludes one out-of-session row, and keeps simulation/order workflow disabled. It does not yet persist normalized futures bars to SQLite or automate collection.
- Focused test suite: **39 passed**. Python compilation, JS syntax, and `git diff --check` passed. Isolated headless browser verification at 13:51:10.700182 SAST rendered 153 eligible bars and matched the raw/API/visible OHLCV values for the final 12:45 bar. Only GET requests were issued; the temporary isolated server was stopped.
- ALMI availability, live/delayed state, Volume meaning, automated export permission, current account terms and execution readiness remain unverified. Exact contract/cost caveats are in `PROJECT_B_CONTRACT_SPECIFICATIONS.md`. Collector reuse and the equity-to-futures parser boundary are in `PROJECT_B_COLLECTOR_REUSE_ANALYSIS.md`.
- Current native status: **Native futures export acquired but integration incomplete.** Historical raw-file-to-chart replay is verified; native automatic collection and live feed acceptance are not.
- No commit was created. The pre-existing worktree modifications remain, with only the isolated Project B files and recovery documents described by the native reports added/updated. Operational master, databases, collector, scheduler, sessions and broker state were not touched.
- Next executable task: obtain the exact ALMI contract search result/expiry and a permitted small five-minute CSV from a separate ViewPoint chart, while confirming source status and export rights; then add isolated futures storage/automated collection only from verified source semantics. Do not retry the denied computer-input route or modify operational collection.

## 12 December 2026, 11:58 SAST - OST authenticated retry

The owner reported OST signed in. The audited one-shot recovery control was
repaired and used through the existing ViewPoint supervisor. The collector
started from the existing dedicated Edge profile but its process-matched
startup diagnostic saw the Standard Bank authentication form at
`securities.standardbank.co.za` (`AUTHENTICATION_FORM_VISIBLE`, 11:28:34
SAST). It waited for normal authentication and exited at 11:58:35 SAST with
`VIEWPOINT_PANEL_NOT_VERIFIED`; this was an unavailable collector session,
not a portfolio selector failure. The owner later reported signing into OST
and ViewPoint again, but the latest Edge process check classified the running
Edge as `UNRELATED_EDGE_PRESENT`, not as the collector's dedicated profile.
Automatic starts remain 1, the daily failed-recovery count is 1, and the
request queue is empty. No second recovery was issued.

Recovery UI and supervisor repair: commit `5270530`. Final focused supervisor
and recovery suites: 48 passed. Dashboard revision `5270530` is healthy on
port 5000 in `SHADOW`, with live execution false and the expected PostgreSQL
database. The OST snapshot is still absent; last successful native portfolio
capture remains none. Dashboard, task and diagnostic evidence is recorded in
[the dated OST authenticated retry result](../../email_report/P0_OST_AUTHENTICATED_RETRY_RESULT_2026-12-12.md).

The enabled supervisor task runs daily from 07:50 SAST, repeating every five
minutes for ten hours. On Sunday 13 December, its first run is 07:50 SAST. The
collector waits up to 30 minutes for the authenticated ViewPoint worksheet;
the owner should be available in the collector-owned Edge window from 07:50
until verification (about 08:20 if sign-in is needed). `PANEL_VERIFIED` is
generated when the collector sees that worksheet; it is not a status the owner
sets. A separate Edge profile does not establish it.

**Single next executable task:** at tomorrow's 07:50 SAST supervisor run, let
the existing collector profile verify the authenticated ViewPoint worksheet,
then request one bounded OST portfolio capture and verify it in the dashboard
and morning-report preview.

## 12 December 2026 - owner-reported OST/ViewPoint session interruption

The owner reports that the OST/ViewPoint sign-in is being displaced. The
supervisor log confirms the one recovery launch occurred while an Edge process
was present but classified `UNRELATED_EDGE_PRESENT`; the dedicated collector
context then saw `AUTHENTICATION_FORM_VISIBLE`, waited 30 minutes, and exited
without `PANEL_VERIFIED`. This profile overlap could explain the reported
logout; causation is not proven. The collector does not fill or submit
credentials. Current runtime has no collector worker or heartbeat, one Edge
window not identified as the dedicated profile, no pending requests, and the
existing supervisor task remains enabled for 07:50 SAST on 13 December. No
second launch was made. The task was not paused because it also supervises
equity, ALSI and ALMI collection.

After the owner reported the OST/ViewPoint session restored, a read-only check
still showed the collector `EXITED` with `AUTHENTICATION_REQUIRED`, Edge probe
`UNRELATED_EDGE_PRESENT`, heartbeat missing and no OST snapshot. Restoration
in the collector's dedicated profile is not confirmed. No new launch was
triggered; the daily 07:50 SAST supervisor schedule remains enabled.

The owner clarified that the authenticated OST/ViewPoint tabs will be in the
Edge `Matthew` profile. The existing collector still launches its separate
`viewpoint-edge-profile`, and a live attachment to Matthew has not been
verified. No profile switch or browser restart was attempted.

**Single next executable task:** establish a safe handoff from the existing
collector to the authenticated Matthew profile before 13 December 07:50 SAST,
without opening a second OST login context; then let it verify ViewPoint and
capture the OST portfolio once.

## 13 December 2026 - scheduled OST retry

The daily supervisor started the existing collector at 07:50 SAST. Its
dedicated profile again showed `AUTHENTICATION_FORM_VISIBLE` at 07:50:28 and
exited at 08:20:27 without `PANEL_VERIFIED`. No snapshot or heartbeat exists;
today's automatic attempt is 1, failed-recovery count is 0, and no further
launch was issued. The owner identifies the authenticated tabs as being in the
Matthew Profile, while the collector still uses its separate
`viewpoint-edge-profile`. The active Edge window does not match that profile;
no remote-debugging port was found, and standard local Edge/Chrome profile
metadata did not identify Matthew. The actual user-data directory remains
unresolved. No browser was closed or restarted.

**Single next executable task:** identify Matthew's actual browser/user-data
directory and implement a safe single-owner handoff in the existing collector
before the next 07:50 SAST start; then verify the ViewPoint panel and capture
the portfolio once.

## 13 December 2026 - session-safe handoff and test results

The 07:50 SAST scheduled run did open the collector's separate Edge profile;
it showed the Standard Bank authentication form at 07:50:28 and exited at
08:20:27 without `PANEL_VERIFIED`. That created an additional broker sign-in
context after the owner had warned about duplicate OST/ViewPoint sessions. The
overlap could have caused the reported ViewPoint error, but the broker-side
cause is not provable from local logs. The owner-facing results record accepts
responsibility and documents the event.

The existing supervisor now holds launches while the broker session is
uncertain and a broker tab is visible without a verified CDP endpoint. Its
latest state is `BROKER_SESSION_UNCERTAIN`; task result `2` is a blocked check,
not a collector start. The task remains enabled for existing equity and
futures scheduling. Its 10:55:55 SAST run returned result `2`. The 10:52 SAST
process check found one normal Edge root, no collector browser process, and no
`DevToolsActivePort`; heartbeat and OST snapshot are absent. The dashboard
remains healthy at revision `5270530` on port 5000 in `SHADOW` against
`localhost:5433/trading`.

The new profile handoff and download canary guard passed 177 focused tests;
Python compilation, `git diff --check`, and 54 protected-artifact checks also
passed. The complete offline suite ran 2,635 tests with 1 failure, 22 errors,
and 5 skips. All 22 errors and the one dependent API failure are due to absent
ignored retained-native-futures fixtures under
`runtime/project-b-audit/evidence/native-futures/2026-12-04/`. No native OST
capture has succeeded; the dashboard and email tests are synthetic-only.

See the [13 December session-safe results](../../email_report/P0_OST_PROFILE_HANDOFF_RESULT_2026-12-13.md)
and [ADR 0110](../../adr/0110-viewpoint-attach-to-owner-edge-session.md).

**Single next executable task:** enable remote debugging for the already-open
Matthew Edge instance in `edge://inspect` without logging out or back in; then
run the existing bounded download canary and, if it passes, one read-only
portfolio capture through the existing collector.

## 13 December 2026, 12:41 SAST - scheduled guard and regression verification

The owner reports that a new Edge DevTools approval prompt appeared and was
approved; this is remote-debugging permission, not an OST sign-in. The latest
scheduled supervisor check at 12:40:02 SAST recorded
`CDP_DOWNLOAD_CANARY_REQUIRED` and did not launch a collector. The supervisor
task remains enabled and Ready; its next five-minute check is due at 12:45:45.

Current runtime remains: dashboard health HTTP 200 at revision `5270530`,
SHADOW, live execution false, PostgreSQL `localhost:5433/trading`; collector
EXITED at the download-canary stage with `TimeoutError`, authentication
unverified, heartbeat missing; one automatic and one failed-recovery attempt;
canary `PENDING`; no OST snapshot or successful native portfolio capture. The
approval report does not establish that the updated collector attached or
passed its native download canary. No screenshot or email was produced.

Verification: ViewPoint connection/canary/collector/supervisor suite 100
passed; portfolio/dashboard/reporting regression suite 54 passed; compilation
and `git diff --check` passed. The earlier full-suite result remains 2,635 run,
1 failure, 22 errors and 5 skipped, dependent on absent ignored native futures
fixtures.

**Single next executable task:** at the next permitted 07:50 SAST cycle on
14 December, let the existing supervisor attempt the native download canary
through the same Edge session; if it passes, read and verify FUT-JACKSON,
restore the original worksheet, persist the validated snapshot, and compare
the dashboard and no-send morning report against it.
