# Project B M6 targeted supervisor recovery result

## 10 December 2026, 09:20 SAST — daily research handoff follow-up

The 07:30 producer-to-dashboard gap is repaired in the existing collector:
an opt-in, authenticated POST to fixed loopback `127.0.0.1:5000` uses the
existing dataset-ingress validation, preserves source clocks/provenance, is
bounded to 2 MB and 10 seconds, rejects redirects, and disables proxy
environment inheritance. No Railway upload, scheduled-task change,
additional database, migration, or cross-database write was introduced.

The operational code commit is
`20a7390400f1abb7a364fbfc366d3ef45aa81b6c`. The dashboard was restarted
through the existing guarded procedure and is healthy on port 5000, loaded
revision `20a7390`, `SHADOW`, operational `5433/trading`. Private settings
remain in ignored local environment files. The 55432 retained reader remains
read-only and historical.

The 10 December 07:30:30 producer returned `OST_EXPORTS_EXPIRED` before
activation, so the new route has not yet received eligible fresh data and
operational research remains `MISSING`. The 07:50:50 task returned `0`, but
collector authentication is `UNVERIFIED` and heartbeat `MISSING`; native
futures/equity and PB01 remain unverified. The scheduled morning report was
sent normally at 08:00:48 with no validated portfolio snapshot. No collector
restart, login, manual export, broker action, or additional email occurred.
The 07:58 priority remains an unverified internal collector request.
Dashboard and morning report share `PortfolioSnapshotStore`; the absent
snapshot was rendered unavailable without blocking email delivery.

**Tests:** 47 focused tests passed. The protected frozen-terminal verifier
exited 0 with an unchanged source-store hash, no page/console/request/
external errors, and its temporary synthetic store removed. `git diff
--check` passed.

**Disposition:** the local handoff is implemented and operationally
activated; current research availability and native verification remain
incomplete; M6 stays open.

**Single next executable action:** after the next normal 07:30 run, inspect
one producer receipt and the operational research status; do not manually
retry.

## 9 December 2026, 18:30 SAST — deployed activation outcome

The previously tested OST startup fallback and read-only retained-research
reader are now operationally deployed. Public `master` is pushed at
`9dcc6afcd7eeb470fc0de8684d6b71bf23ef7d63`, which is also the revision
reported by the dashboard on port 5000. Health verifies operational
`SHADOW`, live execution disabled, and `localhost:5433/trading`.

The one-shot dashboard startup task was used for the authorized restart.
Because the old process lacked the new control API and its console group was
not controllable, a bounded preflight was followed by stopping only the
identified old dashboard wrapper/listener. The collector, monitor, Edge,
PostgreSQL and unrelated processes remained untouched. Subsequent controlled
restarts use `scripts/restart_dashboard.ps1`; its live `-WhatIf` status check,
protected-token idempotency, and five focused control tests passed.

The retained reader returns `AVAILABLE` from
`localhost:55432/trading_local_20261015` with `read_only=true`, but its latest
dataset is observed 30 October and `HISTORICAL_NOT_CURRENT`; current research
inputs remain unavailable. The scheduled 07:30 local refresh uses
`trading-system-complete/scripts/collect_swing_data.py`, last returned result
`2` (`OST_EXPORTS_EXPIRED`), and has no `--upload` argument. It does not update
the read-only 55432 store. The existing supervisor and 08:00 report schedules
remain intact. Native collector authentication, fresh ALSI/ALMI/equity
collection, and PB01 retrieval remain unverified; no collector restart, login,
email, database write, or broker action occurred.

The operational release rollback bundle was verified locally:
`9dcc6af` SHA-256
`808DF0123A4334241EB866EC62EE9015091A0F633563D7709013FBD9FFEF33AF`.
The 41 focused tests and 54 protected artifacts accepted earlier were not
repeated.

**Single next executable action:** after the 10 December 07:30 daily refresh
and 07:50:50 supervisor run, inspect one bounded set of receipts and verify
native data only if the existing collector authenticates normally. Do not
manually retry or request a new login.

## 9 December 2026, 18:00 SAST — read-only research integration implemented

**Status:** implementation, focused tests and a live read-only database
exercise are complete on the recovery branch. The collector correction and
research reader are **not activated on operational master**.

