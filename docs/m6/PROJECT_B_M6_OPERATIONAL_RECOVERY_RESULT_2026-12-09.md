# Project B M6 operational recovery result

## Current preservation and runtime status — 9 December 2026, 14:16 SAST

Operational `master` remains at
`e2adb0cd0ac40afecca89890a9de6bab704ea69c`; the exact targeted supervisor
correction has not been activated. The operational branch, annotated
checkpoint tag, existing development branch and selective M6 release-candidate
branch are preserved on GitHub. The targeted correction and updated report
are separately preserved on `project-b-m6-targeted-recovery-20261209` at
`1419d85251d361fe3e5e0114be441ac98a480b3d`.

The port 5000 listener (PID 18808; parent PID 23176) runs `app.py` from the
operational source checkout, but it does not use the documented operational
runtime configuration. Its parent uses `trading-system-complete/.venv`, its
reloader child is system Python 3.12.2, and it reports `APP_MODE=RESEARCH` with
database identity `127.0.0.1:55432/trading_local_20261015`. The operational
launcher is documented to set `APP_MODE=SHADOW` and use
`localhost:5433/trading`. Health returned HTTP 200 and PostgreSQL available.
No live service/task owner or graceful stop procedure was identified; the
listener was not terminated and no application or database files were changed.

The existing supervisor task is Ready on its five-minute schedule but has not
run. The source installer correction is not activated. Native ALSI/ALMI
collection, automatic refresh and PB01 retrieval remain unverified. The
separate equity task's prior exit code 2 was traced to expired OST exports.
There was no broker action or extra email send.

