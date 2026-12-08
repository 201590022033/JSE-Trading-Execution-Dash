> **Owner correction, 5 December 2026:** Any instruction below requiring separate written futures export/storage permission, a permission flag, or a permission reference is superseded by [the M3 export-gate correction](PROJECT_B_M3_EXPORT_GATE_CORRECTION_2026-12-05.md). Historical observations and original clocks remain evidence; use the corrected Monday plan for action.

# Project B — single-owner ViewPoint canary preparation

**Prepared:** 4 December 2026, 19:44 SAST. **No canary or production change has run.**  
**Purpose:** Make the first authenticated locator and alternating-export test reviewable without merging all of Project B.

## Why a controlled switchover is needed

The current operational collector owns its Edge profile through Playwright's private `--remote-debugging-pipe`; the inspected Edge process arguments exposed no CDP TCP port. Its running source has no development coordinator and no futures request route. A second Playwright process cannot safely enter that owner's context, while a second broker login or collector would recreate the chart conflict. The owner-assisted accessibility inspection established worksheet names and widget IDs, but did not run the new locator or export code. A controlled **single-owner canary** therefore precedes live proof; full Project B promotion remains separate.

## Candidate file set and dependency check

| File | Operational state | Candidate state / SHA-256 | Reason |
| --- | --- | --- | --- |
| `application/strategy_radar/viewpoint_collector.py` | Running operational version; SHA-256 `CC357112D30E4B140E61EE32316A63C05A439FE143598449136C03A6F7C0D6AC` | Development SHA-256 `7E25B9B0A3FC6544D36A4062CD9F46612F5528041FEF588E121F0F4A339E5825` | Same profile owner, pinned targets, one queue, futures request and export, plus retained operational timeout/heartbeat/partial-result repairs. Current file comparison is 181 added and 32 removed lines; review the actual hunks before any copy. |
| `application/strategy_radar/viewpoint_export_coord.py` | Absent | `5B257EB33F1D5FA2FA66414ABCDC333F2ACC4B92EE8C72780494F04CFA81E786` | Request fairness, cross-process lock and raw CSV attribution. |
| `project_b_viewpoint_replay.py` | Absent | `C90860FA35109B945A6174B8F0125B7016FA77D17A564BD06670F5630AAA4CC4` | Native ALSI CSV normalization; no equity cents conversion. |
| `project_b_futures_store.py` | Absent | `8249F9DD5590E69629C5053F8254B89381343A1900640BDEFED5877B8FD927FD` | Isolated append-only futures capture and bar receipts. |

The operational checkout already has `intraday_data.py`, `intraday_instruments.py`, `intraday_sessions.py`, `project_b_hypotheses.py`, `instrument_registry.py`, `instrument_universe.py`, and the Top 40 manifest. The first three named intraday modules and hypotheses differ between checkouts, so they must **not** be copied wholesale. A read-only compatibility probe loaded the development parser and store with the operational checkout's existing modules and interpreter, ingested the retained ALSI file into an automatically deleted temporary SQLite database, and reconciled **154 source rows / 153 eligible rows**. This is an offline compatibility check, not live export proof. Operational monitor calls the unchanged `ViewPointCollector.collect(watches)` interface.

A hash-recorded review snapshot under `runtime/project-b-audit/checkpoints/single-owner-canary-20261204-1948/` contains the untouched operational collector, development candidate and their unified diff. The diff SHA-256 is `C0126846F3690BC0F5EF4E87316231FBB69814855C6D40C6E27D88A959B8AD7B`. Review of the preceding candidate diff found the operational per-symbol failure, bounded timeout, partial-result and heartbeat logic retained; the final snapshot changes only its manifest docstring. The candidate changes target selection, request scheduling, scoped controls, futures export and startup reuse. The top-level request failure state changes from `BROWSER_UNAVAILABLE` to `REQUEST_UNAVAILABLE`; the searched monitor/roster path checks for `CHECKED` success and does not branch on either failure string. This is a source review, not a live monitor result.