### Implemented

- The existing OST launcher correction is preserved as commit
  `eca60d71701c496954b726e754ede43e42713fae`. It retains the 2-second
  pointer-click bound and uses the existing focus/Enter fallback after a
  Playwright click timeout.
- Commit `dedd01db7974ccbaa1d9b35f90115f4b8178fd43` adds an explicit
  `RESEARCH_READONLY_DATABASE_URL` configuration derived only from the
  configured `.env` database identity when it is the local
  `55432/trading_local_20261015` store. It keeps `DATABASE_URL` from
  `.env.local` as operational `5433/trading`.
- `ReadOnlyResearchRepository` queries only the paper account, selected
  dataset/run records and their archive. It forces PostgreSQL
  `default_transaction_read_only=on`, validates `SHOW transaction_read_only`,
  limits connection and statement time, and performs no repository
  initialization, migration or write.
- The learning projection tags `OPERATIONAL_DATABASE` separately from
  `RETAINED_HISTORICAL_RESEARCH`, exposes the sanitized store identity and
  read-only status, and does not combine record counts. A historical-source
  failure makes only research fields unavailable; operational paper/learning
  status can still render.

Changed files in the recovery candidate:

- Collector fix: [`viewpoint_collector.py`](../../application/strategy_radar/viewpoint_collector.py)
  and [`test_viewpoint_recovery.py`](../../test_viewpoint_recovery.py).
- Research reader/config/projection: [`ai_config.py`](../../ai_config.py),
  [`learning_overview.py`](../../application/opportunities/learning_overview.py),
  [`retained_research_reader.py`](../../application/opportunities/retained_research_reader.py),
  [`test_ai_config.py`](../../test_ai_config.py),
  [`test_learning_overview.py`](../../test_learning_overview.py), and
  [`test_retained_research_reader.py`](../../test_retained_research_reader.py).
- Recovery records: this result, [M6 acceptance](M6_ACCEPTANCE.md),
  [operational activation result](PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md),
  and [canonical checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md).

### Verification

- **41 focused tests passed** across `test_viewpoint_recovery`,
  `test_learning_overview`, `test_retained_research_reader`,
  `test_ai_config`, `test_research_learning_api`, and
  `test_research_learning_ui`.
- Python compilation and `git diff --check` passed.
- Protected-artifact verification: **54 checked, zero failures**.
- A live combined projection used read-only sessions to 5433 and 55432.
  The retained dataset was retrieved with state `LOCAL_DATA_RECEIVED`,
  `data_state=HISTORICAL_NOT_CURRENT`, observed
  `2026-10-30T05:30:03.530288+00:00`. The current-input state remains
  `UNAVAILABLE` because the stored source receipts are stale; this is the
  existing freshness gate, not a missing database connection. The stored
  latest run is `AI_PROPOSAL_UNAVAILABLE_OR_REJECTED` with
  `NO_COMPLETED_VALID_SAMPLES`. No live research or forecasting claim is
  made.

### Operational status and release boundary

Operational master is still
`3557d1a47188b8adc5057ef1b9ba3b7395862048`; the active dashboard is healthy
in `SHADOW` on `5433/trading`, loaded code revision
`f966eb801edcbcbf4b5b793902ce90b9dcab8af6`, with live execution disabled.
The data-freshness endpoint returned HTTP 200 and marked retained cards stale.
The dashboard task, collector supervisor, 08:00 morning report and SENS task
remain unchanged; the supervisor's next run is 10 December at 07:50 SAST and
the report remains at 08:00.

Before replacement, a local rollback Git bundle of the clean `3557d1a`
baseline and four task XML definitions were created and verified. Bundle
SHA-256:
`B05B0E44C8EE36250C15B567D044793DFBDDEA0055CE167709F06CB861F4FAEA`.
All database queries were read-only, so no database backup or data change
was required.

The active dashboard had an Edge client connected. Two targeted Windows
console-group stop attempts were rejected (Win32 errors 203 and 87); no
control event was delivered. No process was killed and no operational source
file was replaced. Therefore the collector fix and read-only reader are
preserved on the development branch but not deployed. Native ALSI/ALMI,
equity collection, normal broker authentication and PB01 retrieval remain
unverified. No additional login, email, or broker action occurred.

