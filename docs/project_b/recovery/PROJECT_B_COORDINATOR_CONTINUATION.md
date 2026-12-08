> **Owner correction, 5 December 2026:** Any instruction below requiring separate written futures export/storage permission, a permission flag, or a permission reference is superseded by [the M3 export-gate correction](PROJECT_B_M3_EXPORT_GATE_CORRECTION_2026-12-05.md). Historical observations and original clocks remain evidence; use the corrected Monday plan for action.

# Project B — ViewPoint coordinator continuation

**19:44 SAST sequence update:** The live collector's Playwright session uses a private debugging pipe; a separate process cannot safely validate the development locator in that session. The development collector now handles an active non-chart worksheet, requires an explicit isolated futures SQLite path before download, and reuses one restored ViewPoint tab on startup. The focused suite passed 39 tests. Follow the [single-owner canary preparation](PROJECT_B_SINGLE_OWNER_CANARY_PREP_2026-12-04.md): complete its current preflight and account data-use evidence, obtain separate authorization for a controlled collector code change/restart, then test the real locator and alternating exports. The older ordering below, which placed live proof before any switchover, is superseded. No operational change or live automatic futures proof occurred.

**Checkpoint:** 4 December 2026, after the isolated coordinator implementation.  
**Development checkout:** `C:\Users\Deon\Documents\GitHub\JSE-Trading-Execution-Dash-dev`, branch `email-report-phase2`, reference HEAD `40c3dc2ec2572f079cc1d8b6e69d11ce1c52a966`. Verify current Git state before work; this commit is not a reset target.  
**Operational checkout:** `C:\Users\Deon\Documents\GitHub\JSE-Trading-Execution-Dash`. Its collector and dashboard were left running and unchanged by this package.

## What is complete

- The development copy of `application/strategy_radar/viewpoint_collector.py` incorporates the existing operational timeout, heartbeat, partial-result and per-symbol failure repairs. It now accepts equity and futures requests through one browser-owner queue.
- `application/strategy_radar/viewpoint_export_coord.py` selects waiting equity and futures requests fairly and uses a bounded OS file lock. An offline test proved cross-process exclusion and lock recovery.
- Futures export handling accepts an opaque GUID download name only when the initiating browser action, exact table/chart symbol, CSV structure, five-minute timestamps, byte hash and request receipt agree. A meaningful filename for another instrument is rejected.
- The Project B ALSI parser/store accepts a newly receipted source hash, preserves duplicate and revised captures, keeps futures prices in source index points, and excludes an unfinished latest candle from eligible historical bars.
- The existing isolated SQLite → API → chart → historical hypothesis path remains in place. The retained `ALSI-DEC26.EDM` file has SHA-256 `44865911b1bb130ec2de4bbd8b9e0b68e171f10bd573e5bb81634cbad08d5ec4`. Its earlier 12:45 SAST raw/API/visible OHLCV match was `101522 / 101552 / 101488 / 101501`, volume `48`.
- Verification: 36 focused tests passed after the observed-target correction, role/ID fallback and modal portal handling; the earlier broader offline run passed 2,390 tests with five skipped (it began before the last narrow edits); protected artifacts: 54 checked, zero failures. Python compilation and `git diff --check` passed.
- Read-only owner-assisted ViewPoint inspection identified `COLLECTOR` / `Chart_48` with a five-minute GFI.JSE chart, `SHARES` / `Chart_46` with a thirty-minute IMP.JSE analysis chart, and `ALMI` / `Chart_67` with a five-minute `ALSIMN-DEC26.EDM` chart. See [target observation](VIEWPOINT_TARGET_OBSERVATION_2026-12-04.md).

## What is still unverified

| Boundary | Exact remaining evidence |
| --- | --- |
| Worksheet and chart ownership | Labels and widget IDs are now observed: equity `COLLECTOR` / `Chart_48`, futures `ALMI` / `Chart_67`. `SHARES` / `Chart_46` is a separate thirty-minute analysis chart and must remain untouched. The code now has a fail-closed role/ID locator candidate; live Playwright selection and an alternating export are not yet verified. |
| Shared live collection | The running operational collector has not loaded the development coordinator. The two worktrees have different runtime queues. An offline lock test is not a live alternating-export proof. |
| Request fairness | The queue alternates at request boundaries; a multi-symbol equity request can still occupy the browser until completion or timeout. Measure this at market open before claiming adequate futures latency. |
| ALMI | `ALSIMN-DEC26.EDM` is directly visible in the five-minute ALMI chart. Its exact expiry date, native CSV, entitlement, price/volume semantics and live/delayed status remain unverified. The ID is intentionally not yet enabled for ingestion. |
| ALSI source status | A historical native CSV is verified. Current live versus delayed status, automatic export/storage permission and open-market continuity are not. |
| Trading terms | Current account-specific multiplier, tick, margin, brokerage and costs remain insufficient for actionable sizing or broker-ready instructions. Live execution remains disabled. |