The development collector now requires an absolute `.sqlite3` `isolated_store_path` in the local futures target manifest before a futures download. It writes raw CSV and provenance beneath that path's parent `source-captures` directory and passes the exact path to ingestion. Without permission or that path, futures requests fail locally before export. This prevents a background collector from silently using `ProjectBFuturesStore`'s checkout-relative default. The canary must use a separately reviewed Project B audit store path; no operational swing SQLite or PostgreSQL route may be used.

On startup, the development collector checks for one restored ViewPoint tab with worksheet tabs and reuses it without navigating to OST. If no usable tab is restored, the normal OST launch path remains and a normal owner sign-in may be needed. Multiple ViewPoint tabs fail closed. This behavior is tested offline, not yet observed during an actual collector restart.

## Preflight before a separately authorized canary

1. Recheck the current operational branch, source hashes, collector and monitor processes, heartbeat, browser profile owner and dirty files. Save exact copies of the affected operational files and any existing runtime target manifest to an audit backup. Do not reset/stash either worktree.
2. Review the full collector diff and confirm the current operational timeout, heartbeat, partial-result, per-symbol and Top 40 fixes remain in the candidate. Re-run focused collector and monitor regressions with the operational `.venv` after staging the reviewed files.
3. Obtain account/platform evidence allowing automated futures export and local retention. Record the reference; do not set `automated_storage_permission: true` from chart visibility alone.
4. Prepare one local target manifest for the **single collector owner** with observed `COLLECTOR` / `Chart_48` and `ALMI` / `Chart_67`, a reviewed absolute isolated futures SQLite path, and the permission reference. No manifest was created in this preparation.
5. Obtain explicit owner authorization for the exact operational collector file change, one controlled stop/restart and possible normal sign-in. Do not restart the dashboard or monitor solely for this canary. No order or live execution is authorized.

## Approved-canary test sequence to execute later

1. Stop only the old collector under the approved maintenance window; ensure its Edge profile lock is released. Start exactly one candidate collector against that existing profile. Confirm the operational monitor heartbeat recovers and the `COLLECTOR` chart remains five-minute equity. If an existing ViewPoint tab is not restored, request the owner's normal sign-in; do not create a competing login.
2. Test the real Playwright role/ID locator for `COLLECTOR` / `Chart_48` and export one equity symbol. Verify source symbol, completed-bar clock, raw hash, ingestion clock and monitor continuity. Keep `SHARES` / `Chart_46` untouched.
3. If the account-specific data-use evidence is recorded, test `ALMI` / `Chart_67` with the verified `ALSI-DEC26.EDM` contract, then equity again. Capture request IDs, duration, source/acquisition/ingestion/display clocks, CSV hashes, data status and chart identities. Do not enable `ALSIMN-DEC26.EDM` until its own CSV, expiry and semantics are checked.
4. Reconcile each permitted futures CSV through isolated SQLite, Project B API, visible chart and eligible hypothesis input. Treat historical, delayed and live as distinct. A successful export alone does not close full M3–M6 acceptance.

## Rollback and stop conditions

If startup, target identity, equity continuity, data attribution or heartbeat fails, stop the candidate collector, restore the exact backed-up operational collector source and manifest, and restart only the original collector under the same authorization. Leave captured audit bytes and isolated SQLite intact for review. Do not delete user data, reset Git, change broker entitlements or submit orders. A missing permission reference or isolated store path prevents futures export but need not prevent equity continuity.

## Verification completed in isolation

- **39 focused tests passed**, including a real headless Edge Playwright test against locally intercepted synthetic worksheet HTML, the non-chart worksheet recovery case, existing-tab startup reuse, cross-process locking and futures storage-path gating. The synthetic DOM test does not verify authenticated ViewPoint markup.
- Python compilation and `git diff --check` passed. Protected artifacts: **54 checked, zero failures**. The earlier broad offline suite passed 2,390 with five skipped before these narrow changes; it was not rerun after them.
- At 19:43 SAST, the operational heartbeat was updating. Its collector source retained the hash above. No operational source, service, database, scheduler, browser session or broker state was changed by this preparation.

**Remaining boundary:** Account-specific export/storage rights, real Playwright locator behavior, live/delayed source status, an open-market alternating export, ALMI CSV/expiry, and authorization for the controlled collector canary are still outstanding.

