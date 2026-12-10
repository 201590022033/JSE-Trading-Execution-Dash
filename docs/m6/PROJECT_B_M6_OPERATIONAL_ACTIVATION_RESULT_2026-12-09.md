# Project B M6 controlled operational activation result

## 10 December 2026, 11:41 SAST — scheduled retry blocked by daily limit

The collector PID 6472 exited with `COLLECTOR_ERROR` /
`TargetClosedError` (exit code 1), not the guarded graceful legacy-exit
state. The maintenance command was not run. The existing supervisor then
launched one normal start at 11:35:01; new collector PID 6160 was
`STARTING`/`UNVERIFIED` and exited at 11:37:03 with `TargetClosedError` at
`OST launch`. The startup log displayed a sign-in prompt, but no credentials
were entered.

At 11:37:12, no collector process, heartbeat, queued UUID request, or
maintenance marker was present. Task Scheduler’s 0 result at 11:35:35
indicates task completion only, not collector readiness. The 11:40:40
supervisor run recorded `DAILY_ATTEMPT_LIMIT` and did not launch another
collector. Runtime activation, normal authentication, native futures/equity
verification and PB01 remain incomplete. Current research remains unavailable;
M6 remains open.

**Single next executable action:** restore normal authentication once in the
existing dedicated OST/ViewPoint browser profile, without creating a competing
session; then let one existing scheduled supervisor run verify authenticated
startup. Do not run maintenance against this failed lifecycle or change the
schedule.

## 10 December 2026, 11:26 SAST — no safe automated shutdown path

The operational release remains published at
`9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`, but the live collector remains
the legacy PID 6472 (`20a7390` in memory). At 11:26 SAST, PID 14968 was the
PowerShell launcher, with venv Python PID 32032 between it and the collector.
The latest supervisor event reports `OWNER_RUNNING`, `PANEL_VERIFIED` and a
fresh heartbeat; authentication is not reverified. One UUID request was
pending, so no idle transition was attempted.

The setup script only launches Python and has no shutdown endpoint. The
existing maintenance marker cannot be consumed by the legacy process; the
maintenance command waits for the process to release itself. The scheduled
supervisor does not stop it. Computer Use denied access to the dedicated
console, and sending Ctrl+C via a process-control event would circumvent that
restriction. No process was signalled or terminated.

At 11:00 both native futures auto receipts failed at `verify five minute
symbol` with `TimeoutError`; no completed bars. The 10:59:43 portfolio
attempt is `UNAVAILABLE` / `VIEWPOINT_WORKSHEET_STATE_UNKNOWN`. Research
remains unavailable after `OST_EXPORTS_EXPIRED`; M6 remains open.

**Single next executable action:** when a fresh check confirms no pending
UUID request, the owner must press **Ctrl+C once** in the dedicated PowerShell
console for PID 14968. Confirm graceful exit, absent PID/heartbeat and free
owner lock, then run the installed maintenance command once:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\maintain_viewpoint_collector.ps1
```

## 10 December 2026, 11:03 SAST — supervisor healthy; native requests unavailable

The published operational revision is
`9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`; published recovery evidence is
`0efbcbfdf583ac35c57326621be945cd4576d2a1`. The 11:00 supervisor receipt
reports `OWNER_RUNNING`, `PANEL_VERIFIED`, PID 6472 and a fresh heartbeat.
The 11:03:40 SAST probe found zero unresolved UUID requests. The process was
not restarted and still has the prior `20a7390` code in memory.

The latest automatic futures results for `ALSI-DEC26.EDM` and
`ALSIMN-DEC26.EDM` are both `REQUEST_UNAVAILABLE` at `verify five minute
symbol` with `TimeoutError`; no completed bars were observed. The latest
portfolio snapshot attempt at 10:59:43 SAST is `UNAVAILABLE` with
`VIEWPOINT_WORKSHEET_STATE_UNKNOWN`; no labelled account values are
validated. Research remains unavailable after `OST_EXPORTS_EXPIRED`, and
30 October data remains historical. M6 remains open.

The approved Computer Use path rejected access to the dedicated collector
console. No input, process control or restart was attempted.

**Single next executable action:** at a fresh idle boundary, the owner should
press **Ctrl+C once** in the dedicated PowerShell console for PID 14968 after
confirming no queued UUID request. Verify the lifecycle shows the expected
graceful legacy exit, PID/heartbeat are absent and the lock is free; then run
once from the operational checkout:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\maintain_viewpoint_collector.ps1
```

