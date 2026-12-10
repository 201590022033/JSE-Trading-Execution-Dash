# Project B M6 integrated release procedure

**Status:** executed on 9 December 2026 under the owner's separate GO.
The [operational activation result](PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md)
records the transition and current runtime evidence. This procedure remains
the governing reference for its backups, safe transition and rollback steps;
it does not authorize repeating the activation.

## Controlled collector-only maintenance restart

The owner separately authorized a bounded maintenance restart for the existing
single ViewPoint collector on 10 December 2026. Use this only after installing
and reviewing the selective collector release in the operational checkout:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\maintain_viewpoint_collector.ps1
```

For a marker-aware running collector, the command requires the lifecycle PID
to match the running collector module, a fresh heartbeat, the held collector
owner lock, and no active supervisor cooldown or exhausted daily-start
allowance. It writes an atomic maintenance request; the collector finishes its
current serialized request, stops queue intake, records release, closes only
its own persistent browser context, and releases the OS owner lock. The
existing supervisor then checks the dedicated profile and starts that same
collector/profile once.

### One-time bootstrap for the pre-marker collector

The 10 December release is the first activation of this maintenance protocol.
The legacy in-memory collector cannot read the new marker, so the marker alone
cannot release its owner lock. At a confirmed idle boundary, gracefully exit
only the dedicated collector from its own PowerShell console; do not send a
process-control event to an unverified process and do not terminate it. Then
run the maintenance command above once from the operational checkout. It
accepts the legacy release only when the lifecycle records an exited
request-serving process with prior ViewPoint panel verification, the recorded
process ID no longer exists, the collector heartbeat is absent, and no
unresolved request files remain. Existing supervisor cooldown, daily-start,
profile-use and single-owner checks still apply. An unconfirmed exit is not
automatically restarted. Once the new collector is loaded, future
maintenance uses the marker-based graceful drain described above.

The startup path does not enter credentials or launch an OST login. If the
dedicated profile is still active, the restored panel cannot be verified, or
authentication is no longer available, startup fails closed and records the
state; do not start a competing broker session.

The drain is bounded to 120 seconds and startup verification to 60 seconds.
No force termination or automatic OST login is attempted. If the legacy owner has not been gracefully released, the dedicated profile
remains in use, or the restored ViewPoint panel is not authenticated, the
command returns a non-success status and records the exact state. Do not retry
repeatedly; preserve the profile and resume only through the existing scheduled
supervisor after investigating the recorded blocker. A successful exit
requires a new `PANEL_VERIFIED` lifecycle, fresh heartbeat, and verified
collector process identity.

Request admission and maintenance-marker updates share a separate short
process lock. The collector stops automatic scheduling after the maintenance
marker is set, rejects new API requests, and completes work already admitted
before releasing ownership. The supervisor's process-identity, cooldown,
profile and daily-attempt checks remain in force.

## Ongoing dashboard-only restart

For an authorized maintenance restart, use the existing operational checkout
and its one-shot `Trading System Local PC Startup` task. First run the
read-only preflight:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\restart_dashboard.ps1 -WhatIf
```

Confirm that the preflight leaves port 5000 and `/health` unchanged. Then, in
the approved maintenance window, run the same command without `-WhatIf`.
`restart_dashboard.ps1` refuses multiple listeners, wrong checkout or database
identity, a running dashboard-start/supervisor/report task, active monitor
work, queued/running Radar jobs, active same-user database transactions, or
active HTTP requests. It authenticates to loopback status/shutdown endpoints
using `X-Dashboard-Control-Token`, waits for the dashboard's bounded graceful
drain and port release, starts the existing task, and verifies the loaded
revision, `SHADOW`, and `5433/trading`. Idle keep-alive sockets and passive
browser tabs do not count as active requests. A failed gate or shutdown
timeout exits without terminating a process; do not work around it by killing
Edge, Python, the collector, monitor, PostgreSQL, or another task.

The startup launcher obtains the token through
[`get_dashboard_control_token.ps1`](../../scripts/get_dashboard_control_token.ps1).
The helper stores it only under
`%LOCALAPPDATA%\JSE-Dashboard-Control\dashboard-control.token`, protects the
directory and file ACLs, validates existing ACLs without resetting them, and
never logs the token. Do not copy it to `.env.local`, a report, or Git.

