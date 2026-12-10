# Project B takeover result — 10 December 2026

## Package 4 — P03B worktree amalgamation review

**Time:** 13:07 SAST.

### Changed files

- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`: record branch ancestry, integrated features, excluded regressions, runtime state, and next action.
- This result file: add the package evidence.
- No code was ported from `codex/p03b-mtn-recovery`. Its original dirty worktree remains untouched.

### Verification and review

- The P03B branch tip is 26 commits behind `origin/master`; its worktree has six modified files.
- Current master already contains the retained native candle API and chart renderer, per-symbol partial receipts and checkpoints, the longer request window, blank-chart recovery, start-anchored monitor cadence, and native-candle integration test.
- Current checkout: `test_strategy_radar_intraday_integration.py` 14 passed; `test_strategy_radar_monitor.py` 14 passed; earlier collector/supervisor/dashboard-control suite 42 passed.
- A whole-branch merge would remove newer M6 collector/supervisor/dashboard/portfolio protections. The changed trade-plan endpoint also removes the instrument-eligibility check. These changes were excluded.
- Operational health at 13:07 SAST is `ok` on `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`, `SHADOW`, live execution false, database `localhost:5433/trading`. Collector auth is `UNVERIFIED`; heartbeat is `MISSING`. The 13:05:05 supervisor state remains `DAILY_ATTEMPT_LIMIT` while the task result is `0`. No operational change was made.

### Limitation

The stale worktree's historical code is not a safe merge base for current master. The native UI/API integration is covered by automated tests but has not had the requested real-browser visual check because both Playwright and the computer-use browser host are unavailable.

### Single next executable task

Trace the 10 December 07:30 swing-data task failure and Project B snapshot gates using redacted metadata and read-only queries, then decide whether any retained-input handoff fix is safe to promote.

## Package 3 — collector browser-close diagnostics

**Time:** 13:03 SAST.

### Changed files

- `application/strategy_radar/viewpoint_collector.py`: record page close, page crash, and context close events with UTC time, stage, event, process ID, sanitized allowlisted broker host, and cleanup state; preserve an original browser exception if `context.close()` also fails.
- `test_viewpoint_collector.py`: verify browser event records omit URL path, query, fragment, username, and credentials.
- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`: record package outcome and next action.

### Verification

- `.venv\Scripts\python.exe -B -m unittest -v test_viewpoint_collector.py test_viewpoint_supervisor.py test_dashboard_control.py`: 42 passed.
- Python compile check for `viewpoint_collector.py` and `git diff --check`: passed.
- Operational `/health` at 13:03 SAST remains `ok` on `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`, `SHADOW`, live execution false, database port 5433. Collector auth remains `UNVERIFIED`, heartbeat `MISSING`; candidate instrumentation is not deployed.

### Limitations

No new recovery was requested, so these events have not yet been observed in the live collector. If the OS terminates Edge without delivering a Playwright close/crash event, the actor may remain unknown. The `codex/p03b-mtn-recovery` worktree remains dirty and unchanged.

### Single next executable task

Review the six-file dirty P03B diff against current master and port only compatible, tested hunks into the takeover branch while preserving the original worktree.

## Package 2 — dashboard failed-collector recovery

**Time:** 12:59 SAST.

### Changed files

- `application/dashboard_control.py`: loopback-only status and recovery routes with host validation, same-origin checks, and a short-lived HttpOnly/SameSite CSRF cookie.
- `application/strategy_radar/viewpoint_supervisor.py`: sanitized collector status, one per-day operator recovery request, repeated safety checks at launch, request-queue preservation, and automatic-attempt count preservation.
- `application/strategy_radar/viewpoint_maintenance.py`: add bounded failed-recovery marker phases.
- `templates/dashboard.html` and `static/js/viewpoint-collector-control.js`: add the dashboard System-tab panel and its one-click request flow.
- `test_dashboard_control.py` and `test_viewpoint_supervisor.py`: route, CSRF, owner/profile/heartbeat/queue/cooldown, one-shot and counter-preservation checks.
- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`: update the current recovery status and next executable action.

### Verification

- `.venv\Scripts\python.exe -B -m unittest -v test_viewpoint_supervisor.py test_dashboard_control.py test_viewpoint_collector.py`: 41 passed.
- `node --check static\js\viewpoint-collector-control.js`: passed.
- Flask rendered `templates/dashboard.html` with HTTP 200 and included the new panel and script.
- `git diff --check` and Python compile checks: passed.
- Operational health at 12:59 SAST remains `ok`, master revision `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`, `SHADOW`, live execution false, database `localhost:5433/trading`. Collector auth is `UNVERIFIED`; heartbeat is `MISSING`. The candidate is not deployed.

### Limitations

Playwright is not installed in this checkout. The computer-use browser host returned unavailable; no browser tab was opened and no visual browser journey was completed. The dashboard and recovery API are covered by template and automated route tests only. No live recovery was requested, so native OST/ViewPoint authentication, collector ownership, fresh ALSI/ALMI/equity receipts, and PB01 remain unverified.

### Single next executable task

Add sanitized Edge/page-close and browser crash events to the collector lifecycle record, then promote the tested recovery path in a controlled release and use one authorized recovery request to verify whether the error repeats and prove owner/authentication/heartbeat state.

## Package 1 — supervisor diagnostics

**Time:** 12:41 SAST.

**Candidate:** `codex/project-b-takeover-20261210`, based on operational `master` `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`.

### Changed files

- `application/strategy_radar/viewpoint_supervisor.py`: launch the setup helper without creating a visible Windows console; report bounded blocked or failed supervisor outcomes to Task Scheduler with exit code 2.
- `test_viewpoint_supervisor.py`: five focused checks for console flags and task-result mapping.
- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`: current timestamped recovery checkpoint and next action.

### Verification

- `python -B -m unittest -v test_viewpoint_supervisor.py`: 5 passed.
- `git diff --check`: passed.
- Operational `GET /health` at 12:41 SAST returned `ok` on revision `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`, `SHADOW`, live execution disabled, and configured database `localhost:5433/trading`.
- Collector auth is `UNVERIFIED`; heartbeat is `MISSING`. Candidate code is not deployed and has not changed the operational runtime.
- At 12:42 SAST, the existing supervisor task had last run at 12:40:40 with result `0`, while its persisted state was `DAILY_ATTEMPT_LIMIT` with two automatic attempts. The exit-code fix therefore addresses a confirmed reporting mismatch.

### Limitations

Evidence shows two actual collector setup launches before the 10 December daily attempt limit, followed by limit-only checks with no further launches through 12:40 SAST. The exact cause of the collector's `TargetClosedError` is not established. The Windows Task Scheduler operational log is disabled, and the current run has not been retried. No fresh native futures, equity, or PB01 snapshot is verified.

### Single next executable task

Add and test a dashboard-visible, one-shot failed-collector recovery request. It must leave the automatic attempt count unchanged, require no active owner or heartbeat, reject a busy dedicated Edge profile or queued request, enforce one operator recovery per SAST day, and let the existing scheduled supervisor perform the launch.
