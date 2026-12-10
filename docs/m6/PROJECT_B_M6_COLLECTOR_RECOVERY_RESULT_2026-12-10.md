# Project B M6 collector recovery result — 10 December 2026

## 11:41 SAST — scheduled retry blocked by daily limit

The old collector PID 6472 exited at 11:33:28 SAST with
`COLLECTOR_ERROR` / `TargetClosedError`, exit code 1. The lifecycle did not
meet the required legacy-release condition (`SETUP_INCOMPLETE`, null error),
so the installed maintenance command was not run.

At 11:35:01 the existing scheduled supervisor saw the owner lock free and
heartbeat missing, then launched its normal setup path (launcher PID 62500,
collector PID 6160). The new process remained `STARTING` with authentication
`UNVERIFIED`; it exited at 11:37:03 during `OST launch` with
`TargetClosedError`. Its bounded startup log displayed a sign-in prompt; no
credentials were entered. At 11:37:12 the process and heartbeat were absent,
the UUID queue was empty, and no maintenance marker existed. The 11:35
scheduled-task result 0 did not indicate successful startup. At 11:40:40, the
next supervisor invocation recorded `DAILY_ATTEMPT_LIMIT` and did not launch
another collector. The process and heartbeat remain absent; authentication is
unverified and the UUID queue remains empty.

**Status:** implementation and synthetic verification remain complete.
Operational release is published, but runtime activation and normal
authentication are unverified. Fresh ALSI/ALMI bars, equity continuity,
dashboard chart refresh, hypothesis consumption and a validated PB01 snapshot
remain incomplete. Current research remains unavailable after
`OST_EXPORTS_EXPIRED`. M6 remains open.

**Single next executable action:** restore normal authentication once in the
existing dedicated OST/ViewPoint browser profile, without creating a competing
session; then let one existing scheduled supervisor run verify authenticated
startup and heartbeat. Do not call maintenance for the failed lifecycle or
alter the schedule.

## 11:26 SAST — automatic transition is unsupported under current restrictions

Operational master is published at
`9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`. The active chain remains
PowerShell PID 14968 (`setup_viewpoint_collector.ps1`) → venv Python PID
32032 → collector PID 6472. At 11:26 SAST, the latest supervisor event
(11:25:01) reported `OWNER_RUNNING`, fresh heartbeat and
`PANEL_VERIFIED`; authentication is verified only at startup. One UUID
request was pending, so no idle transition was attempted. The next scheduled
supervisor run is 11:30:30 SAST.

The launcher is a synchronous Python-module invocation; it exposes no
service stop command or shutdown endpoint. The running process predates the
maintenance marker and cannot read it. The installed maintenance command
waits for the legacy process to exit and intentionally does not signal or
terminate it. The supervisor task monitors/starts, not stops, the owner.
Computer Use rejected access to the PowerShell console; using a console
control event to send Ctrl+C would bypass that restriction, while forced
termination could strand ownership/browser state. No permitted autonomous
graceful exit path was found.

The 11:00 automatic ALSI/ALMI receipts both failed at
`verify five minute symbol` with `TimeoutError`; no completed bars were
recorded. The latest PB01 snapshot attempt is 10:59:43 SAST,
`UNAVAILABLE` / `VIEWPOINT_WORKSHEET_STATE_UNKNOWN`. No native portfolio
fields or fresh research inputs are verified. Research remains unavailable
after `OST_EXPORTS_EXPIRED`; M6 remains open.