The 9 December first activation was a one-time bootstrap: the old dashboard
predated these endpoints. After the approved idle checks, only its positively
identified wrapper/listener were stopped and the existing startup task was
invoked. Future maintenance uses the authenticated graceful path above; an
ordinary open tab is not a permanent blocker. No scheduled task definition,
collector session, database, or email schedule is changed by this procedure.

## Release identifiers

- Operational rollback baseline: `a242c24ed34e2691d238e09270cacf2ac0e763a9`
- Release payload: `15155c95cd2ab5983c00aa72da67e104805b48ec`
- Payload commit is local and directly based on the rollback baseline. The
  accompanying documentation-only handoff update is a separate commit.
- Activated operational HEAD: `c6057e01b1ab0ba300d7d357433836a425664e71`
  (payload plus documentation-only handoff).
- Candidate branch: `project-b-m6-release-candidate-20261209`
- Full changed-file inventory: [M6 candidate result](PROJECT_B_M6_RELEASE_CANDIDATE_RESULT_2026-12-09.md)
- Current operational checkout:
  `C:\Users\Deon\Documents\GitHub\JSE-Trading-Execution-Dash`
- Candidate staging checkout:
  `C:\Users\Deon\Documents\GitHub\JSE-Trading-Execution-Dash-pb01-release`

The candidate is selective; it is not the development branch. At preparation
time operational `master` was clean at the rollback baseline. Recheck both
conditions at activation; stop if either differs.

The authorized activation has now completed. The pre-activation and
transition checklists below are retained as the record of the procedure
followed; refer to the activation result for its exact receipts and observed
runtime state.

## Required pre-activation backups

Completed on 9 December 2026 before transition. Backup hashes and locations
are recorded in the [activation result](PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md).

Do not begin until the owner authorizes activation and a service window.

1. Record the current operational `HEAD`, branch, clean/dirty status, service
   owners, scheduled-task definitions and health/heartbeat state. Do not print
   environment secrets or credentials.
2. Create and verify a local Git bundle of the rollback baseline using the
   secured backup location. Keep `a242c24ed34e2691d238e09270cacf2ac0e763a9`
   as the immutable rollback reference.
3. Use the existing secure database backup procedure for PostgreSQL (a
   consistent `pg_dump` backup using protected connection configuration).
   Back up any SQLite runtime database with SQLite's backup API; do not copy a
   live database file or directory. Preserve the existing report, research,
   portfolio and journal data; do not overwrite a target with the candidate's
   isolated test stores.
4. Preserve a redacted/hash-verified copy of the current atomic PB01 snapshot,
   if one exists, and the existing runtime configuration through the normal
   secret-management process. Do not read credentials into a report or commit
   them.
5. Preserve the existing collector-owned Edge profile and session in place.
   Never copy, sign out, or independently launch that profile. A collector
   restart is not part of a dashboard-only release; an owner-authorized
   collector-only release may use only the controlled procedure above.

## Controlled application transition

1. Confirm operational `HEAD` is exactly the recorded rollback baseline and
   the operational worktree is clean. Confirm the selected release payload
   hash matches this procedure and the candidate branch. Stop on any mismatch;
   do not reset or discard operational changes.
2. Verify the M6 release-payload commit contains only the inventory linked
   above. Confirm the candidate does not include runtime SQLite, credentials,
   profiles, cookies, or local secrets.
3. Confirm a consistent backup exists for each runtime database that would be
   affected. Preserve existing Postgres configuration and data. The Project B
   futures store is local ignored runtime data, not a Git artifact; the
   validated candidate copy has file hash
   `49aa73f0a31680aab8383e1fbda7c002c0fd7845aa5fa7ee4698badba4dc2371`
   and exact row parity with the retained source. If supplying this retained
   store, use SQLite's backup API to the target
   `runtime\project-b-audit\project_b_futures.sqlite3`, verify `integrity_check`
   and the documented table row hashes, and preserve any existing target
   separately. Do not substitute or silently merge stores.