## 10 December 2026, 10:58 SAST — selective collector payload promoted

The reviewed selective payload was fast-forwarded on operational `master`
from `20a7390400f1abb7a364fbfc366d3ef45aa81b6c` to
`9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`. Before promotion, a
complete-history Git bundle of the prior master was verified at
`%LOCALAPPDATA%\JSE-M6-activation\20261210T1053SAST-collector-release\operational-master-20a7390.bundle`;
SHA-256:
`79A60A53020652A56CBF1380C9959DEA09367480ABAD5B61D029DFBBAD9246E8`.
The release changed only the reviewed collector/supervisor/maintenance code,
tests, and release records. No runtime database, dashboard process, task,
browser profile, or broker state changed.

**On-disk promotion is complete; runtime activation is not.** PID 6472 remains
the active pre-promotion collector, with PID 32032 as its venv-Python parent
and PowerShell PID 14968 running `setup_viewpoint_collector.ps1`. The latest
persisted supervisor event at 10:55:08 SAST is `OWNER_RUNNING` with fresh
heartbeat; the final bounded probe found no unresolved UUID request files.
Authentication is only verified at startup. Task Scheduler reported Ready,
last result 0, next run 11:00 SAST; result 0 alone does not establish collector
startup. The approved Computer Use path rejected the console, so no input or
process control was sent.

Accepted implementation evidence remains 45 focused tests and 54/54
protected artifacts; unchanged suites were not rerun. Native ALSI/ALMI,
equity continuity, chart refresh, hypothesis consumption, and a validated
PB01 snapshot remain unverified. Current research remains unavailable after
`OST_EXPORTS_EXPIRED`; 30 October data remains historical. M6 remains open.

