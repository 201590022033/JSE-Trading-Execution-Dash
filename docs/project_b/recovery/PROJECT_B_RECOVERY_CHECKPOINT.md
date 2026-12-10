# Current Project B recovery checkpoint — 10 December 2026

## 10 December 2026, 11:41 SAST — scheduled retry blocked by daily limit

The collector PID 6472 exited with lifecycle `COLLECTOR_ERROR` /
`TargetClosedError` at 11:33:28 SAST, stage `serve chart requests`, exit
code 1. This is not the documented `SETUP_INCOMPLETE` graceful legacy exit.
The installed maintenance command was not run and no maintenance marker was
written.

At 11:35:01 the existing supervisor observed owner `FREE`, heartbeat
`MISSING`, and recorded `START_REQUIRED`; it launched through the normal
setup path. The new collector PID 6160 reached `STARTING` / `open dedicated
browser`, authentication `UNVERIFIED`, then exited at 11:37:03 SAST with
`COLLECTOR_ERROR` / `TargetClosedError` at stage `OST launch`. The bounded
startup log displayed a sign-in prompt; no credentials were entered. At
11:37:12 the process was absent, heartbeat missing, UUID queue empty, and
maintenance marker absent. At the 11:40:40 scheduled invocation, the supervisor
receipt reported `DAILY_ATTEMPT_LIMIT` (checked at 11:40:01): owner `FREE`,
heartbeat `MISSING`, authentication `UNVERIFIED`; it did not launch another
collector. The process remains absent, the lifecycle remains the failed PID
6160 `OST launch` exit, and the UUID queue is empty. Task Scheduler result 0
means the supervisor ran, not that a collector started.

The on-disk/published release remains `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`.
Runtime activation and normal authentication are **not verified**. No native
bars, equity continuity, chart/hypothesis refresh, or validated PB01 snapshot
is established. The last portfolio result remains
`UNAVAILABLE` / `VIEWPOINT_WORKSHEET_STATE_UNKNOWN`; research remains
unavailable after `OST_EXPORTS_EXPIRED`. M6 remains open.

**Single next executable action:** restore normal authentication once in the
existing dedicated OST/ViewPoint browser profile, without creating a competing
session; then let one existing scheduled supervisor run verify authenticated
startup and a fresh heartbeat. Do not run maintenance against this
`COLLECTOR_ERROR` lifecycle or change the schedule.

## 10 December 2026, 11:26 SAST — no permitted automatic legacy shutdown

The published operational revision remains
`9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`; the live collector remains PID
6472 with the pre-promotion `20a7390` code in memory. The process chain is
PowerShell PID 14968 running `scripts\setup_viewpoint_collector.ps1` →
venv Python PID 32032 → collector PID 6472. The 11:25:01 supervisor event
reports `OWNER_RUNNING` and a fresh heartbeat; the lifecycle is
`PANEL_VERIFIED`, authentication remains verified-at-startup only, and one
UUID request was pending at 11:26. This is not a safe idle boundary. The
supervisor task remains Ready (11:25:25 result 0; next run 11:30:30).

The existing setup script only launches the collector module. The existing
maintenance command writes a marker and waits for release; a pre-marker
collector cannot read it. Its implementation requires the legacy owner to
already be released before resuming through the supervisor. No service stop,
shutdown endpoint, or in-process signal handler is provided by this launcher
path. The scheduled supervisor monitors/starts the owner; it does not stop
the running legacy process. The approved Computer Use path rejects access to
the PowerShell console. Sending a console control event would simulate the
prohibited Ctrl+C input; force termination is not permitted. Therefore
autonomous graceful exit is unsupported under the current restrictions.

The 11:00 native automatic receipts remain unsuccessful: both
`ALSI-DEC26.EDM` and `ALSIMN-DEC26.EDM` returned `REQUEST_UNAVAILABLE` at
`verify five minute symbol` / `TimeoutError`, with no completed bars. The
10:59:43 SAST portfolio attempt is `UNAVAILABLE` /
`VIEWPOINT_WORKSHEET_STATE_UNKNOWN`. Current research remains unavailable
after `OST_EXPORTS_EXPIRED`; no account values or fresh research inputs were
validated. M6 remains open.