4. Use the existing application service owner to gracefully stop only the
   dashboard process at an approved idle transition. Do not stop or restart
   the equity/futures collector, monitor, scheduler, PostgreSQL service, or
   Edge session. Verify the old dashboard process has exited before replacing
   application files.
5. From the operational checkout, fast-forward only to the exact release
   payload commit after confirming the tree is clean. Do not cherry-pick the
   development branch or merge unrelated development changes. Start the
   dashboard once using its existing service manager and environment; do not
   start a second listener or competing collector.
6. Keep portfolio reading **disabled** by default. The application accepts
   `PROJECT_B_PORTFOLIO_SNAPSHOT_READ_ONLY_ENABLED=true` only when native
   snapshot reading is separately authorized. An optional
   `PROJECT_B_PORTFOLIO_SNAPSHOT_PATH` must be an absolute path. Leave the
   flag unset/false unless the existing authorized provider has already
   produced a validated snapshot at the intended path. Do not enable a
   missing, stale, partial or synthetic file as native data.

## Post-transition checks

Run these checks without broker mutation, outbound notification or email send:

1. Verify the existing swing dashboard, market overview, Strategy Radar and
   legacy paper-fills entry. Open Project B from the dashboard, exercise the
   historical replay with explicit source/freshness labels, and return to the
   swing workspace.
2. Verify the M4 ALSI/ALMI retained histories and all three replay modes
   against the approved retained store. Missing or ambiguous data must remain
   unavailable; historical prices must never be shown as live.
3. Verify manual journal persistence, local alerts, reconciliation display
   and the manual-only execution boundary. Do not prepare, submit, amend,
   cancel or change any broker order or protective level.
4. Verify the existing PB01 dashboard and existing 08:00 email rendering still
   use the shared snapshot store. Use a no-send preview only. Confirm a missing
   portfolio section does not block the normal report. Do not change its
   schedule or send a test email.
5. If, and only if, the existing authorized serialized collector has already
   produced a snapshot and native reading is authorized, enable the explicit
   read-only flag for that process and perform one bounded observation.
   Compare the selected account and labelled balances, positions, working
   orders/protective levels, source, retrieval clock, freshness and
   completeness. Preserve partial/unavailable states. Do not create another
   authenticated browser or collector session. If the current owner cannot
   produce a snapshot, leave the feature disabled and report native
   verification pending.
6. Verify service/collector heartbeats, scheduled tasks, database connectivity,
   source-store hashes, absence of browser/console/unexpected HTTP errors, and
   that no email/order action occurred. Record engineering, synthetic,
   native and operational status separately.

The existing operational PB01 report records that native portfolio retrieval
was not verified and that its operational collector was not activated for
portfolio collection. This candidate does not change that status; no live
native ALSI/ALMI collection, ViewPoint account, current contract terms or
account-specific sizing is claimed. Retained-history verification is
historical-only.

## Rollback

If post-transition health fails, do not alter data or the collector profile.
Gracefully stop the one dashboard process using its existing service owner.
For the recorded activation, first verify `HEAD` is the recorded activation
HEAD `c6057e01b1ab0ba300d7d357433836a425664e71` or its clean,
documentation-only descendant, and confirm no code changes followed the
payload. Create an audited normal revert of the Project B payload
`15155c95cd2ab5983c00aa72da67e104805b48ec`; preserve the documentation-only
handoff and activation records when resolving any conflicts. Verify that
application files match the rollback baseline before restarting the dashboard
once through its existing service owner. Confirm baseline health and
unchanged collector/scheduler/profile state; preserve all runtime data. If
`HEAD`, working-tree state or later commits differ, or a safe revert cannot be
completed without losing records or unrelated work, stop and use the
repository's approved recovery process. Do not use `git reset --hard`, delete
runtime data, restore old database files over newer data, or revert unrelated
commits.

## Boundary

This procedure did not itself grant activation authority; the owner's
separate 9 December GO authorized the completed transition. No GitHub push
was made. Native market/portfolio verification remains pending, Project B
snapshot reading remains disabled until a validated snapshot exists, and
manual-only broker execution remains in force.
