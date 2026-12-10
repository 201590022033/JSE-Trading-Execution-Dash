# Project B M6 collector recovery result — 10 December 2026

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

## Status and limitation

- **Implementation:** complete.
- **Synthetic browser verification:** complete.
- **Operational activation:** pending the one-time graceful release of the
  legacy collector from its dedicated console. Operational remains clean at
  `20a7390400f1abb7a364fbfc366d3ef45aa81b6c`; the maintenance script is not
  installed there.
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