**Single next executable action:** after the UUID request queue is empty at
a fresh check, the owner must send **Ctrl+C once** in the dedicated PowerShell
console for PID 14968. Verify the documented graceful legacy-exit lifecycle,
absent PID and heartbeat, free owner lock, and empty unresolved queue; then
run once from operational master:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\maintain_viewpoint_collector.ps1
```

No automatic route can perform that console action without violating the
computer-use restriction. Do not log in, open another broker session, or
terminate a process.

## 10 December 2026, 11:03 SAST — scheduled native cycle still fails on old process

The selective release is on operational master and published at
`9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`; the recovery evidence is
published at `0efbcbfdf583ac35c57326621be945cd4576d2a1`. The verified
`20a7390` rollback bundle and SHA-256 are recorded below. No process or
database transition occurred.

The 11:00 SAST supervisor event reports `OWNER_RUNNING`, owner `RUNNING`,
heartbeat `FRESH`, lifecycle `PANEL_VERIFIED`, PID 6472, and authentication
verified at startup only. The bounded 11:03:40 probe found a 0.5-second
heartbeat and zero unresolved UUID requests. The automatic futures receipt
for `ALSI-DEC26.EDM` and `ALSIMN-DEC26.EDM` reports
`REQUEST_UNAVAILABLE` for both at `verify five minute symbol` with
`TimeoutError`; no completed bars were reported and source-delay status
remains `UNVERIFIED`. The maintenance release remains only on disk: PID 6472
is still running the pre-promotion `20a7390` code in memory.

The latest portfolio snapshot attempt is 10:59:43 SAST:
`UNAVAILABLE`, reason `VIEWPOINT_WORKSHEET_STATE_UNKNOWN`, freshness
`UNAVAILABLE`; no account values were validated. The Task Scheduler result
was 0 at 11:00, with the next run at 11:05:05; the supervisor event, not the
exit code, is the ownership evidence. Current research remains unavailable
after `OST_EXPORTS_EXPIRED`; 30 October data remains historical. M6 remains
open.

The approved Computer Use path rejects access to the dedicated PowerShell
console. No key, process control, browser interaction, or restart was sent.

**Single next executable action:** at a fresh idle boundary, the owner should
focus the dedicated PowerShell console for PID 14968 (running
`scripts\setup_viewpoint_collector.ps1`, parent of collector PID 6472) and
press **Ctrl+C once**. First confirm no UUID-named request is pending. Proceed
only after lifecycle `EXITED` / `SETUP_INCOMPLETE`, exit code 1, null error,
serving stage, startup-authentication evidence, absent PID and heartbeat,
and a free owner lock. Then run once from operational master:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\maintain_viewpoint_collector.ps1
```

Stop on any failed gate; do not log in or create another broker session. See
the [collector recovery result](../../m6/PROJECT_B_M6_COLLECTOR_RECOVERY_RESULT_2026-12-10.md).

## 10 December 2026, 10:58 SAST — release promoted; legacy transition awaits owner

The reviewed selective payload was fast-forwarded into the operational
checkout: operational `master` is now
`9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`, from `20a7390400f1abb7a364fbfc366d3ef45aa81b6c`.
Before promotion, a complete-history rollback bundle of `20a7390` was created
and verified at
`%LOCALAPPDATA%\JSE-M6-activation\20261210T1053SAST-collector-release\operational-master-20a7390.bundle`;
SHA-256:
`79A60A53020652A56CBF1380C9959DEA09367480ABAD5B61D029DFBBAD9246E8`.
The change is code/tests/docs only; no runtime store, database, schedule,
dashboard, profile, or broker data was changed. The accepted candidate
evidence remains 45 focused tests and 54/54 protected artifacts; unchanged
tests were not rerun.

The collector was not restarted. The current process chain is PowerShell PID
14968 (`scripts\setup_viewpoint_collector.ps1`) → venv Python PID 32032 →
Python 3.12 collector PID 6472. PID 6472 remains `PANEL_VERIFIED` at
`serve chart requests`; its in-memory code is still the pre-promotion
`20a7390` revision. At the final bounded probe, the latest persisted
supervisor event (10:55:08 SAST) reported `OWNER_RUNNING`, owner lock
`RUNNING`, heartbeat `FRESH`, and startup authentication evidence
`VIEWPOINT_PANEL_VERIFIED_AT_STARTUP` (not re-read). The heartbeat was about
0.2 seconds old and there were zero unresolved UUID-named requests. The two
`*-auto-status.json` files are status records, not queued requests.
Task Scheduler separately reported Ready, last run 10:55:55 SAST/result 0,
next run 11:00:00; the result code alone is not treated as proof of startup.