**Single next executable task:** when no Edge client is connected, use a
verified graceful dashboard service transition, selectively promote only
`eca60d7` and `dedd01d`, restart via the existing `Trading System Local PC
Startup` task, and verify the live read-only projection and unchanged task
schedules. No collector restart or forced process termination.

## 9 December 2026, 16:41 SAST — collector startup and research-reader follow-up

**Status:** targeted startup repair and focused tests complete in development;
not activated operationally. Operational master is
`127c156827fdceeefc1f39365141e4ad7dc88e75`; activated code remains
`f966eb801edcbcbf4b5b793902ce90b9dcab8af6`. Development fix
`eca60d71701c496954b726e754ede43e42713fae` is on
`project-b-m6-targeted-recovery-20261209`.

The 15:53:29–15:53:57 SAST lifecycle receipt ended with stage `OST launch`,
`TimeoutError`, exit code 1, authentication `UNVERIFIED`; the supervisor
receipt recorded `START_REQUIRED`, collector lock `FREE`, unrelated Edge
present, and heartbeat missing. The startup log printed the sign-in prompt
before the error. In `setup()`, that prompt follows a successful browser
context launch and `page.goto(OST, wait_until='domcontentloaded')`. The
remaining locator action in `_wait_for_ost_launch` with an explicit Playwright
timeout was the visible, exact-name ViewPoint link's
`click(timeout=2000, no_wait_after=True)`. Its
timeout escaped instead of using the collector's existing keyboard fallback.
The receipt sanitizes the exception to `["timeout"]`, so the specific UI
actionability cause (for example, interception or instability) was not
retained. This is not evidence of an OST navigation/network failure or
confirmed authentication failure; the ViewPoint chart and broker
authentication were never verified.

The development fix routes that click through `_activate` with the same
2,000 ms pointer bound, then uses its existing focus/Enter fallback on a
Playwright click timeout. The development code changes are
[`viewpoint_collector.py`](../../application/strategy_radar/viewpoint_collector.py)
and [`test_viewpoint_recovery.py`](../../test_viewpoint_recovery.py); no
operational source files changed. A focused regression reproduced the timeout
at the launcher click before the fix and verified that keyboard activation
exposes a synthetic ViewPoint chart afterward. `python -m unittest
test_viewpoint_recovery -v` passed **15 tests** on Python 3.12.2; Python
compilation and `git diff --check` passed. No full suite or protected-artifact
check was repeated for this narrow change.

At 16:41 SAST, the installed task remained `Ready`; its last run was 15:53:53,
result `0x00000000`, and next run `10 December 2026 07:50:50 SAST`. No
collector process or heartbeat was present. The task was not manually
restarted. Native ALSI/ALMI collection, persistence, refresh, equity recovery,
normal authentication, and PB01 retrieval remain unverified. The 07:30
equity failure remains `OST_EXPORTS_EXPIRED`; no collection task was changed
or rerun.

One bounded loopback read-check at 16:41 SAST returned `/health` 200 in
`SHADOW` on `5433/trading`; `/api/v1/learning/overview` reported runtime
`LOCAL`, `data_state=MISSING`, `research_inputs=UNAVAILABLE`, and
`paper_state=WORKER_NOT_STARTED`. `/api/v1/data-freshness` was `AVAILABLE`
with no errors, and `/api/market-intelligence` was `AVAILABLE` with a
narrative and 19 source policies. These confirm the active 5433 dashboard
read paths, not access to 55432.

The local learning projection constructs `runtime_repository()` from the
active `DATABASE_URL`, which is 5433. No separate read-only reader to
`55432/trading_local_20261015` was found in the operational dashboard path;
the existing event-preparation selector does not provide that reverse
research read. The 55432 records remain preserved but are not exposed through
this dashboard projection. The smallest correction is a narrowly scoped,
explicit read-only research reader for the historical projection, keeping all
operational reads/writes on 5433 and making no cross-database writes,
migrations, merges, or overwrites. That integration was documented, not
implemented in this startup fix.

