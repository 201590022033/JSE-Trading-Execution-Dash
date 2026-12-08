> **Owner correction, 5 December 2026:** Any instruction below requiring separate written futures export/storage permission, a permission flag, or a permission reference is superseded by [the M3 export-gate correction](PROJECT_B_M3_EXPORT_GATE_CORRECTION_2026-12-05.md). Historical observations and original clocks remain evidence; use the corrected Monday plan for action.

# Project B — independent weekend M3 completion work

**Checkpoint:** 5 December 2026, 07:37 SAST. **Checkout:** isolated `JSE-Trading-Execution-Dash-dev`, branch `email-report-phase2`, HEAD `40c3dc2ec2572f079cc1d8b6e69d11ce1c52a966`. Existing edits were preserved. **Disposition:** offline repairs verified; M3 formal acceptance and native live futures readiness remain open.

## Verified path and user journey

The untouched historical `ALSI-DEC26.EDM` ViewPoint CSV still hashes to `44865911b1bb130ec2de4bbd8b9e0b68e171f10bd573e5bb81634cbad08d5ec4`. The raw source has 154 rows; 153 completed regular-session bars are eligible in the isolated SQLite store. The 4 December 12:45 SAST source row, normalized store, API and visible chart tooltip agree: **O 101522 / H 101552 / L 101488 / C 101501 / V 48**. The historical hypothesis receives completed eligible bars only; the VWAP hypothesis remains unavailable because raw Volume meaning and source VWAP are unverified. This proves historical replay, not a live or delayed feed.

The isolated Edge/Playwright journey at **07:36:44 SAST** returned HTTP 200. It checked the exact tooltip values, 5m/30m chart behavior, RSI, Fibonacci, hypothesis evaluation, risk restrictions, and recovery after malformed contract and unknown data-state responses. A mismatched contract and an unrecognized `LIVE_UNVERIFIED` state each cleared the chart and left simulation disabled; a subsequent valid replay restored it. The journey made **zero non-GET requests** and had **zero page errors**. One HTTP 404/console resource message came from the expected initial lookup for an unsaved synthetic replay position; it was handled and did not interrupt the journey. The earlier complete synthetic position/review/report/reload journey remains recorded in `browser-journey-r6-after.json` and was not repeated unnecessarily.

Evidence: `runtime/project-b-audit/viewpoint-native-capture-ui.json`, `runtime/project-b-audit/weekend-native-chart-2026-12-05.png`, `runtime/project-b-audit/browser-journey-r6-after.json`, and the original CSV under `runtime/project-b-audit/evidence/native-futures/2026-12-04/`.

## Repairs in the isolated checkout

| File | Defect or integration gap addressed |
| --- | --- |
| `project_b_viewpoint_replay.py` | Added explicit reviewed contract identity for the reusable native-capture parser. Only `ALSI-DEC26.EDM` is registered; the chart-observed `ALSIMN-DEC26.EDM` has no assumed expiry, CSV or entitlement. Rejects off-grid five-minute timestamps and excludes weekend rows. |
| `project_b_futures_store.py` | Generalized verified-contract ingestion while retaining the ALSI entry point. Validates ordered, aligned, complete intervals, eligible-row counts and receipt identity. Re-importing identical bytes with a conflicting contract, expiry, source or status now fails rather than silently accepting a duplicate. Same-time revised source bytes remain separate immutable captures. |
| `project_b_paper.py` | Routes native replay through the reviewed contract registry and isolated store. No native ALMI fallback or synthetic substitution is enabled. |
| `application/strategy_radar/viewpoint_collector.py` | Retains pre-worksheet permission and isolated-path checks; binds a permitted export receipt to the registered contract, expiry and source before generic ingestion. Existing equity timeout, heartbeat, per-symbol partial-result and Top 40 logic remains in the candidate. The operational running collector has **not** loaded this version. |
| `static/js/project-b-terminal.js`, `templates/project_b_terminal.html` | Reject unknown data states and API instrument/contract mismatches before rendering. Fixed a startup race where a fast instrument switch could call hypothesis rendering after the packet was cleared. Research RSI and footer labels now cover historical as well as synthetic data. |
| `test_project_b_viewpoint_replay.py`, `test_viewpoint_export_coord.py` | Added evidence-based cases for shifted timestamps, weekends, missing intervals, an unfinished latest candle, old rows with a new local receipt, duplicate identity conflicts, off-grid store rows, chart-only ALMI exclusion and exact collector receipt identity. |

`application/strategy_radar/viewpoint_export_coord.py` received only a comment correction: ALMI remains disabled until CSV, expiry and data-use evidence exist. The native parser/store/API architecture can admit another reviewed contract without duplicating the collector or chart. Registering actual ALMI evidence and its supported ID is a small source-specific follow-up, not a reason to treat the chart observation as an importable contract today.