**Single next executable action:** the owner should focus the dedicated
PowerShell console for PID 14968 and press **Ctrl+C once** at a confirmed idle
boundary. Confirm lifecycle `EXITED` with `SETUP_INCOMPLETE`, expected
serving-stage and startup-authentication fields, absent PID and heartbeat,
free owner lock, and no unresolved UUID request; then run once from the
operational checkout:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\maintain_viewpoint_collector.ps1
```

## 10 December 2026, 10:40 SAST — legacy owner bootstrap added

The operational collector was checked once without interacting with its
browser session: PID 6472 is still the expected collector, lifecycle
`PANEL_VERIFIED`, supervisor `OWNER_RUNNING`, heartbeat fresh, and no
unresolved requests. Its stored authentication evidence is from startup; no
new broker page or account fields were read. Operational code remains at
`20a7390400f1abb7a364fbfc366d3ef45aa81b6c`; it was not restarted or modified.

The bootstrap defect was that the old in-memory collector cannot observe the
new maintenance marker. A one-time resume path is now guarded by lifecycle
stage/reason, prior panel verification, OS process absence, heartbeat absence,
empty unresolved request queue, and the supervisor's existing cooldown and
daily-start limit. Unconfirmed legacy exits are explicitly prevented from
auto-starting; a confirmed maintenance restart uses the existing supervisor
and does not perform an OST login.

Recovery commits:
`4197181f3a9de2de5d55d0812fac440fc23bb2ea`,
`2f7ee1818c65de3a663a591b04e1c78e57154b25`.
Selective release-candidate commits:
`8bb465cd64fb18958242b4bcbdc95ec75f517632`,
`dc311c520ad9166852fd564453e30742b6dec442`.
The final candidate passed **45 focused tests**, **54/54 protected
artifacts**, Python compilation, and `git diff --check`. No full test suite
was repeated.

Implementation and synthetic verification are complete. Native navigation,
fresh ALSI/ALMI bars, equity continuity, chart refresh, hypothesis
consumption, and native PB01 remain unverified. The last recorded portfolio
attempt is `UNAVAILABLE` / `VIEWPOINT_WORKSHEET_STATE_UNKNOWN`. Current
research remains unavailable after `OST_EXPORTS_EXPIRED`; retained 30 October
research is historical. No order action, email send, login, database change,
or schedule change occurred. The dedicated collector console could not be
accessed through the approved computer-use path; no console input, control
event, or process termination was attempted. The operational checkout remains
clean at `20a7390400f1abb7a364fbfc366d3ef45aa81b6c` and does not yet contain
the maintenance script. **M6 remains open.**

**Single next executable action:** execute the selective activation
procedure: promote only candidate
`9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`, gracefully exit the legacy
collector from its dedicated console at an idle boundary, then run the
maintenance script once. Do not force-stop the process or create another
broker session.

## 10 December 2026, 10:27 SAST — navigation and maintenance candidate tested

The operational collector remains PID 6472, `PANEL_VERIFIED`, with a fresh
heartbeat; the supervisor reports `OWNER_RUNNING` and the queue is empty. The
automatic 10:24:41 SAST portfolio attempt remains
`UNAVAILABLE` / `VIEWPOINT_WORKSHEET_STATE_UNKNOWN`. Operational code is still
`20a7390`; the candidate has not yet been activated.

The recovery implementation now clears Search by keyboard and verifies the
empty input, confirms the requested instrument's chart, applies the
five-minute futures interval, identifies the current worksheet from selected
metadata or a unique visible configured chart, and restores it after
portfolio reading. The maintenance path serializes request admission against
the maintenance marker, rejects new requests during maintenance, drains
previously admitted requests, and restarts only through the existing
supervisor. It will not force-stop the process or launch an OST login.

**Verification:** 43 focused collector, supervisor-maintenance and isolated
browser tests passed. This does not establish native operation. No account
values were inspected in this check. The 07:30 producer remains
`OST_EXPORTS_EXPIRED`; retained research is historical and not current.

**Disposition:** implementation and synthetic verification are complete;
operational deployment and native broker verification remain pending. M6
remains open.

**Single next executable action:** prepare the selective payload based on
operational `20a7390` and invoke the bounded maintenance command once; verify
the restart and the next automatic native request without duplicating a
broker session.

## 10 December 2026, 09:39 SAST — collector correction prepared, not activated

The live operational collector remains process 6472, `PANEL_VERIFIED`, with a
fresh heartbeat and a verified ViewPoint panel at startup. The supervisor's
latest receipt is `OWNER_RUNNING`; it will not start a second owner. No
collector, Edge, dashboard, or scheduled task was restarted or changed.

Latest requests failed at two distinct stages: ALSI at `clear security search`
and ALSIMN at `verify five minute symbol`. The latter exposed a code gap: the
futures exporter did not select the required five-minute interval after
selecting a symbol. That correction is implemented in the recovery branch and
the collector module passes **19 tests**. The `clear security search` timeout
remains unresolved because the current dialog/input DOM was not observed while
that request was active; no selector guess was made.

The correction is **not deployed**. The existing supervisor only starts when
the owner is free and has no safe stop/reload command; closing the dedicated
authenticated browser to force a reload would violate the single-owner
boundary. Operational code remains at the previously verified revision
`20a7390` pending a safe owner-lock release and selective deployment.

Read-only storage inspection found one 10 December `ALSIMN-DEC26.EDM`
five-minute capture (13 rows, 11 eligible), acquired 09:09:46 SAST. Its last
source interval ended 08:55 SAST; the provenance says historical capture,
live-versus-delayed unknown, and not execution-ready. No current-day ALSI
capture or equity-cache row exists, and later futures requests failed. This
does not verify fresh/live bars, chart refresh, hypothesis consumption, or
continued equity collection.

PB01's 09:34:38 SAST attempt returned `UNAVAILABLE` /
`VIEWPOINT_WORKSHEET_STATE_UNKNOWN`; no account values are validated. The
08:00 email was already delivered and is not repeated. The 07:30:30 producer
returned `OST_EXPORTS_EXPIRED`; 30 October research remains historical and
not current. The dashboard/report shared-store wiring and previously accepted
handoff checks remain unchanged.

**Disposition:** implementation of the bounded five-minute correction is
complete in recovery; its operational deployment and native verification are
incomplete. M6 remains open.

**Single next executable action:** after the existing collector releases its
owner lock naturally, deploy the reviewed recovery revision selectively,
start it once through the existing supervisor, and inspect one bounded
futures/portfolio request cycle.

## 10 December 2026, 09:20 SAST — local producer handoff

The existing daily producer's validated dataset now has an opt-in local path
to the operational dashboard's authenticated ingestion endpoint. It posts
only to fixed loopback `127.0.0.1:5000`, limits the serialized payload to
2 MB, uses a 10-second timeout, disables proxy/environment trust and
redirects, and requires the existing bearer token. Existing ingress
validation and content-addressed deduplication preserve source provenance and
timestamps. The Railway `--upload` path, 07:30 task definition, and both
PostgreSQL databases were left unchanged.

The operational script is commit `20a7390400f1abb7a364fbfc366d3ef45aa81b6c`.
The private opt-in and existing token are configured in ignored local
environment files. The controlled dashboard restart completed through
`scripts/restart_dashboard.ps1`; port 5000 returned healthy with loaded
revision `20a7390`, `SHADOW`, and `localhost:5433/trading`. Historical
research remains read-only on 55432.

The 10 December 07:30:30 run preceded activation and returned
`OST_EXPORTS_EXPIRED` (task result `2`). Thus the deployed path has not yet
received a fresh eligible dataset: operational research remains `MISSING`,
and the 30 October retained dataset remains `HISTORICAL_NOT_CURRENT`. The
07:50:50 supervisor task returned `0`, but collector authentication remains
`UNVERIFIED` and heartbeat `MISSING`; no native futures, equity or PB01
observation is claimed. The 08:00 report was delivered at 08:00:48 SAST
without a validated portfolio snapshot. No broker action, additional login,
collector restart, or additional email occurred.
The 07:58 priority is an internal collector request and was not verified.
Dashboard and report use the same `PortfolioSnapshotStore`; the missing
snapshot produced an unavailable portfolio section without preventing the
scheduled email.

**Verification:** 47 focused tests passed. The protected frozen-terminal
check exited 0 in a fresh headless Edge context: no page/console errors,
request failures, unexpected HTTP errors, or external requests. The
accepted futures-store hash matched before/after, and temporary synthetic
state was removed. `git diff --check` passed.

**Disposition:** implementation and operational activation of the producer
handoff are complete; synthetic/protected verification is complete; current
research inputs and native broker verification remain incomplete. M6 remains
open. See the concise [handoff result](../changes/2026-12-10-local-research-handoff.md)
and [recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md).

**Single next executable action:** inspect the next naturally scheduled
07:30 producer receipt and operational research status once; verify current
inputs only if a fresh dataset was accepted.

## 9 December 2026, 19:20 SAST — pre-run receipt and data-flow status

The required 10 December receipts were not yet available at 19:19 SAST.
`JSE Dash Morning Report`, `JSE ViewPoint Collector Supervisor`, and
`Trading System Local Swing Daily Data` remain `Ready`, with next runs at
08:00, 07:50:50, and 07:30:30 respectively. The 9 December report receipt
records `SENT` at 08:00 SAST and the scheduled task returned `0`. No portfolio
snapshot exists at the time of this check; the receipt does not verify native
portfolio fields. No additional preview or email was generated.

The live dashboard remains healthy on port 5000 at loaded revision
`9dcc6afcd7eeb470fc0de8684d6b71bf23ef7d63`, `SHADOW`, and
`localhost:5433/trading`. The collector is `EXITED`; broker authentication
is `UNVERIFIED` and heartbeat `MISSING`. No portfolio snapshot exists. The
07:58 SAST portfolio priority is an internal collector-queue request, not a
separate scheduled task; it has not been exercised operationally.

The 07:30 legacy job still executes the older repository's
`scripts/collect_swing_data.py`, and its last result was `2`
(`OST_EXPORTS_EXPIRED`). Its scheduled action intentionally has no
`--upload`: the older repository's installer removes that flag specifically
to disable cloud delivery, and the configured upload URL is Railway. Its
latest local OST dataset is observed 30 October. It is not wired to the
operational research database or portfolio/dashboard paths:
`5433/trading` reports `WAITING_FOR_LOCAL_DATA` / `MISSING`, while the
read-only `55432/trading_local_20261015` record is historical and not current.
The job is not proven obsolete, but neither is it an operational dashboard
producer. No remote upload, task redirection, database write, migration,
collector restart, broker action or email send was performed.

**Disposition:** operational deployment of the accepted corrections remains
complete, but native futures/equity and PB01 verification remain incomplete.
The next supervisor and report receipts must be inspected after their
scheduled 10 December runs; do not infer success from the deployed code or
the previous day's task result.

**Single next executable action:** after the 10 December schedules run,
inspect the bounded receipt set once and proceed only with data actually
produced by the existing authenticated collector.

## 9 December 2026, 18:30 SAST — targeted corrections deployed

The accepted collector startup fallback and retained-research reader were
selectively deployed with the dashboard-only restart control. Operational
`master` was pushed normally to public origin at
`9dcc6afcd7eeb470fc0de8684d6b71bf23ef7d63`. The dashboard restarted through
the existing `Trading System Local PC Startup` task; its last result was `0`.
Port 5000 returned `/health` status `ok` with loaded revision
`9dcc6afcd7eeb470fc0de8684d6b71bf23ef7d63`, checkout
`JSE-Trading-Execution-Dash`, `SHADOW`, `live_execution=false`, and
`localhost:5433/trading`.

The legacy process predated the authenticated controller and could not
receive the previously attempted console-control signals. A bounded preflight
confirmed no established client, active same-user database transaction,
queued/running Radar job, monitor worker, supervisor run, or email run. Only
the positively identified old dashboard wrapper/listener were stopped once;
no Edge, collector, monitor, PostgreSQL, or other Python process was stopped.
The existing startup task then launched the corrected runtime. No task
definition or schedule was changed.

For subsequent restarts, the existing
[`restart_dashboard.ps1`](PROJECT_B_M6_INTEGRATED_RELEASE_PROCEDURE_2026-12-09.md#ongoing-dashboard-only-restart)
checks checkout/database identity and idle work, authenticates to a loopback
control API using a token protected under the current user's LocalAppData,
drains active HTTP requests, waits for port release, starts the existing task,
and verifies the loaded revision. Idle keep-alive browser tabs do not count as
active requests. The live `-WhatIf` preflight verified authorization and zero
active requests without stopping or changing the listener. The graceful
shutdown path is covered by five focused tests, including a real local
Werkzeug-server shutdown test. The idempotent token helper was invoked again
successfully; the token was never printed or stored in this report.

The deployed `/api/v1/learning/overview` returned `AVAILABLE` and identified
the read-only source as `localhost:55432/trading_local_20261015`. The retained
dataset is observed `2026-10-30T05:30:03Z` and explicitly
`HISTORICAL_NOT_CURRENT`; research inputs are still `UNAVAILABLE`. It is not
current or live research. The existing `Trading System Local Swing Daily
Data` task runs `trading-system-complete/scripts/collect_swing_data.py` at
07:30:30. Its 9 December result was `2` (`OST_EXPORTS_EXPIRED`), and its
scheduled action has no `--upload` argument. The script's stale-OST branch
does not upload. This existing job is not a writer to the read-only 55432
store; no new refresh route, migration, or cross-database write was added.

The collector correction is deployed but has not yet been exercised by a
fresh scheduled invocation. No native broker authentication, collector
heartbeat, current ALSI/ALMI/equity collection, or PB01 snapshot retrieval was
verified. The supervisor remains scheduled for 07:50:50 and the existing
morning report for 08:00 on 10 December; both tasks were Ready after restart.
No collector restart, login, manual export, email send, database mutation, or
broker action occurred. Manual-only execution and the Project B snapshot-read
gate remain unchanged.

**Verification:** five focused dashboard-control tests passed; PowerShell
scripts parsed; the repeated token-provider invocation passed; `-WhatIf`
passed against the live status endpoint; `git diff --check` passed; the
operational rollback bundle for `9dcc6af` verified with SHA-256
`808DF0123A4334241EB866EC62EE9015091A0F633563D7709013FBD9FFEF33AF`.
Previously accepted 41 focused tests and 54 protected artifacts were not
repeated.

**Single next executable action:** after the 10 December 07:30 daily refresh
and 07:50:50 supervisor have run normally, inspect one bounded set of receipts;
if existing authentication succeeds, verify fresh ALSI/ALMI and equity
persistence, and inspect PB01 only if a validated shared snapshot already
exists. Do not manually rerun tasks or request another login.

## 9 December 2026, 18:00 SAST — targeted recovery release follow-up

The separately authorized startup/research corrections are implemented and
tested in the recovery branch but **not activated operationally**. The tested
collector fallback is commit `eca60d71701c496954b726e754ede43e42713fae`;
the read-only retained-research projection is commit
`dedd01db7974ccbaa1d9b35f90115f4b8178fd43`. The latter reads only the
retained swing-research ledger at
`localhost:55432/trading_local_20261015`, with PostgreSQL read-only mode
verified, while the operational source remains
`localhost:5433/trading`. The live read-only projection recovered a
30 October dataset as `HISTORICAL_NOT_CURRENT`; its current research inputs
remain unavailable under the freshness guard. It reports no completed valid
samples.

The focused six-module run passed **41 tests**; compilation and
`git diff --check` passed; all **54 protected artifacts** verified. A combined
read-only exercise accessed both databases; neither database was changed.
Operational `/health` remains HTTP 200, `SHADOW`, `5433/trading`; the
data-freshness endpoint returned HTTP 200 with stale retained cards. Runtime
code revision is `f966eb801edcbcbf4b5b793902ce90b9dcab8af6`; operational
master is `3557d1a47188b8adc5057ef1b9ba3b7395862048`, with documentation-only
changes since the loaded revision.

The dashboard had a connected local Edge client. Windows rejected the two
targeted graceful process-group control events (Win32 errors 203 and 87), so
no application replacement or restart was attempted. No process was
terminated. The existing dashboard-start task, 07:50 supervisor, 08:00
morning report and SENS task definitions were verified unchanged against
local XML backups. Their next supervisor/report runs remain 07:50/08:00 SAST
on 10 December. The rollback bundle of master `3557d1a` is retained locally
with SHA-256
`B05B0E44C8EE36250C15B567D044793DFBDDEA0055CE167709F06CB861F4FAEA`.

**Current disposition:** prior M6 payload activation remains complete, but
this targeted correction package is development-only until a safe graceful
dashboard transition can be performed with no connected Edge client.
Native ALSI/ALMI and equity collection, broker authentication and PB01
snapshot retrieval remain unverified. No collector restart, login, email
send, database write, or broker action occurred.

**Single next executable task:** at a safe no-client window, gracefully stop
only the dashboard through its verified service owner, selectively promote
the two recovery commits, and restart through the existing dashboard task;
then verify the read-only projection and unchanged schedules.

- **Date:** 9 December 2026
- **Operational branch:** `master`
- **Rollback baseline:** `a242c24ed34e2691d238e09270cacf2ac0e763a9`
- **Activated Project B payload:** `15155c95cd2ab5983c00aa72da67e104805b48ec`
- **Activated operational HEAD:** `c6057e01b1ab0ba300d7d357433836a425664e71`
- **Push:** none

## Outcome and status

The owner-authorized controlled transition completed. The operational
dashboard now runs the accepted selective Project B payload and its
documentation-only follow-up. The code payload is the exact 51-file
inventory in the [M6 release-candidate result](PROJECT_B_M6_RELEASE_CANDIDATE_RESULT_2026-12-09.md);
the development branch was not merged. The operational worktree was clean
before activation. No unrelated code, schedule, broker session or account
change was made.

| Area | Verified status |
|---|---|
| Engineering implementation | Complete for the accepted selective payload. The complete file inventory is linked above. |
| Integrated synthetic verification | Complete before activation: 2,483 tests passed, five skipped; 54 protected artifacts passed; the consolidated isolated headless Edge journey passed. |
| Operational activation | Complete at `c6057e01b1ab0ba300d7d357433836a425664e71`. The dashboard is healthy in `SHADOW` mode with live execution disabled. |
| Operational dashboard verification | Swing dashboard and Project B navigation, historical chart, controls, empty manual ledger, and the 12-row frozen matrix were read-only verified using headless Edge. No synthetic trade or position was created. |
| Native futures verification | Not complete. Retained ALSI/ALMI history renders with its historical source labels; no current five-minute collection or live status was established. |
| Native portfolio verification | Not complete. No validated operational PB01 snapshot was present. The Project B snapshot-read flag remains disabled; the endpoint correctly returns 403. |
| Actual-account sizing | Not ready. Account-specific margin, commissions, fees, taxes and complete costs remain unverified. |
| Empirical strategy performance | Not validated. The retained evaluation is diagnostic, not prospective or point-in-time performance evidence. |
| Formal M3/M4 acceptance | Open. The original formal acceptance requirements were not recovered; no replacement gates were invented. |
| Broker execution | Manual-only. No broker ticket, order, protective level or account was changed. |

## Backups and rollback reference

Fresh backups were created and verified before the transition in
`C:\Users\Deon\AppData\Local\JSE-M6-activation\20261209T065432SAST`:

- Rollback Git bundle for `a242c24ed34e2691d238e09270cacf2ac0e763a9`:
  SHA-256 `6534302e33054f6be0524d153d3f1f08dfa3b9c9e196412f87ce0ca54fae02d6`.
- PostgreSQL `pg_dump`: SHA-256
  `3990d66668106efb0e08efd9ea7ebc0f9681163c9f63e072b8c0bdeb15393da6`;
  restore catalog contained 111 objects.
- Nine SQLite databases were backed up with SQLite's online backup API;
  integrity checks passed. Receipt SHA-256:
  `d1af9140079f9c27e6ad507da7851ac985f30c1b2fdb5e64325110a6613ce152`.
- Fifteen scheduled-task definitions were exported and retained.

The current rollback target is the immutable baseline commit and verified
bundle above. The activated `c6057e01...` HEAD includes the payload plus a
documentation-only follow-up; this activation record adds only a further
documentation-only handoff. Therefore the procedure's original
`HEAD == 15155c95...` shortcut no longer applies. If rollback is needed,
gracefully stop only the dashboard, confirm that HEAD is the recorded
activation HEAD or its clean, documented documentation-only descendant and
that no code changes followed the payload. Then create an audited normal
revert of the Project B payload. Preserve the activation records when
resolving any documentation conflicts. Verify application files against the
baseline, retain all runtime data, and restart the dashboard once through its
existing launcher. If HEAD, tree state or intervening changes differ, stop
and use the repository's approved recovery process. Never reset the branch
or restore older database files over newer runtime data.

## Runtime transition and health

The prior dashboard processes had exited before the accepted transition. The
dashboard was started once using `scripts/start_local_postgres.ps1` at
07:03:50 SAST; startup recorded `COMMIT_SHA=c6057e0`. Port 5000 returned
`/health` status 200 with database state `AVAILABLE`, mode `SHADOW`, and
`live_execution=false`. PostgreSQL services 17 and 18 remained running.
The existing monitor retained a lease and reported `CLOSED`; no collector,
monitor, scheduler, PostgreSQL service or Edge profile was restarted.

The existing morning report and SENS scheduled tasks remained `Ready`, with
their normal 08:00 and 08:10 SAST schedules unchanged. No email was sent.

The retained futures store was installed at
`runtime/project-b-audit/project_b_futures.sqlite3` through SQLite's online
backup API. Its SHA-256 is
`49aa73f0a31680aab8383e1fbda7c002c0fd7845aa5fa7ee4698badba4dc2371`.
Integrity, foreign-key checks and exact ordered-row parity passed for 2,545
bars and 130 capture receipts. This is retained historical evidence, not
proof of current collection. The Project B owner ledger remains absent; no
position or trade was inserted.

## Operational dashboard checks

A fresh headless Microsoft Edge context accessed only the loopback dashboard.
It verified swing-to-Project-B navigation and return, ALSI/ALMI historical
chart rendering, instrument/hypothesis controls, chart controls, and empty
manual-position/journal states. The matrix rendered 12 summary rows with
source-store SHA-256
`49aa73f0a31680aab8383e1fbda7c002c0fd7845aa5fa7ee4698badba4dc2371`.
Its response explicitly states that no performance or point-in-time claim is
made.

The first cold matrix request exceeded the initial browser/HTTP wait, then
completed successfully on the server. This is consistent with the accepted
SQLite backup having different file bytes from its source despite exact
ordered-row parity, causing the frozen-evidence path to recompute. A
subsequent headless UI request used the populated result and rendered all 12
rows. This cold-start delay is recorded as a performance limitation, not
hidden as a pass or treated as data corruption.

There were no non-loopback requests, page exceptions or unexpected request
failures. The observed HTTP/console errors were expected: two 403 responses
because the explicitly disabled portfolio read remains gated, and one 404
for an unsaved position detail. No operational ledger or broker route was
mutated.

## PB01 and morning-report compatibility

No validated native portfolio snapshot was available. The Project B
read-only flag remains off, and the guarded endpoint returned 403 as
designed. The existing PB01 dashboard/report source architecture was not
changed.

A no-send morning-report preview was generated at
`runtime/daily-report/2026-12-08-20261209T051107119633`. It rendered with
portfolio status **unavailable** and did not invent account value, cash,
positions or working orders. The delivery-state hash and last-delivery
record remained unchanged; the existing scheduled task remains intact.
This confirms report rendering with a missing portfolio section, not native
portfolio connectivity.

## Changed files and verification

The activated code payload is the exact 51-file inventory in the
[candidate result](PROJECT_B_M6_RELEASE_CANDIDATE_RESULT_2026-12-09.md).
This activation record and the status updates are documentation-only. No
code regression suite was rerun during activation because the accepted code
payload was unchanged; the final accepted evidence remains **2,483 passed,
five skipped**, and **54 protected artifacts passed**. Operational browser
checks were run separately as recorded above.

This report is linked from the [canonical recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md),
[M6 acceptance record](M6_ACCEPTANCE.md), [milestone disposition](../project_b/recovery/PROJECT_B_MILESTONE_DISPOSITION.md),
and [release procedure](PROJECT_B_M6_INTEGRATED_RELEASE_PROCEDURE_2026-12-09.md).

## Single next executable task

When the existing authorized collector and normal market session next permit,
perform one bounded read-only native verification of fresh ALSI/ALMI
five-minute collection and, only if the existing provider has already
produced a validated snapshot, verify the shared PB01 snapshot fields and
freshness. Do not start or restart a collector, request another login, enable
Project B snapshot reads before validation, or perform broker actions. Keep
historical data labelled as historical.