**Single next executable action:** inspect the next naturally scheduled
supervisor receipt once at/after 07:50:50 SAST on 10 December; do not manually
restart or request another login. If a normal authenticated ViewPoint panel
is verified, perform one bounded read-only check of fresh ALSI/ALMI persistence
and, only if a validated snapshot exists, the shared dashboard/report read.
See the [canonical recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md)
and [operational M6 result](PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md).

- **Date:** 9 December 2026, updated 14:16 SAST
- **Status:** implementation and focused offline verification complete; operational activation not performed
- **Operational baseline:** `e2adb0cd0ac40afecca89890a9de6bab704ea69c`
- **Prepared code commit:** `cf762193834c69910c8f09f02fe0c1649381096a`
- **Operational HEAD after work:** unchanged at `e2adb0cd0ac40afecca89890a9de6bab704ea69c`

## Dashboard source and ownership discovery

The port 5000 listener (PID 18808) and its parent (PID 23176) both have the
operational checkout as their working directory, so `app.py` resolves from
that checkout. The parent was invoked as `python app.py` using
`trading-system-complete/.venv`; its reloader child is system Python 3.12.2.
This identifies the source checkout but not the intended operational runtime:
the listener reports `APP_MODE=RESEARCH` and its redacted database identity is
`127.0.0.1:55432/trading_local_20261015`. The documented operational launcher
loads `.env.local`, sets `APP_MODE=SHADOW`, and its redacted database identity
is `localhost:5433/trading`. `/health` returned HTTP 200 and PostgreSQL
`AVAILABLE`, but does not expose a source commit.

No Windows service or current scheduled task owns port 5000. The only
dashboard-related task found is the expired one-time reload task from
27 November; it has no next run and is not the listener's current owner. The
reloader's initiating parent has exited. The listener is therefore confirmed
as an isolated/research-configured server using the operational source
checkout, not confirmed as the authorized operational dashboard. I did not
terminate it or replace operational files without an identified graceful
owner. No PostgreSQL or application data was changed.

## Changes prepared

The selective candidate contains only:

- [`application/strategy_radar/viewpoint_supervisor.py`](../../application/strategy_radar/viewpoint_supervisor.py)
- [`scripts/install_viewpoint_collector_supervisor.ps1`](../../scripts/install_viewpoint_collector_supervisor.ps1)
- [`test_viewpoint_recovery.py`](../../test_viewpoint_recovery.py)

The supervisor now permits unrelated Edge browsing, checks collector ownership and the dedicated profile, and treats possible broker windows as uncertain rather than authenticated. Authentication or panel-verification failure retains the existing bounded retry behavior and suppresses further attempts for that SAST day.

The installer uses the Task Scheduler CIM repetition pattern (`PT5M` for `PT10H`), updates the existing task in place, and leaves a correctly configured task unchanged. It preserves the existing task identity, principal and start-boundary date.

## Verification

- `python -m unittest test_viewpoint_recovery -v` — **14 passed**, exit code 0 (Python 3.8.10).
- Python compilation — passed, exit code 0.
- PowerShell parser validation — passed, exit code 0.
- Installer CIM repetition dry run — passed for five-minute interval, ten-hour duration and `StopAtDurationEnd=False`.
- `git diff --check` — passed, exit code 0.
- Protected-artifact verification — **54 checked, 0 failures**, exit code 0.
- Read-only browser classifier — `UNRELATED_EDGE_PRESENT`; collector lock — `FREE`.

The installed task was inspected without modification. It is `Ready`, uses the operational `.venv\Scripts\pythonw.exe`, runs as the interactive limited user, has a daily 07:50 SAST boundary, repeats every five minutes for ten hours, uses `StartWhenAvailable=True` and `IgnoreNew`, and has a two-minute execution limit. Its recorded next run is 07:50:50 SAST (50 seconds after the boundary); no random-delay field is present in the exported XML. Last result `0x41303` indicates the task has not run. The existing task also reports null battery-start/continue properties; the candidate installer will reconcile those on its first installation. Actual registration and a second live installation were not run.

## Operational state and activation boundary

The dashboard health endpoint returned HTTP 200, database `AVAILABLE`, mode `RESEARCH`, and `live_execution=False`; the point-in-time established-connection count was zero. Its listener was PID 18808, parent PID 23176, launched with a Python environment under `trading-system-complete`, rather than the documented operational launcher. No documented graceful service owner for that running process was identified. The collector and supervisor processes were absent, the dedicated profile lock was free, and the supervisor task remained `Ready`.

