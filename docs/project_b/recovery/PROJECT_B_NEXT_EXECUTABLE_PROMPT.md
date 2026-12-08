# Next Codex task — controlled isolated ViewPoint futures collection

## Objective

Continue from `PROJECT_B_NATIVE_FUTURES_RECOVERY.md` dated 4 December 2026. Extend the existing isolated Project B path from one recovered historical ALSI CSV to controlled native ALSI/ALMI acquisition where account access and data-use terms permit. Do not repeat prior environment or synthetic terminal audits.

## Verified starting state

- Worktree: `C:\Users\Deon\Documents\GitHub\JSE-Trading-Execution-Dash-dev`, branch `email-report-phase2`, reference HEAD `40c3dc2ec2572f079cc1d8b6e69d11ce1c52a966`. Verify before editing; preserve every existing modification.
- Raw ViewPoint CSV exists at `runtime\project-b-audit\evidence\native-futures\2026-12-04\530d62e6-259e-4abf-a101-7bdaf61f2b3a`, SHA-256 `44865911b1bb130ec2de4bbd8b9e0b68e171f10bd573e5bb81634cbad08d5ec4`.
- Isolated Project B parser/API/chart and read-only historical hypothesis view are implemented in `project_b_viewpoint_replay.py`, `project_b_paper.py`, `static/js/project-b-terminal.js` and `templates/project_b_terminal.html`.
- 39 focused Project B tests passed; the isolated Playwright view matched the final 12:45 SAST OHLCV row. No automated futures collection, normalized Project B SQLite bar store, ALMI export, or live/delayed status is verified.
- Computer Use previously failed with `GetCursorPos failed: Access is denied (0x80070005)`. Do not bypass that boundary or repeatedly retry the same failed interaction.

Read `PROJECT_B_NATIVE_FUTURES_RECOVERY.md`, `PROJECT_B_NATIVE_DATA_PROVENANCE.md`, `PROJECT_B_COLLECTOR_REUSE_ANALYSIS.md`, `PROJECT_B_CONTRACT_SPECIFICATIONS.md`, `PROJECT_B_NATIVE_INTEGRATION_TEST_RESULTS.md`, the existing `PROJECT_B_RECOVERY_CHECKPOINT.md`, and AGENTS.md plus `docs/email_report/CONTEXT.md` and `PLAN.md` before modifying code.

## Authorization and preservation

Authorized: isolated development code changes, isolated storage, focused tests, and read-only use of the existing signed-in ViewPoint session through an authorized interaction path.

Not authorized: operational master or database changes, activation or modification of the operational collector/scheduler, production deployment, broker orders, subscription changes, credentials or new logins, Project A, or changes to live execution. Keep the operational dashboard, ViewPoint/OST sessions and background chart intact. Never use OST as the primary collection path.

## Work sequence

1. **ALMI discovery:** If a supported authorized interaction path can target the existing signed-in ViewPoint window without the blocked Windows input route, use a separate chart widget and preserve the background chart. Search ALMI and record the exact returned contract code, expiry, Table View interval, source timestamp/status and CSV header. Do not guess a symbol or change the futures account. If input remains unavailable, give the owner one concise set of manual actions to obtain a small permitted CSV and continue the independent isolated work.
2. **Current ALSI semantics:** Keep the recovered ALSI artifact immutable. Verify Date/start/end interpretation, raw units, Volume meaning, regular-session inclusion, live/delayed state and export permission from authoritative UI/documentation evidence. Keep unknown clocks distinct. Do not relabel an old capture as live.
3. **Minimal isolated collection:** Reuse the existing ViewPoint browser lifecycle, download event, bounded queue and provenance patterns. Add futures identity/mapping and parser separately from the equity `.JSE`/`ZAR_CENTS` parser. Target and verify a specific chart widget; serialize selection/download so background chart changes cannot redirect the export. Use bounded retries and independent per-instrument errors.
4. **Persistence and API:** Inspect the actual Project B storage ownership. If normalized futures bars need persistence, add the smallest isolated store under the dev runtime only, with source hash, contract ID, source time, receipt time, interval, units, completeness and revisions. Do not write to the Strategy Radar or operational cache by assumption. Deduplicate by contract + interval start + source identity; retain differing revisions. Serve captured history as replay, and mark live/delayed only when directly verified. Keep simulated, stale, unavailable and error states separate.
5. **Terminal integration:** Reuse the existing Project B API/chart/hypothesis engine. Compare raw CSV, parsed bars, isolated persistence, API and visible tooltip. Preserve index points, do not convert equity cents, and show the source row timestamp. Block VWAP while volume semantics are unknown; block all actionable sizing/orders until current tick, multiplier, margin, costs and entitlement are verified.
6. **Focused verification:** Use the explicit dev `.venv` Python. Test duplicate/revised/missing/incomplete/out-of-session bars, timestamp and unit handling, localized failure, API/chart equality, historical hypothesis behavior, disabled trade workflow, and preservation of synthetic/Portara replay. Run an isolated read-only browser journey. Do not treat a CSV import as automatic live-feed acceptance.
7. **Closeout:** Update the six native-futures reports and canonical recovery checkpoint with exact clocks, hashes, files, tests, browser evidence, current worktree fingerprint and remaining owner actions. Do not commit or promote mixed pre-existing worktree edits. Report export acquisition, isolated integration, automated collection and live status as separate outcomes.

## Completion label

Use one exact evidence-based state: `Native futures ingestion verified`, `Native futures export acquired but integration incomplete`, `Native futures table verified but export unavailable`, or `Blocked by a specific access or data dependency`. Historical replay does not prove live collection. A ViewPoint chart does not prove execution entitlement. Do not claim operational readiness.
