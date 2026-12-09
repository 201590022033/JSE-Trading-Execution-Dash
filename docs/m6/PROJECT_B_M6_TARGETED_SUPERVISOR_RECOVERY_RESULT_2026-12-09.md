# Project B M6 targeted supervisor recovery result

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

## Limitations and next action

Native ALSI/ALMI collection, automatic refresh, equity recovery and PB01 retrieval remain unverified. No native session was launched and no live snapshot was read. A temporary installer mock was not completed: host policy blocked direct script invocation, and inline invocation did not provide `$PSCmdlet`. No policy was changed and no task was modified. The actual installer must still be exercised twice after safe deployment. The code and this report are preserved on GitHub branch `project-b-m6-targeted-recovery-20261209`; this is separate from operational activation.

**Single next executable action:** establish the authorized process owner and graceful-stop/restart command for port 5000, then transition to the documented operational launcher and database configuration. Once the service window is safe, fast-forward the exact prepared candidate, run the same-task installer twice, and invoke the supervisor once. If normal authentication is unavailable, record that dependency without retrying.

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