**Single next executable action:** once a fresh check confirms the UUID
request queue is empty, the owner must press **Ctrl+C once** in the dedicated
PowerShell console for PID 14968. After confirming the expected graceful
legacy-exit lifecycle, absent PID/heartbeat, free lock and empty queue, run
once from operational master:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\maintain_viewpoint_collector.ps1
```

This is the only supported graceful path under the current restrictions; no
login, CSV download, second collector or forced process termination is
required.

## 11:03 SAST — scheduled cycle confirms candidate is not loaded

Operational master is published at
`9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`; recovery evidence is published
at `0efbcbfdf583ac35c57326621be945cd4576d2a1`. The 11:00 supervisor event
still reports `OWNER_RUNNING`, fresh heartbeat and `PANEL_VERIFIED` for PID
6472. At 11:03:40 SAST, heartbeat age was 0.5 seconds and no unresolved
UUID-named request remained. PID 6472 was not restarted, so it is still
running pre-promotion `20a7390` code in memory.

The latest automatic futures receipt reports both
`ALSI-DEC26.EDM` and `ALSIMN-DEC26.EDM` as `REQUEST_UNAVAILABLE` at
`verify five minute symbol` (`TimeoutError`); no completed bars or verified
source-delay classification resulted. The latest PB01 snapshot attempt,
10:59:43 SAST, is `UNAVAILABLE` with
`VIEWPOINT_WORKSHEET_STATE_UNKNOWN`; no account values are validated.
Current research remains unavailable after `OST_EXPORTS_EXPIRED`; retained
30 October data is historical. M6 remains open.

The approved Computer Use path rejected the collector console. No console
input, process control, browser interaction or restart was attempted.

**Single next executable action:** at a fresh idle boundary, the owner should
focus PowerShell PID 14968 (`setup_viewpoint_collector.ps1`, parent of PID
6472) and press **Ctrl+C once**, but only when the unresolved UUID queue is
empty. Confirm the lifecycle, PID, heartbeat and lock indicate a verified
graceful legacy exit, then run once from operational master:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\maintain_viewpoint_collector.ps1
```

Stop on a failed gate. Do not retry authentication, log in, or create another
broker session.

## 10:58 SAST — selective payload promoted; runtime transition pending

Operational `master` was fast-forwarded from
`20a7390400f1abb7a364fbfc366d3ef45aa81b6c` to
`9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`. The pre-promotion rollback
bundle contains the complete `20a7390` history and passed Git bundle
verification; it is stored privately at
`%LOCALAPPDATA%\JSE-M6-activation\20261210T1053SAST-collector-release\operational-master-20a7390.bundle`
(SHA-256
`79A60A53020652A56CBF1380C9959DEA09367480ABAD5B61D029DFBBAD9246E8`).
The selective payload changes
`application/strategy_radar/viewpoint_collector.py`,
`application/strategy_radar/viewpoint_maintenance.py`,
`application/strategy_radar/viewpoint_supervisor.py`,
`scripts/maintain_viewpoint_collector.ps1`, the focused collector/browser/
recovery tests, and the M6 release/recovery records.

**Implementation:** complete; candidate evidence remains 45 focused tests,
54/54 protected artifacts, Python compilation, PowerShell parsing and
`git diff --check`. No code changed in this turn, so those suites were not
repeated.

**Operational status:** release files are on disk, but the live collector
still has the pre-promotion `20a7390` code in memory. The process chain is
PowerShell PID 14968 (`setup_viewpoint_collector.ps1`) → venv Python PID
32032 → collector PID 6472. The latest persisted supervisor event at 10:55:08
SAST reports `OWNER_RUNNING`, fresh heartbeat, owner `RUNNING`, and
authentication verified only at startup; the final probe found zero
unresolved UUID request files. Task Scheduler reported Ready, result 0, and
next run 11:00 SAST. The task result is not used as a substitute for the
supervisor event. Computer Use rejected access to the PowerShell console under
its built-in safety policy, so no key, browser input, process control or
restart was sent.

**Native verification:** incomplete. No fresh ALSI/ALMI or equity capture,
chart refresh, hypothesis consumption, or validated PB01 snapshot was
established. The last portfolio attempt remains
`UNAVAILABLE` / `VIEWPOINT_WORKSHEET_STATE_UNKNOWN`; current research remains
unavailable after `OST_EXPORTS_EXPIRED`. The 30 October dataset is historical.
M6 remains open.