The approved Computer Use path rejected binding the PowerShell console under
its built-in safety policy. No console input, process control, browser
interaction, or restart was attempted. The on-disk release is installed;
runtime activation and native verification are not complete. Fresh
ALSI/ALMI, equity, chart/hypothesis, and PB01 observations remain unverified.
Current research remains unavailable after `OST_EXPORTS_EXPIRED`; 30 October
data remains historical. M6 remains open.

**Single next executable action:** at the confirmed idle boundary, the owner
should focus the dedicated PowerShell console for PID 14968 (the console
running `scripts\setup_viewpoint_collector.ps1`, parent of collector PID
6472) and press **Ctrl+C once**. Proceed only after lifecycle records
`EXITED`, `exit_reason=SETUP_INCOMPLETE`, `exit_code=1`, `error_type=null`,
serving stage, and startup-authentication evidence; PID 6472 is absent, the
heartbeat is `MISSING`, the collector lock is free, and no unresolved
32-hex `.json` request remains. Then run once from the operational checkout:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\maintain_viewpoint_collector.ps1
```

Stop on any failed gate. Do not log in, open another broker session, or
terminate a process. See the [collector recovery result](../../m6/PROJECT_B_M6_COLLECTOR_RECOVERY_RESULT_2026-12-10.md)
and [M6 acceptance](../../m6/M6_ACCEPTANCE.md).

## 10 December 2026, 10:40 SAST — legacy collector bootstrap tested

The bounded operational check at 10:40 SAST still identifies PID 6472 as the
ViewPoint collector: lifecycle `PANEL_VERIFIED`, authentication verified at
startup, supervisor `OWNER_RUNNING`, fresh heartbeat, and zero unresolved
requests. No operational file, process, Edge session, database, or schedule
was changed. The 10:29 portfolio result remains
`UNAVAILABLE` / `VIEWPOINT_WORKSHEET_STATE_UNKNOWN`; no native values were
validated.
The dedicated collector console was not accessible through the approved
computer-use path, so no console keystroke, control event, or process
termination was attempted.
The operational checkout remains clean at
`20a7390400f1abb7a364fbfc366d3ef45aa81b6c`; the maintenance script is not
installed there and the candidate is not operationally activated.

The collector predates the maintenance marker and cannot release itself when
that marker is written. The bootstrap now allows one supervisor restart only
after a separately verified graceful legacy exit: exited lifecycle from its
request-serving stage, expected prior panel verification, process ID absent,
heartbeat removed, no unresolved request files, and normal cooldown/daily
attempt gates. Until that release is explicitly recorded, the scheduled
supervisor will not turn the legacy exit into an automatic restart. The
restart does not trigger an OST login.

Recovery commits are `4197181f3a9de2de5d55d0812fac440fc23bb2ea` and
`2f7ee1818c65de3a663a591b04e1c78e57154b25`; selective-candidate commits are
`8bb465cd64fb18958242b4bcbdc95ec75f517632` and
`dc311c520ad9166852fd564453e30742b6dec442`. The final candidate passes
**45 focused collector, supervisor, and synthetic browser tests**. Its
protected-artifact check passed **54/54**; syntax compilation and
`git diff --check` passed. No full suite was repeated.

Navigation and synthetic-browser implementation is complete. Operational
activation, fresh native ALSI/ALMI and equity collection, chart refresh,
hypothesis consumption, and a validated PB01 snapshot remain unverified.
Research is still unavailable after `OST_EXPORTS_EXPIRED`; the 30 October
dataset remains historical. M6 remains open.

**Single next executable action:** execute the selective activation
procedure: promote only candidate `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`
to the clean operational checkout, gracefully exit only the legacy collector
from its dedicated console at an idle boundary, then run the installed
maintenance script once. It rechecks ownership, heartbeat, queue, process
identity, cooldown, profile and startup.

## 10 December 2026, 10:27 SAST — navigation and maintenance package tested

The latest operational check still identifies one collector owner, process
6472: supervisor `OWNER_RUNNING`, lifecycle `PANEL_VERIFIED`, heartbeat age
0.3 seconds, and no queued requests. The automatic portfolio attempt at
10:24:41 SAST remains `UNAVAILABLE` / `VIEWPOINT_WORKSHEET_STATE_UNKNOWN`;
the snapshot contains no validated account, balance, position, order or P&L
fields. Operational code remains at `20a7390`; no activation has yet been
attempted.

The recovery candidate now clears the accessible Security Search field with
focused `Control+A`/`Backspace` and verifies it is empty; it confirms the
exact selected symbol before verifying the five-minute chart and selecting
`5 Min` for futures. Original worksheet detection uses selected-tab metadata
or a unique visible configured chart, and portfolio navigation restores that
worksheet. The maintenance path now atomically closes request admission,
drains requests already accepted, releases the verified owner, and restarts
once through the existing supervisor. It does not force-stop a process or
perform an OST login.

**43 targeted collector, supervisor-maintenance and synthetic browser tests
passed.** Synthetic browser assertions include the isolated portfolio states
and browser diagnostics; this is not native broker evidence. The operational
collector has not loaded the candidate, so ALSI/ALMI current bars, equity
continuity, portfolio values, dashboard refresh and hypothesis consumption
remain unverified. Current research remains unavailable after the scheduled
producer returned `OST_EXPORTS_EXPIRED`; retained 30 October research remains
historical, not current. M6 remains open.

**Single next executable action:** prepare the reviewed selective payload on
the clean `20a7390` operational baseline, then use the bounded collector
maintenance command once and verify one native collection cycle.

## 10 December 2026, 09:39 SAST — native collector request failures

The latest supervisor receipt (09:35:01 SAST) reports `OWNER_RUNNING` with a
fresh heartbeat. Lifecycle remains `PANEL_VERIFIED`, process 6472, with the
ViewPoint panel verified at startup. This is not a startup or authentication
failure, and no restart, login, competing browser, or broker action was made.

The latest automatic futures receipt (09:37:14 SAST) reports
`REQUEST_UNAVAILABLE` for both configured contracts. `ALSI-DEC26.EDM` times
out at `clear security search`; `ALSIMN-DEC26.EDM` times out while verifying
the exact five-minute symbol. The latter is consistent with the last
read-only chart observation showing a 30-minute ALSIMN chart. The existing
futures exporter verified a five-minute chart but did not select that
periodicity after selecting a symbol. A focused correction now selects `5
Min` for a futures export when the requested five-minute chart is not
visible. All 19 tests in `test_viewpoint_collector.py` pass.

This correction exists only on the recovery branch and is not loaded by the
operational collector. The existing supervisor returns `OWNER_RUNNING` for
the live owner and has no stop/reload action; changing or closing its
dedicated authenticated browser would risk the current session. Therefore
the correction was not selectively deployed or activated.

Read-only inspection of the isolated futures store found one 10 December
capture for `ALSIMN-DEC26.EDM`, expiry 17 December, five-minute interval:
13 source rows, 11 replay-eligible. Its latest source interval is
08:50-08:55 SAST and acquisition was 09:09:46 SAST, 14m46s after interval
completion. The receipt explicitly labels it a historical capture with
live-versus-delayed status unknown and `execution_ready=false`; it is not
claimed as fresh/live. No 10 December ALSI capture exists; its latest
successful status is from 8 December. The current-day equity intraday cache
contains no rows. Subsequent futures requests failed, so sustained
collection, dashboard chart refresh, and hypothesis consumption are
unverified.

The 09:34:38 SAST portfolio attempt is `UNAVAILABLE` with
`VIEWPOINT_WORKSHEET_STATE_UNKNOWN`; the shared snapshot has no validated
account, position, order, or balance data. The 08:00 report was already sent;
no duplicate email or preview was generated. The 07:30:30 daily producer
returned `OST_EXPORTS_EXPIRED`; the retained 30 October research remains
historical, not current.

**Disposition:** the five-minute interval correction is implemented and
focused-tested in recovery; operational activation, fresh native collection,
current research, and PB01 remain incomplete. M6 remains open.

**Single next executable action:** after the dedicated collector releases
its owner lock without interrupting the authenticated session, selectively
deploy the tested recovery revision, start it once through the existing
supervisor, and inspect one bounded futures/portfolio request cycle. Do not
start a competing collector or infer current data from the retained capture.

## 10 December 2026, 09:20 SAST — local daily research handoff activated

The existing 07:30:30 daily refresh ran before activation and returned result
`2` (`OST_EXPORTS_EXPIRED`). The 07:50:50 supervisor task returned `0`, but
the collector was still `STARTING`, with authentication `UNVERIFIED` and
heartbeat `MISSING`; no native data or PB01 snapshot was verified. The 08:00
report was delivered at 08:00:48 SAST, but the shared portfolio snapshot was
absent, so this receipt does not establish native portfolio fields. No
collector restart, new login, manual export, or additional email occurred.
The 07:58 portfolio priority is internal to the serialized collector and
remains unverified while collector authentication and heartbeat are missing.

The daily collector now has an opt-in handoff to the existing authenticated
dataset ingress at fixed loopback `127.0.0.1:5000`. The handoff is bounded to
2 MB and 10 seconds, disables proxy/environment trust and redirects, and
retains the existing ingestion validation, provenance, source clocks and
content-addressed deduplication. It does not enable Railway upload or alter
the scheduled task. Operational writes remain on `5433/trading`; retained
`55432/trading_local_20261015` remains read-only. The operational flag and
existing private token were configured only in ignored local environment
files; no secret is recorded here.
The dashboard and morning report continue to consume the same
`PortfolioSnapshotStore`; with no validated snapshot, the portfolio section
remained unavailable and did not block scheduled email delivery.

The focused handoff suite passed **47 tests**. The protected frozen-terminal
check exited successfully using a fresh headless Edge context and temporary
synthetic SQLite state: zero page/console errors, request failures, unexpected
HTTP errors, or external requests. The accepted futures-store SHA-256 was
identical before and after (`d0ea0d0a5b718e9a895b1060f9223bce1ac48af4a1ce3517bbbac036d052e9da`); the isolated server stopped and temporary store was removed.
`git diff --check` passed.

The one-file operational release is commit `20a7390400f1abb7a364fbfc366d3ef45aa81b6c`.
The dashboard was restarted through the existing guarded restart helper and
reported healthy on port 5000, loaded revision `20a7390`, `SHADOW`, and
operational database `5433/trading`. The dataset status remains `MISSING`:
the 07:30 failure preceded activation, so no eligible dataset has yet tested
the deployed route. The retained 30 October data remains explicitly
historical, not current. Native ALSI/ALMI collection, equity refresh, and
PB01 account fields remain unverified; the Project B snapshot-read gate stays
disabled. The scheduled report and supervisor were not changed.

**Disposition:** implementation and selective operational activation of the
local handoff are complete; synthetic/protected verification is complete;
native verification and current research availability are incomplete. M6
remains open.

**Single next executable action:** after the next naturally scheduled 07:30
refresh, inspect its one receipt and the operational swing-research status;
only if fresh eligible data is accepted, verify current research availability.
Do not manually rerun the producer or restart the collector.

See the concise [10 December handoff result](../../changes/2026-12-10-local-research-handoff.md).

## 9 December 2026, 19:20 SAST — scheduled-flow pre-run verification

The requested 10 December receipts do not exist yet: at 19:19 SAST the
07:30:30 daily refresh, 07:50:50 supervisor, and 08:00 report were still
future scheduled runs. Their tasks remain `Ready`. The last report run on 9 December completed with task result `0`; its delivery
receipt is `SENT` at 08:00 SAST. The portfolio snapshot is absent at the time
of this check, and the report source returns an unavailable portfolio section
when no snapshot is present; the delivery receipt does not verify native
portfolio fields. No extra preview or email was generated.

The live dashboard remains healthy on port 5000 at revision
`9dcc6afcd7eeb470fc0de8684d6b71bf23ef7d63`, in `SHADOW` on
`localhost:5433/trading`. The collector reports `EXITED`, broker
authentication `UNVERIFIED`, and heartbeat `MISSING`; no portfolio snapshot
exists. PB01's 07:58 SAST priority is implemented in the serialized
collector's internal queue, not as a separate scheduled task, and cannot be
confirmed operationally while the collector is exited. No collector restart
was attempted.

The 07:30 legacy task is still registered against
`trading-system-complete/scripts/collect_swing_data.py`; its 9 December
result was `2` (`OST_EXPORTS_EXPIRED`), and its next run is 10 December.
Its installer deliberately removes only `--upload` to disable cloud
delivery; the collector's configured upload destination is the external
Railway service. The task remains a local-only producer, not an obsolete
schedule, but no local handoff to the operational dashboard is configured.
Its `latest.json` is an OST dataset observed on 30 October, and the operational
5433 research status is `WAITING_FOR_LOCAL_DATA` / `MISSING`. The separate
55432 reader still exposes the 30 October dataset as historical and not
current. Re-enabling `--upload` would send data to Railway, while redirecting
the task or writing to 55432 would violate the established boundaries; no
such change was made. Fresh eligible inputs, current futures/equity
collection, and native PB01 remain unverified.

**Single next executable action:** after the 10 December scheduled runs,
inspect one bounded set of the 07:30, 07:50:50, 07:58 internal-priority and
08:00 receipts; verify native collection and the shared snapshot only if the
existing collector authenticates normally and produces them. Do not manually
restart the collector, resend the report, or fetch data from the external
upload target.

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

## 9 December 2026, 18:00 SAST — retained research reader and activation boundary

The recovery branch now implements a narrowly scoped reader for
`localhost:55432/trading_local_20261015`. The dashboard's operational learning
and paper source remains `localhost:5433/trading`; paper and historical
research results are labelled separately and are never summed across the two
databases. The reader validates the exact loopback database identity, enforces
PostgreSQL `default_transaction_read_only=on` and a 3-second statement
timeout, and exposes only the paper-ledger reads used by the existing swing
research status. It does not initialize a repository, apply migrations, or
write to either database. Historical-source errors are isolated to the
research fields.

The projection was exercised with read-only connections to both configured
databases. It returned `LOCAL_DATA_RECEIVED` and
`HISTORICAL_NOT_CURRENT` for the retained dataset observed on 30 October 2026,
with source identity `localhost:55432/trading_local_20261015`. The current
supplemental research-input state remains `UNAVAILABLE`: its source receipts
are stale and the existing freshness gate correctly excludes them from
current inputs. The latest stored run is `AI_PROPOSAL_UNAVAILABLE_OR_REJECTED`
with `NO_COMPLETED_VALID_SAMPLES`; no current research, forecast skill, or
live data is claimed.

The reader, provenance/configuration tests, projection failure isolation, and
the previously tested OST launcher fallback passed **41 focused tests**.
Python compilation and `git diff --check` passed; the protected-artifact
check reported **54 checked, zero failures**. Development code commit
`dedd01db7974ccbaa1d9b35f90115f4b8178fd43` is pushed to
`project-b-m6-targeted-recovery-20261209`; the collector startup fix remains
preserved there as `eca60d71701c496954b726e754ede43e42713fae`.

The operational dashboard remains healthy in `SHADOW` on port 5000 and
`5433/trading`; loaded code revision is `f966eb801edcbcbf4b5b793902ce90b9dcab8af6`,
an ancestor of operational `master` `3557d1a47188b8adc5057ef1b9ba3b7395862048`
whose intervening changes are documentation only. Its data-freshness route
returned HTTP 200 with stale cards. An Edge client was connected during the
controlled-transition check. Windows rejected two targeted console-group
control events (Win32 errors 203 and 87), so no signal reached the dashboard.
No application files were replaced, no process was terminated, and the
dashboard, collector, report, SENS, or supervisor task definitions were
changed.

A verified rollback bundle of operational `master` is preserved under
`%LOCALAPPDATA%\JSE-M6-activation\20261209T175754-retained-research-reader`;
its SHA-256 is
`B05B0E44C8EE36250C15B567D044793DFBDDEA0055CE167709F06CB861F4FAEA`.
Four task XML exports were also hashed and retained there. No database backup
was made because activation did not occur and all database checks were
read-only.

Native ALSI/ALMI collection, equity refresh, collector authentication and
native PB01 retrieval remain unverified. The supervisor remains scheduled
for 07:50 SAST on 10 December; the morning report remains scheduled for 08:00.
No login, email, or broker action occurred. Manual-only broker execution is
unchanged.

**Single next executable task:** at a safe transition with no active Edge
clients, perform a verified graceful stop of only the dashboard, selectively
promote the two tested recovery commits, restart once through the existing
dashboard task, and verify health plus the live learning projection. Do not
force-terminate the current dashboard or restart the collector.

## 9 December 2026 — runtime ownership reconciliation follow-up

Read-only process, launcher and scheduled-task tracing confirmed that the
port-5000 dashboard uses the operational source checkout through its
`trading-system-complete` junction, but runs in `RESEARCH` mode against the
separate PostgreSQL cluster on port 55432. The documented operational launcher
uses `SHADOW` mode and port 5433. The two PostgreSQL clusters have distinct
record lineages; neither was selected as authoritative, merged, or modified.
The dashboard, scheduled tasks, collector, browser sessions and email schedule
were not changed.

The M6 recovery branch now has an unactivated development-only runtime
diagnostic and launcher-validation change. Loopback `/health` adds sanitized
checkout/database and collector-state details; non-loopback health remains
unchanged. The isolated local dashboard/cycle launcher checks database
configuration, checkout/runtime-directory consistency and the loopback
listener. Dashboard startup verifies the connected local database read-only.
Focused tests passed **22/22** on Python 3.12.2; compilation and
`git diff --check` passed. The protected-artifact script could not run because
the accepted read-only futures store is absent from this isolated checkout;
the prior 54/54 result remains historical evidence and was not repeated by
copying or redirecting a runtime database.

The change is not operationally activated. No database or process ownership
was altered, and native futures/portfolio collection remains unverified.
The tested code and documentation are preserved by commit
`4d15d3bc37f1f4d9ec8391b374e82c7e2fd1050f`, pushed normally to
`project-b-m6-targeted-recovery-20261209`; this does not promote or activate
the change.

**Single next executable task:** establish the authorized owner and graceful
stop/restart procedure for port 5000; then plan a controlled activation of
this tested follow-up without changing either database lineage.

## 9 December 2026, 14:16 SAST — targeted supervisor recovery preserved

Prepared the focused supervisor/installer correction from operational baseline
`e2adb0cd0ac40afecca89890a9de6bab704ea69c`. Code commit
`cf762193834c69910c8f09f02fe0c1649381096a` contains only the supervisor,
scheduled-task installer and focused tests. Fourteen recovery tests and the
54-artifact protected check passed; Python compilation, PowerShell parsing,
`git diff --check` and the CIM repetition dry run also passed.

The existing task remains registered and unchanged. Its actual trigger is
07:50 SAST with five-minute repetition for ten hours; its next-run report is
07:50:50. The 07:30 equity-task exit code 2 was traced to expired OST exports,
not a confirmed collector defect.

The 14:16 process probe found port 5000 running `app.py` from the operational
checkout, but with a parent interpreter from `trading-system-complete/.venv`,
`APP_MODE=RESEARCH`, and a separate local database identity
`127.0.0.1:55432/trading_local_20261015`. The documented operational launcher
uses `APP_MODE=SHADOW` and `localhost:5433/trading`. The one-time dashboard
reload task is expired, and no live service/task owner or graceful stop
mechanism was found. This is not verified operational runtime. The process
was not terminated; no operational application or database files changed.

Operational activation is **not complete**. The operational branch remains
clean at `e2adb0cd0ac40afecca89890a9de6bab704ea69c`. The clean
`master` fast-forward, the M6 release-candidate branch and its annotated
operational checkpoint tag have been pushed. The targeted recovery branch is
also preserved separately on GitHub; none of those preservation actions
promote code beyond the existing operational commit.

The verified baseline Git bundle and existing supervisor-task XML are in
`%LOCALAPPDATA%\JSE-M6-activation\20261209T135442SAST-targeted-supervisor`;
hashes, runtime state, exact equity evidence, tests and limitations are in the
[targeted recovery result](../../m6/PROJECT_B_M6_TARGETED_SUPERVISOR_RECOVERY_RESULT_2026-12-09.md).

**Single next executable task:** establish the authorized service owner and
graceful-stop/restart command for port 5000, then use the documented operational
launcher and configuration. Do not terminate the isolated/research-configured
listener or start a competing dashboard/collector while its owner is unknown.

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
