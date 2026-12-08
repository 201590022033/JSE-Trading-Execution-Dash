# Project B native futures recovery

**Updated:** 4 December 2026, 13:55 SAST  
**Outcome:** **Native futures export acquired; isolated historical integration verified; automatic collection and execution readiness remain incomplete.**  
**Worktree:** `JSE-Trading-Execution-Dash-dev`, branch `email-report-phase2`, HEAD `40c3dc2ec2572f079cc1d8b6e69d11ce1c52a966`.

## What was recovered

An opaque browser artifact was recovered from the local Playwright artifact directory. Its filename matched the GUID-like entry shown in the earlier Edge Downloads pane. The CSV has 154 rows and eight columns. Its 4 December 12:45 SAST OHLCV row is an exact match for the previously observed ViewPoint Table View row for `ALSI-DEC26.EDM`:

| Source time | Open | High | Low | Close | Volume |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4 Dec 2026, 12:45 SAST | 101522 | 101552 | 101488 | 101501 | 48 |

The source bytes are preserved unchanged at `runtime/project-b-audit/evidence/native-futures/2026-12-04/530d62e6-259e-4abf-a101-7bdaf61f2b3a` (13,468 bytes; SHA-256 `44865911b1bb130ec2de4bbd8b9e0b68e171f10bd573e5bb81634cbad08d5ec4`). The adjacent `.provenance.json` records the associated instrument, file clocks, recovery clock, hash and provenance limits. See [PROJECT_B_NATIVE_DATA_PROVENANCE.md](PROJECT_B_NATIVE_DATA_PROVENANCE.md).

This is strong source correlation, not an independently verified Edge download receipt: the browser-managed history database could not be read because it was locked. The file’s filesystem creation and last-write times are 13:04:47 and 13:04:48 SAST. Recovery into the audit workspace was recorded at 13:42:24.049826 SAST. The source export completion time and original publication time remain unknown.

## Isolated integration performed

Added a separate futures CSV reader in `project_b_viewpoint_replay.py`. It verifies the pinned raw hash and receipt, retains index-point values without equity cents conversion, maps UTC `Date` rows to five-minute starts for display, excludes one 18:40 SAST row outside the published regular session, and exposes historical research only. The existing `/api/project-b/replay` GET route now selects this reader for `ALSI-DEC26.EDM`. The Project B terminal has a clearly labelled ViewPoint captured-replay option and displays the source-time convention and live/delayed uncertainty.

The existing hypothesis engine evaluated the latest captured session. Opening-range produced an available historical evaluation with no signal. VWAP is unavailable because the exported `Volume` meaning and source VWAP are not independently verified. Simulated trade, alert and report writes remain disabled for this capture. Missing evidence returns a localized 503. The application reparses the immutable raw artifact on GET; no normalized OHLCV SQLite table was added.

## Verification

- Isolated parser/API regression set: **39 passed** with the checkout `.venv` `unittest` runner.
- Python compile, Node syntax check and `git diff --check`: passed.
- Headless Playwright against a temporary Flask app containing only the Project B blueprint: HTTP 200; 153 regular-session five-minute bars rendered; visible tooltip equals API and source OHLCV; the 12:45 source row is labelled 12:45; 30-minute aggregate bars span 1,800 seconds; simulation remains disabled; only GET requests were made; zero page errors.
- The browser logged one expected 404 GET for a nonexistent position belonging to the initial synthetic fixture. No position store was created. The temporary server was stopped and port 5001 is clear.
- The earlier full suite result (2,363 passed, 5 skipped) is historical checkpoint evidence and was not rerun in this package.

Machine evidence: `runtime/project-b-audit/viewpoint-native-capture-ui.json`. The test and temporary local server helpers are in the same ignored runtime audit directory.

## What remains open

- **ALMI:** no exact active ViewPoint code, expiry, table or CSV was inspected. The prior computer-input path failed with `GetCursorPos failed: Access is denied (0x80070005)`. This run did not retry it or disturb the authenticated session. The limitation does not prove that ALMI entitlement is absent.
- **Freshness:** historical source timestamp only. Live versus delayed status and quote publication/receipt times are unknown.
- **Timestamp boundary:** `Date` is UTC and matches the visible 12:45 row. Treating it as bar start is an explicit inference for chart compatibility, not an independently found IRESS specification. Replay decision time is simulated as interval end.
- **Volume:** raw values are preserved. Contract-count semantics are unverified; volume-dependent VWAP evaluation is blocked.
- **Collection/persistence:** the capture reaches the isolated API, chart and non-executable hypothesis engine, but no automatic futures download, normalized market-data store, multi-chart routing, or monitor scheduling was implemented or activated.
- **Terms:** current exchange tick schedule, account-specific margin, fees, market-data rights and futures entitlement remain insufficiently verified for actionable sizing.

## Next action

Owner-assisted, one-time evidence capture in the existing signed-in ViewPoint session: add/use a separate chart so the background chart is not displaced; search for ALMI and provide the exact returned code and expiry, source quote status/time, five-minute Table View and a permitted untouched CSV. Do not change account permissions or submit an order. Then build the isolated futures collection adapter with independent chart selection, download completion/hash receipt, session-scoped deduplication and localized failure handling. Do not modify or activate the operational collector.

## Preservation

Only the isolated development checkout was changed. No operational database, scheduler, collector, running dashboard, browser session or broker state was modified. Live execution remains disabled. No production import, deployment, Project A work or commit occurred. Existing owner edits remain present.