The futures collector fails closed with `CHART_IDENTITY_REQUIRED` until observed worksheet/widget selectors are configured. Automated futures storage also requires a recorded data-use permission reference. Missing futures evidence does not disable the existing equity path or historical Project B replay.

## Next work, in order

1. **Preserve state.** Read `AGENTS.md`, `docs/email_report/CONTEXT.md`, `docs/email_report/PLAN.md`, `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md` and `docs/project_b/recovery/PROJECT_B_EXPORT_COORDINATOR_2026-12-04.md`. Record both worktree diffs; preserve all dirty files, operational processes, broker sessions and stores. Reuse the backup at `runtime/project-b-audit/checkpoints/export-coordinator-20261204-184359` in the development checkout if a file-level recovery is needed.
2. **Verify the role/ID locator in the existing authenticated session.** Use the observed `COLLECTOR` / `Chart_48` and `ALMI` / `Chart_67` targets. The owner-assisted accessibility inspection established their labels, IDs and displayed chart symbols; the collector's Playwright locator/selection still needs a live test. Leave `SHARES` / `Chart_46` alone. Native computer input returned Windows access denied, so use a supported attachment route or one consolidated owner-assisted action; do not start a second broker login or compete for the collector profile.
3. **Confirm data-use permission.** Record the account/platform evidence permitting automated futures export and local retention. Only then create the local, untracked `viewpoint-chart-targets.json` in the isolated collector runtime folder with the observed selectors/IDs, `automated_storage_permission: true` and `permission_evidence_ref`. The schema is in the coordinator report. Do not populate these fields by inference.
4. **Exercise one browser owner.** First prove pinned `COLLECTOR` / `Chart_48` with an equity export and monitor continuity. Then export `ALSI-DEC26.EDM` from pinned `ALMI` / `Chart_67` if the chart can safely select it. The visible `ALSIMN-DEC26.EDM` contract must be independently exported and parsed before adding its ID to the allow-list. Alternate equity and verified futures requests during an authorized open-market session; record request IDs, durations, failures, source times, acquisition times, SQLite ingestion times, API results and visible tooltip values. Verify that neither widget changes the other's instrument.
5. **Close the isolated native path.** For each permitted file, compare raw CSV → normalized completed bars → isolated SQLite → Project B API → visible chart tooltip and eligible hypothesis input. Test stale/failed source states, revisions, duplicate requests, incomplete bars and independent instrument failures. Do not label historical or delayed rows as live.
6. **Use the staged single-owner canary before full promotion.** The [canary packet](PROJECT_B_SINGLE_OWNER_CANARY_PREP_2026-12-04.md) records the candidate file set, reviewed diff, operational-interpreter compatibility and rollback. Recheck hashes and permissions, then obtain separate owner authorization for any collector code change or restart. Use the controlled canary to get live locator/export proof; decide on full Project B promotion only afterward. Keep M3–M6 acceptance under existing milestones; do not add P0 gates.

## Copyable continuation instruction

> GO — continue Project B native ViewPoint collection from `docs/project_b/recovery/PROJECT_B_SINGLE_OWNER_CANARY_PREP_2026-12-04.md` in the isolated development checkout. Preserve both dirty worktrees and the running operational collector. Recheck the candidate hashes, exact `COLLECTOR` / `Chart_48` and `ALMI` / `Chart_67` targets, account-specific export/storage rights and isolated store path; leave `SHARES` / `Chart_46` alone. The running Playwright owner has no attachable CDP port, so do not launch a second collector or claim live locator proof from offline tests. Complete independent offline work. After separate owner authorization for a controlled operational collector code change and restart, execute one-owner equity → verified ALSI → equity canary and reconcile raw file, isolated SQLite, API, chart and hypothesis values with distinct clocks. Keep `ALSIMN-DEC26.EDM` disabled until its own expiry and CSV semantics are verified. Do not submit orders, activate live execution, merge all of Project B, or promote full Project B without separate authorization.

## Evidence and code pointers

- Canonical checkpoint: `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`
- Detailed coordinator report and target schema: `docs/project_b/recovery/PROJECT_B_EXPORT_COORDINATOR_2026-12-04.md`
- Sanitized live worksheet observation: `docs/project_b/recovery/VIEWPOINT_TARGET_OBSERVATION_2026-12-04.md`
- Architectural decision: `docs/adr/2026-12-04-single-owner-viewpoint-export.md`
- Core code: `application/strategy_radar/viewpoint_collector.py`, `application/strategy_radar/viewpoint_export_coord.py`, `project_b_viewpoint_replay.py`, `project_b_futures_store.py`
- Offline tests: `test_viewpoint_export_coord.py`, `test_viewpoint_collector.py`, `test_project_b_viewpoint_replay.py`
- Historical ALSI evidence: `runtime/project-b-audit/evidence/native-futures/2026-12-04/530d62e6-259e-4abf-a101-7bdaf61f2b3a`