## Tests and protection

- **104 relevant `unittest` tests passed** after the final regression edit, covering Project B replay/paper/hypotheses/costs, ViewPoint collector/coordinator and the Top 40 universe. The expected failure-path logger warnings occurred in tests; there were no test failures.
- **54 protected artifacts checked, zero failures.** Python compilation, JavaScript syntax and targeted `git diff --check` passed. A full repository-wide suite was not rerun because M3 acceptance is not being claimed and the focused/protected checks cover this isolated package.
- The temporary port-5001 development server was stopped. At 07:34 SAST the operational dashboard `/health` returned HTTP 200, the collector and monitor Python processes were present, and the operational collector source still hashed to `f4d1bebedc266f91b33008d0d3872b1f3a970c1cb4b8fd832e9872d56583dbb9`. No operational file, database, service, browser profile or broker session was changed in this package.

## Controlled collector patch — prepared, not installed

The file-level review packet is `runtime/project-b-audit/checkpoints/m3-weekend-collector-review-ready-20261205/manifest.json`, prepared at **07:37:03 SAST**. It contains exact operational and candidate snapshots and binary-safe diffs for the collector, export coordinator, native replay parser and futures store. The coordinator differs only by a comment; the other three files have implementation changes. Review the packet as one dependency set: copying the collector alone would leave its new generic parser/store imports unresolved. The operational source snapshot is a review baseline, not permission to overwrite later owner edits. Recheck hashes and take fresh exact backups before any separately authorized installation or restart.

Rollback for a future approved canary: stop only the candidate collector, restore the exact pre-update operational source files and target manifest from that maintenance window, restart only the original collector, and verify equity heartbeat and monitor continuity. Keep audit captures and isolated SQLite for review. No rollback was needed here. Development edits remain uncommitted; reverse only this package's reviewed hunks if needed, without resetting or stashing either dirty worktree.

## Remaining M3 and external boundaries

- Account/platform permission for automated futures CSV export and local retention is unverified. The inactive target review manifest keeps permission `false`. Do not send a futures request to the running operational collector.
- `ALSIMN-DEC26.EDM` is a **table observation** in `ALMI/Chart_15`, not a verified native CSV. Exact expiry, source-time/volume semantics and current live/delayed status remain unknown. `COLLECTOR/Chart_14` was restored; widget IDs must be reconfirmed after a layout/session change.
- Current account-specific multiplier, tick, margin and all-in costs are insufficient for actionable futures sizing or broker-ready preparation. Historical/synthetic research can continue independently.
- Three completed bars and alternating equity → futures → equity exports require a permitted open-market session. Formal M3 foundation criteria remain unrecovered in the existing M3 record; this work does not claim acceptance or create a new milestone.

## Deterministic Monday, 7 December continuation

1. Confirm both checkout fingerprints, one collector-owned Edge profile, `COLLECTOR/Chart_14`, `ALMI/Chart_15`, dashboard health, collector heartbeat and monitor lease. Preserve `SHARES` and all existing charts.
2. Record account-specific export/storage permission and source reference. Verify the exact ALMI contract, expiry and data-status indicator. If permitted, save one untouched five-minute CSV outside operational import folders, its SHA-256 and the table-to-CSV OHLCV comparison. Keep source, download, ingestion and display clocks distinct.
3. Register ALMI only from that reviewed CSV/expiry in the existing contract registry and request allow-list, then run focused identity/row tests. If the evidence is absent, leave ALMI disabled and continue ALSI/equity checks.
4. Review the four-file patch packet against **current** operational hashes. Under a separately authorized controlled collector update, back up exact files and manifest, load one browser owner, first prove equity `COLLECTOR` continuity and heartbeat, then perform bounded equity → permitted futures → equity exports. Stop and use the stated rollback if equity identity, attribution or heartbeat fails. Do not restart the dashboard or monitor solely for this test.
5. Reconcile each permitted raw export through normalized completed bars, isolated SQLite, API, visible tooltip and eligible hypothesis input. Record duplicates/revisions, missing intervals, incomplete bars, stale/closed-market state and local failures. Observe three consecutive completed five-minute bars on a liquid eligible instrument; a no-trade interval is not automatically a collector defect. Keep action-ready sizing, order preparation and broker submission disabled until their independent terms and authorization are met.

**Next executable instruction:** Continue from this checkpoint with Monday steps 1–5. Do independent read-only and isolated checks autonomously. Do not install the prepared operational patch, export futures without confirmed permission, open another broker session, submit an order, enable live execution, merge Project B or begin Project A without the relevant authorization.

Copyable next-session prompt: [PROJECT_B_MONDAY_2026-12-07_PROMPT.md](PROJECT_B_MONDAY_2026-12-07_PROMPT.md).