**Single next executable task:** establish the authorized process owner and
graceful-stop/restart command for port 5000, then transition to the documented
operational launcher/configuration before activating the prepared recovery.
See the [targeted supervisor recovery result](https://github.com/201590022033/JSE-Trading-Execution-Dash/blob/project-b-m6-targeted-recovery-20261209/docs/m6/PROJECT_B_M6_TARGETED_SUPERVISOR_RECOVERY_RESULT_2026-12-09.md)
and [canonical recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md).

## Exact recovery activation — 9 December 2026, 10:28 SAST

The authorized recovery commit `e2adb0cd0ac40afecca89890a9de6bab704ea69c`
is active on operational `master`, directly above rollback baseline
`f37b4e859d44bb31734227c805c3793554ce956a`. The operational worktree is
clean; no GitHub push or additional release candidate was created.

Pre-transition rollback evidence:

- The Git bundle
  `runtime/backups/project-b-m6-pre-activation-20261209T102122.bundle`
  verified and contains the baseline `master` history; SHA-256
  `964D66C71413E543BBF51957BFB0D4D8AC00AB251F037FBE0963D3AA128DFAAA`.
- The consistent SQLite backup
  `runtime/backups/project-b-futures-pre-activation-20261209T102122.sqlite3`
  passed `PRAGMA integrity_check` (`ok`) and contains 2,545
  `futures_source_bars` and 130 `futures_source_captures`; SHA-256
  `49aa73f0a31680aab8383e1fbda7c002c0fd7845aa5fa7ee4698badba4dc2371`.
  This matches the retained operational store; the source database was not
  modified or copied over another store.
- The already verified PostgreSQL dump from the earlier M6 activation remains
  at
  `%LOCALAPPDATA%\JSE-M6-activation\20261209T065432SAST\operational-trading-postgres.dump`
  (SHA-256
  `3990D66668106EFB0E08EFD9EA7EBC0F9681163C9F63E072B8C0BDEB15393DA6`).
  It predates the 08:00 report; it was retained, not restored. No new dump was
  made because this recovery changed no PostgreSQL schema or data and the
  completed release backup was not repeated.
- The prior manifest backup remains
  `runtime/backups/viewpoint-chart-targets-before-m6-targeted-recovery-20261209T0940.json`
  (SHA-256
  `445658A31632D0058DD64974B77BB6E7ACCB54CD13FD73A11E6B6FE3B25D9082`).
  The current manifest still points to the operational
  `runtime/project-b-audit/project_b_futures.sqlite3`.

The old dashboard owner was stopped at a no-client transition. The dashboard
was restarted once through `scripts/start_local_postgres.ps1`; port 5000
returns HTTP 200 with PostgreSQL `AVAILABLE`, `SHADOW` mode and
`live_execution=false`. The existing Strategy Radar monitor was not stopped
or reconfigured; its status endpoint returns HTTP 200, `worker_running=true`,
enabled state and a live lease. The separate service on port 5001 was left
untouched.

The scheduled task `JSE ViewPoint Collector Supervisor` is registered and
`Ready`. Its action is the operational
`.venv\Scripts\pythonw.exe -m application.strategy_radar.viewpoint_supervisor`,
working directory is the operational checkout, principal is the interactive
user at limited run level, duplicate instances are ignored, and execution is
bounded to two minutes. It is scheduled daily from 07:50 SAST, repeating
every five minutes for ten hours; its first run is 10 December at 07:50 SAST.
It has not run (`LastTaskResult=0x41303`), and installation did not launch the
collector.

The prepared installer could not be executed: its daily trigger has a null
`Repetition` object, so assigning `Repetition.Interval` fails. To complete
the authorized installation without changing the accepted commit, the same
task definition was registered using an explicit
`MSFT_TaskRepetitionPattern` CIM instance and its stored action, principal,
trigger and settings were verified. The installer defect remains for any
future reinstallation. The supervisor code also treats **any** `msedge.exe`
process as a blocker; that is broader than the required single-owner check and
can block on an unrelated Edge window.

No collector or supervisor process owns the session; the collector lock is
free, the dedicated profile exists but has no Edge process, and the heartbeat
is absent. The visible windows include `Online Trading and 5 more pages -
Personal` and a separate `IMAGEnet - DeRoux` window. Authentication of the
Personal session cannot be verified from the available diagnostics. No
browser was navigated, no profile was closed, and no competing collector was
started. Thus native collection is **not verified**: there are no fresh
ALSI/ALMI observations, operational persistence, chart/hypothesis refresh or
subsequent automatic-cycle evidence.

The native PB01 snapshot is absent, so no labelled account fields, positions
or working orders were available to verify. Project B snapshot reading stays
disabled. The 9 December 08:00 report task remains enabled with
`LastTaskResult=0`; its existing delivery receipt is `SENT`. No email was
resent. The separate `Trading System Local Swing Daily Data` task remains
registered and `Ready`, but its 07:30 run on the other
`trading-system-complete` checkout returned exit code `2` before this
activation. Equity collection therefore remains **unverified**; this task was
not changed or restarted.

Accepted recovery evidence is retained: 53 focused tests, 54 protected
artifacts, Python compilation and installer parsing passed before activation;
the accepted full-suite result remains 2,483 passed and five skipped. These
suites were not rerun. The accepted matrix result remains 20.937 seconds with
an unchanged result digest; no broker order, account change or email send
occurred. Historical observations remain historical, not live.

**Single next executable task:** inspect the first scheduled supervisor
receipt on 10 December at 07:50 SAST. If it launches after the specific
Personal broker session is relinquished, verify one bounded read-only native
cycle and its persisted source/timestamp; if it reports a blocker, record that
single reason and do not retry or close unrelated Edge windows. Keep PB01
reading disabled until a validated snapshot exists.

## Targeted recovery release preparation — 9 December 2026, 09:54 SAST

This is the preparation-time snapshot; the activation and current status are
recorded above.

The operational baseline remains clean at
`f37b4e859d44bb31734227c805c3793554ce956a`. The selective recovery candidate
is committed locally as `e2adb0cd0ac40afecca89890a9de6bab704ea69c` on
`project-b-m6-targeted-recovery-20261209`, directly based on that baseline.
No operational code was promoted or pushed.

The operational futures manifest has now been backed up and corrected. Its
target is
the operational checkout's `runtime/project-b-audit/project_b_futures.sqlite3`,
not the development checkout. The backup is
`runtime/backups/viewpoint-chart-targets-before-m6-targeted-recovery-20261209T0940.json`
with SHA-256
`445658A31632D0058DD64974B77BB6E7ACCB54CD13FD73A11E6B6FE3B25D9082`;
the corrected manifest SHA-256 is
`51D7E71C26E3CF09A88E5A946ED6D72608BF7B11409D3ECBFABDB03A6FC5132D`.
Operational and development database paths are distinct. Prior consistent
SQLite snapshot checks found `integrity=ok` and 2,545 bars / 130 capture
receipts in each store; no database was copied or changed in this package.

The candidate adds a bounded Task Scheduler supervisor for the existing
collector and its OS owner lock. It distinguishes Edge/process availability
from broker-panel verification, blocks launch while any Edge process is
present, logs lifecycle and heartbeat state, and limits retries to two per
SAST day with a 30-minute cooldown. Its installer targets the operational
checkout and Python environment but was not run and no task was registered.
At 09:54 SAST the operational dashboard remained running, Edge processes were
active, the collector heartbeat was absent, and the supervisor task was
absent. Replacing the collector code or installing the task now would cross
the release/session safety boundary; no active session was disturbed.

The final candidate also corrects the 17:30 SAST scheduler edge so the last
completed 17:25 five-minute bar remains eligible through its 20-second
completion grace, then stops scheduling. It retains the strict session
calendar, cross-checkout store guard, immutable provenance/record-ID caches,
and the ALMI missing-interval rule.

Validation on the candidate: **53 focused tests passed** (35 recovery,
scheduling, timeline, historical-evaluation and intraday tests; 18 existing
collector tests); the protected-artifact verifier passed **54/54**; Python
compilation, PowerShell installer parsing and `git diff --check` passed. The
previously accepted full regression (2,483 passed, five skipped) was not
rerun. No current futures
cycle, automatic refresh or native PB01 snapshot was verified. The 9 December
08:00 report remains `SENT`; no email was resent. No broker order or account
action occurred.

The selective candidate inventory is `application/strategy_radar/viewpoint_collector.py`,
`application/strategy_radar/viewpoint_export_coord.py`,
`application/strategy_radar/viewpoint_supervisor.py`, `intraday_data.py`,
`project_b_revision_timeline.py`,
`scripts/install_viewpoint_collector_supervisor.ps1`,
`test_hr11_data.py`, `test_project_b_revision_timeline.py`, and
`test_viewpoint_recovery.py`.

**Historical next action at 09:54 SAST:** activate the candidate and install
its supervisor after a safe transition. That activation was completed at
10:28 SAST; the current next action is recorded in the update above.

- **Operational observation:** 9 December 2026, 08:53-08:54 SAST
- **Operational HEAD:** `f37b4e859d44bb31734227c805c3793554ce956a`
- **Activated release payload:** `15155c95cd2ab5983c00aa72da67e104805b48ec`
- **Development HEAD:** `68c9f0aa6b5e2ee56642e86b625a457b08a4dd67`
- **Operational promotion or push:** none

## Current disposition

The exact tested recovery candidate is active on operational `master`, and
its supervisor task is installed but has not yet run. Dashboard and monitor
health are restored; native futures collection, automatic refresh, equity
success and native PB01 verification remain unverified. The
`Personal`-profile Online Trading window is the current specific session
dependency; the supervisor's any-Edge guard is an additional over-broad
limitation. The installer’s null-repetition defect is recorded above.
Project B snapshot reading remains disabled. No broker order preparation,
account action or email send occurred.

The operational futures-store SHA-256 remains
`49aa73f0a31680aab8383e1fbda7c002c0fd7845aa5fa7ee4698badba4dc2371`.

## Collector boundary and actual cause — 08:54 SAST, pre-activation

The following diagnostic details describe the pre-activation state. Manifest
correction and current operational status are recorded in the activation
section above.

At 08:53:45 SAST the ViewPoint request queue had no heartbeat. The latest
collection receipt was still `START_OST_SETUP`, written on 8 December at
14:56:40 UTC, with zero instrument results. The browser collector owner was
not running. The monitor was running independently: at 08:54:03 SAST it was
enabled at 300 seconds, its lease was valid through 08:57:03, its last check
was 08:50:48, it reported `CLOSED`, and it had no recorded error.

The established collector entrypoint is the manual
`scripts/setup_viewpoint_collector.ps1` launcher. No scheduled task or startup
trigger relaunches that browser owner, and the monitor is not a substitute for
it. The last collector log reached “ViewPoint chart verified” and then
recorded UI timeouts through 8 December 12:16; it contains no explicit exit
reason. The immediate failing boundary is therefore the missing owner and
heartbeat; the evidence does not establish a specific crash or exception.

The currently online ViewPoint page is in Edge's `Personal` profile. The
dedicated collector profile exists but has no running Edge owner. Starting
that profile while the other ViewPoint session is active risks a competing
broker session, so no startup or additional login was attempted. The monitor's
`CLOSED` status reflects its 09:00-17:00 cash-equity window; it does not prove
the derivatives market is closed.

## Findings and development repairs prepared before activation

### Futures storage target

The operational target manifest names the exact observed contracts
`ALSI-DEC26.EDM` and `ALSIMN-DEC26.EDM`, and enables automatic requests.
However, its absolute `isolated_store_path` resolves to the development
checkout's SQLite file, not the operational audit store. The existing
operational path validator only excluded the equity collector directory, so
an operational futures export could have been written into development if
the owner had been active. No such write occurred.

The development collector now rejects a configured store inside another
Git checkout with `ISOLATED_FUTURES_STORE_REQUIRED`; the owner loop logs that
specific configuration error. A focused regression test proves the scheduler
does not silently accept the cross-checkout path. This pre-activation finding was resolved at 09:40 by backing up and
correcting the operational manifest; the current target is recorded above.
No collection wrote to the wrong store before the correction.

### Derivatives session scheduling

The existing automatic slot function delegated to the cash monitor's
09:00-17:00 SAST window, despite the reviewed Project B derivatives session
being 08:30-17:30 SAST. This could omit the first and last half-hour of
eligible five-minute requests. Development now uses the existing reviewed
2026 session calendar with the derivatives window, waits for the 20-second
completed-bar grace, and does not schedule for unknown calendar dates.
Regression cases cover 08:35:19/08:35:20 SAST, the 17:30 close, closed days,
and an unknown calendar.

This code-level repair does not establish runtime refresh: the single browser
owner is still absent. No live futures cycle or subsequent automatic refresh
was observed.

### ALMI session-prefix gap

Read-only inspection of retained operational SQLite found eight ALMI captures
with rows around the 8 December session start. The retained sequence includes
08:30 and 08:35 SAST, then 08:45; the 08:40 interval is absent. The source rows
are labelled historical exports with original publication clocks unverified.
This is a genuine missing retained interval within the session, but available
evidence cannot determine whether no source row/trade existed or the export
omitted it. No interval was synthesized.

The replay session starts at 08:30, so this is not a session-boundary
selection error. `SESSION_PREFIX_HAS_GAP` correctly prevents opening-range
and VWAP hypotheses from treating the prefix as continuous. The issue remains
ALMI-local; ALSI and unrelated Project B functions are not globally gated.

### PB01 and morning report

The operational portfolio snapshot and `portfolio-auto-status.json` are
absent. Portfolio request scheduling runs inside the same browser-owner loop,
so no panel navigation, field parsing, validation or persistence boundary was
reached. Native account identity, labelled balances, positions and working
orders were not read. Project B's native snapshot reader remains disabled;
the existing PB01 integration was not disabled or changed.

The 9 December 08:00 email receipt was inspected read-only and records
`SENT` with its existing delivery digest. No email was resent. The existing
report therefore completed without a portfolio snapshot; its schedule and
duplicate-delivery protection were unchanged. The separate OST daily-data
task's prior result code `2` and independent public-source refresh remain as
recorded in the [native operational verification](PROJECT_B_M6_NATIVE_OPERATIONAL_VERIFICATION_RESULT_2026-12-09.md);
continued fresh equity collection was not newly verified.

## Matrix performance evidence retained from pre-activation verification

A consistent SQLite backup of the operational futures store passed
`PRAGMA integrity_check` and contained 130 captures and 2,545 normalized bars.
The first cProfile run of the existing cold evaluator took 163.516 seconds
under profiler instrumentation (122.9 million calls). Of that profiled time,
`select_revision_timeline` accounted for 119.405 seconds across 772
selections. Immutable `source_version` generation ran 1,716,976 times;
provenance construction ran 345,469 times; and `IntradayBar.record_id` ran
55,925 times, repeatedly serializing values that are immutable during one
evaluation.

Development now caches each immutable timeline source version and its
timestamp-formatted provenance payload, returning a fresh provenance
dictionary to callers, and caches each immutable bar record ID. These changes
preserve the existing as-of selection and source-clock logic. One unprofiled
cold evaluation on the same isolated copy completed in **20.937 seconds**,
with 5,592 evaluation rows, 36 summary rows and 2,043 provenance records.
Its deterministic result digest was unchanged from the pre-patch profiled
baseline: `e1d50dfeb8d81f723c285cca2b55afb39096a3a8e30daf2a0ec36ca2a1462503`.
The source-copy SHA-256 remained unchanged. The previous observed cold API
request exceeded 90 seconds; the new measurement is a separate unprofiled run,
not a direct timing comparison to the profiled baseline.

To check ordinary interaction during the cold calculation, a temporary
loopback-only threaded server used the isolated database copy and an empty
temporary manual-position store. The cold matrix GET returned HTTP 200 in
21.312 seconds; concurrent read-only chart and manual-position GETs returned
HTTP 200 in 21 ms and 3 ms. The server and temporary state were closed. No
synthetic position, trade, external request or operational data was created.

## Pre-activation verification and changed files

The pre-activation recovery investigation's focused command
`python -m unittest test_viewpoint_export_coord test_project_b_revision_timeline test_project_b_historical_evaluation test_hr11_data`
passed **51 tests** at that stage. The final candidate later passed 53 focused
tests, as recorded in the activation section above. The previously accepted full regression evidence
(2,483 passed, five skipped; 54 protected-artifact checks passed) was retained
and not rerun. No claim of live-data availability, trading profitability or
actual-account sizing readiness is made.

Development implementation and tests:

- `application/strategy_radar/viewpoint_collector.py`
- `application/strategy_radar/viewpoint_export_coord.py`
- `intraday_data.py`
- `project_b_revision_timeline.py`
- `test_viewpoint_export_coord.py`
- `test_project_b_revision_timeline.py`

Recovery records:

- `docs/m6/PROJECT_B_M6_OPERATIONAL_RECOVERY_RESULT_2026-12-09.md`
- `docs/m6/M6_ACCEPTANCE.md`
- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`

## Completion status and next action — 10:28 SAST

| Area | Status |
|---|---|
| Accepted M6 engineering | Complete |
| Synthetic integrated verification | Complete from accepted release evidence |
| Targeted recovery activation | Active at `e2adb0cd0ac40afecca89890a9de6bab704ea69c`; operational worktree clean |
| Supervisor task | Registered and Ready; first invocation is 10 December at 07:50 SAST; task has not run |
| Native futures collection and automatic refresh | Not verified; collector absent, heartbeat missing, visible Personal Online Trading session unverified |
| Native PB01 portfolio verification | Not verified; snapshot absent and Project B reader disabled |
| Equity collection | Not verified; independent 07:30 task returned exit code 2 before this activation |
| 9 December morning report | Sent normally; no resend |
| Actual-account sizing readiness | Not ready |
| Empirical strategy-performance validation | Not established |
| Formal M3/M4 acceptance | Open |
| Broker execution | Manual-only; no orders or account changes |

The next action is to inspect the first scheduled supervisor receipt once,
then verify a single native cycle only if it safely starts; see the activation
section at the top of this report.