**Single next executable action:** the owner should focus the dedicated
PowerShell console for PID 14968, press **Ctrl+C once** at a verified idle
boundary, and confirm the legacy-exit lifecycle, absent PID/heartbeat,
released lock, and empty unresolved UUID-request queue. Then run once from
operational master:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\maintain_viewpoint_collector.ps1
```

The console was inaccessible through the approved UI path; this is the one
owner action, not a request for another login or data export.

## Outcome

The legacy collector maintenance bootstrap is implemented and tested in the
isolated recovery branch and the selective release candidate. The operational
collector has **not** been restarted or replaced.

At 10:40 SAST, PID 6472 was still the expected collector with lifecycle
`PANEL_VERIFIED`, supervisor `OWNER_RUNNING`, fresh heartbeat, and zero
unresolved requests. Authentication was verified at startup; the broker page
was not re-read. The last portfolio result remains unavailable because the
worksheet state could not be identified.

## Implementation and evidence

The recovery code only resumes the old process after checking its lifecycle,
prior panel verification, process absence, heartbeat removal, empty unresolved
request queue, and supervisor cooldown/daily-start gates. An unconfirmed
legacy exit is blocked. The restart continues through the existing supervisor
and does not perform an OST login.

Changed implementation and test files:

- [`viewpoint_supervisor.py`](../../application/strategy_radar/viewpoint_supervisor.py)
- [`test_viewpoint_recovery.py`](../../test_viewpoint_recovery.py)

Updated operational records:

- [`PROJECT_B_RECOVERY_CHECKPOINT.md`](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md)
- [`M6_ACCEPTANCE.md`](./M6_ACCEPTANCE.md)
- [`PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md`](./PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md)
- [`PROJECT_B_M6_INTEGRATED_RELEASE_PROCEDURE_2026-12-09.md`](./PROJECT_B_M6_INTEGRATED_RELEASE_PROCEDURE_2026-12-09.md)

| Item | Result |
|---|---|
| Recovery commits | `4197181f3a9de2de5d55d0812fac440fc23bb2ea`, `2f7ee1818c65de3a663a591b04e1c78e57154b25` |
| Selective candidate commits | `8bb465cd64fb18958242b4bcbdc95ec75f517632`, `dc311c520ad9166852fd564453e30742b6dec442` |
| Focused collector/supervisor/browser tests | **45 passed** |
| Protected artifacts | **54 checked, zero failures** |
| Python compilation and `git diff --check` | Passed |
| Full test suite | Not repeated |

The candidate tests include isolated browser states; they do not prove native
broker navigation. No broker action, login, email send, database mutation, or
scheduled-task change occurred. The dedicated collector console was not
accessible through the approved computer-use path; no console input, control
event, or process termination was attempted.

## Status and limitation at 10:40 SAST

The status below is the 10:40 checkpoint and is superseded by the 10:58
operational promotion and runtime evidence above.

- **Implementation:** complete.
- **Synthetic browser verification:** complete.
- **Operational activation at 10:40:** pending. At that time, operational
  master was `20a7390400f1abb7a364fbfc366d3ef45aa81b6c` and the maintenance
  script was not installed. Current on-disk/runtime status is recorded above.
- **Native verification:** incomplete. Fresh ALSI/ALMI, equity continuity,
  chart refresh, hypothesis consumption, and validated PB01 remain unverified.
- **Current research:** unavailable after `OST_EXPORTS_EXPIRED`; retained
  30 October data remains historical, not current.
- **M6:** open.

## Single next executable action

Execute the selective activation procedure: promote only candidate
`9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7` to the clean operational
checkout, gracefully exit only the legacy collector from its dedicated
PowerShell console at a confirmed idle boundary, then run
`scripts\maintain_viewpoint_collector.ps1` once. The command fails closed
unless lifecycle, process, heartbeat, queue, profile, cooldown, and startup
checks pass. Do not force-stop the process or open another broker session.