Under the existing selective release procedure, application files must not be replaced until the dashboard is gracefully stopped through its service owner. Because that owner could not be established, the dashboard was not stopped, the candidate was not fast-forwarded to operational `master`, the task installer was not deployed or run, and the supervisor was not invoked. No collector, browser, database, dashboard, monitor, schedule or email state was changed. No broker authentication or order action was attempted.

Pre-activation backup directory:
`%LOCALAPPDATA%\JSE-M6-activation\20261209T135442SAST-targeted-supervisor`;

- Operational baseline Git bundle SHA-256: `14045F788A31F7D4B7133D3AF26F4CF7FB478518DAC47252C642E4CF52558B98`
- Existing supervisor-task XML SHA-256: `35A1321135EC9B47CAB424F7A7F9E7B94D84051284B40B2D37993A7532E40D9C`
- The bundle verified and contains the complete `master` history through `e2adb0c`.
- No database backup was made because no database was changed.

## Equity collection finding

The known 07:30 equity-task result was exit code 2 with `OST_EXPORTS_EXPIRED`; Yahoo fallback was disabled. The exact `runtime/local-swing-data/ost-primary.json` input was last observed/acquired on 30 October 2026, and its five series' last bars were 29 October. The four-day freshness rule correctly rejected it. The evidence indicates expired source data, not a missing ViewPoint collector, authentication failure or a demonstrated code/configuration defect. No equity task was rerun or modified.

## Limitations and next action at the 14:16 checkpoint (historical)

Native ALSI/ALMI collection, automatic refresh, equity recovery and PB01 retrieval remain unverified. No native session was launched and no live snapshot was read. A temporary installer mock was not completed: host policy blocked direct script invocation, and inline invocation did not provide `$PSCmdlet`. No policy was changed and no task was modified. The actual installer must still be exercised twice after safe deployment. The code and this report are preserved on GitHub branch `project-b-m6-targeted-recovery-20261209`; this is separate from operational activation.

**Action recorded at that checkpoint:** establish the authorized process owner
and graceful-stop/restart command for port 5000, then transition to the
documented operational launcher and database configuration. This was
superseded by the later authorized operational activation; the 16:41 SAST
follow-up at the top of this report records the current next action.

## Runtime ownership reconciliation follow-up — 9 December 2026

Read-only process and launcher tracing confirmed that port 5000 runs the
operational source checkout through the `trading-system-complete` junction,
but uses `APP_MODE=RESEARCH` and the separate local PostgreSQL cluster on
port 55432. The documented operational launcher uses `APP_MODE=SHADOW` and
port 5433. Scheduled consumers are split across these clusters, and
record-key/content comparisons confirmed materially different lineages.
Neither cluster was designated authoritative, merged, or modified. The
dashboard and scheduled tasks were not restarted; collector, browser, broker,
and email state were untouched.

The recovery branch now contains an unactivated follow-up:

- Commit `4d15d3bc37f1f4d9ec8391b374e82c7e2fd1050f` was pushed normally to
  `project-b-m6-targeted-recovery-20261209`; this is development preservation,
  not operational activation.
- `application/runtime_identity.py` reports sanitized checkout, listener,
  database and collector lifecycle/heartbeat state.
- `app.py` adds those diagnostics only to loopback `/health` responses.
- `scripts/run_local_pc.py` validates isolated database configuration and
  runtime-directory identity before local dashboard/cycle startup, validates
  the configured loopback listener, and checks the connected database
  identity read-only before launching the dashboard.
- Focused health and local-launcher tests cover loopback scoping, sanitization,
  mismatched database rejection and the existing runtime tests.

Validation from this recovery checkout used Python 3.12.2. The targeted
`test_runtime_identity`, `test_railway_foundation` and `test_local_runtime`
modules passed **22/22**; Python compilation and `git diff --check` passed.
The checkout-specific virtual environment was unavailable. The protected
frozen-terminal check stopped before testing because its accepted read-only
futures store is absent from this isolated checkout. No runtime store was
copied or redirected; the previously accepted 54/54 protected-artifact result
remains historical evidence and was not rerun.

This follow-up is not in the operational runtime. The live dashboard's
configuration mismatch remains unresolved, and native futures and PB01
collection remain unverified. No credentials or private record contents were
added to the change.

**Single next executable action:** establish the authorized owner and graceful
stop/restart procedure for port 5000, then perform a controlled operational
transition only after verifying the exact launcher and database configuration.

## Operational activation follow-up — 9 December 2026, 15:53 SAST

The earlier activation boundary above was resolved by the later owner GO. The
tested installer correction is committed as
`aae16ff0504e7f0534ac666e0b26ba74d3042280` on this recovery branch. It was
pushed normally; remote branch `project-b-m6-targeted-recovery-20261209` now
points to that commit. The operational counterpart
`f966eb801edcbcbf4b5b793902ce90b9dcab8af6` was also pushed to `master`.

The prior port-5000 dashboard had zero established clients. Its console group
was verified to contain only its identified dashboard parent/child and the
temporary control helper. One graceful control event stopped that dashboard;
no Edge process was signalled. The existing `Trading System Local PC Startup`
task was changed in place to invoke the operational
`scripts/start_dashboard.ps1 -Background -JoinLocalMacroEvents`; its logon
trigger and interactive limited-user context were preserved. The post-change
task XML is backed up locally; no absolute user paths, credentials, or task
exports were committed.

The restarted dashboard `/health` returned 200 at 15:51 SAST with `SHADOW`,
`localhost:5433/trading`, operational revision
`f966eb801edcbcbf4b5b793902ce90b9dcab8af6`, and live execution disabled.
The installed collector supervisor remains one daily task at 07:50 SAST,
repeating `PT5M` for `PT10H`, using the operational `.venv`, dedicated Edge
profile, interactive limited-user context, `StartWhenAvailable`, `IgnoreNew`,
and `PT2M` execution limit. Two installer runs were idempotent and produced
identical task XML SHA-256
`2C3B03EC596D92F654C5E111B45136EA8F69FB303F42DC684B3F8517607D85B8`.

The single supervisor invocation at 15:53 SAST returned task result 0 and
recorded `START_REQUIRED`, owner lock `FREE`, `UNRELATED_EDGE_PRESENT`,
heartbeat `MISSING`, and authentication `UNVERIFIED`. The collector setup
exited with code 1 in `OST launch` with `TimeoutError` before authentication
or the ViewPoint panel was verified. No collector, task-created dedicated
Edge process, or heartbeat remains. The daily start limit is two with a
30-minute cooldown; no second manual start or login was attempted.

The read-only database comparison confirms per-lane authority, not a single
replacement: 5433 is the SHADOW/calendar/SENS-bridge store and 55432 remains
the local RESEARCH/radar history. Both have the same 27-table, six-migration
schema but divergent paper/narrative records. Neither was modified or merged.
The complete record counts, timestamp ranges, unique records, and database
recommendation are in the
[canonical recovery checkpoint](https://github.com/201590022033/JSE-Trading-Execution-Dash/blob/master/docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md)
and [operational activation result](https://github.com/201590022033/JSE-Trading-Execution-Dash/blob/master/docs/m6/PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md).

The 07:30 equity task's exit code 2 remains attributable to expired OST
exports (`OST_EXPORTS_EXPIRED`), not a demonstrated collector-code defect.
No equity task was rerun. No validated PB01 snapshot exists; the dashboard and
morning report share `PortfolioSnapshotStore`, the prior no-send preview
rendered unavailable, and the 08:00 task remains unchanged. No additional/test
email or broker action occurred.

**Status at the 15:53 checkpoint:** code implementation and focused offline verification are
complete; operational dashboard/installer activation is complete; native
collector authentication, fresh ALSI/ALMI persistence, automatic refresh,
equity recovery, and PB01 retrieval remain incomplete. The exact remaining
dependency was not yet known at that checkpoint. The later 16:41 update at
the top of this report identifies the timed-out ViewPoint launcher click;
normal authentication and panel verification are still pending.

**Next action recorded at 15:53:** inspect the next naturally scheduled
supervisor receipt after its cooldown. The later 16:41 check established that
the next run is 07:50:50 SAST on 10 December; the current next action is at the
top of this report. Do not trigger another manual start, request a login, or
perform broker actions.
