# Project B native futures persistence update

**Compiled:** 4 December 2026, 15:09 SAST  
**Evidence verification:** 4 December 2026, 15:06:00–15:06:22 SAST  
**Checkout:** isolated `JSE-Trading-Execution-Dash-dev`, `email-report-phase2`, HEAD `40c3dc2ec2572f079cc1d8b6e69d11ce1c52a966`  
**Status:** native-source historical persistence/API/chart path verified; automatic collection, ALMI availability and live/delayed status remain unverified.

## What is now verified

The original opaque ALSI CSV was preserved byte-for-byte and its SHA-256 rechecked:

* File: `runtime/project-b-audit/evidence/native-futures/2026-12-04/530d62e6-259e-4abf-a101-7bdaf61f2b3a`
* Size: 13,468 bytes; 154 CSV rows.
* SHA-256: `44865911b1bb130ec2de4bbd8b9e0b68e171f10bd573e5bb81634cbad08d5ec4`.
* Source: ViewPoint-associated `ALSI-DEC26.EDM`, displayed expiry 17 December 2026.
* A prior table observation and this CSV agree at 12:45 SAST: O/H/L/C/V `101522 / 101552 / 101488 / 101501 / 48`.

The futures-specific isolated SQLite store contains 154 raw-source rows and 153 eligible regular-session five-minute rows; one outside-session row is retained in raw evidence and excluded from eligible display. The last normalized row equals the raw CSV. Duplicate input with the same source hash is idempotent; a different source hash can be retained as a revision. The store was inspected read-only with SQLite URI `mode=ro` and `PRAGMA query_only=ON`.

* Store: `runtime/project-b-audit/project_b_futures.sqlite3` (139,264 bytes).
* Store SHA-256 at 15:06:22.404122 SAST: `3f3275c2842658f968f326fc8a73e05c96b9828d47345f77df6d563fe716e4bd`.
* Isolated store receipt: 4 December 2026, 14:53:22.318184 SAST.
* Raw CSV recovered into the audit workspace: 4 December 2026, 13:42:24.049826 SAST.
* Raw file last-write clock: 4 December 2026, 13:04:48 SAST. This is a filesystem clock, not a verified download-completion time.
* CSV source/publication and ViewPoint export-completion clocks were not available.

The isolated Project B API returned the same source SHA and final OHLCV. A temporary isolated Flask app with only the Project B blueprint returned HTTP 200. Playwright rendered 153 eligible bars and its visible tooltip matched the CSV/API at 12:45. The chart labelled the series as a captured replay, displayed the local receipt and identified that normalized OHLCV matches the raw CSV. Only GET requests were made, simulated execution was disabled, there were no page errors, and the temporary server was stopped. Two resource 404s were recorded (the initial synthetic-position lookup and favicon); neither altered the futures result.

## Files and verification

Implementation changes are isolated to:

* `project_b_futures_store.py` — raw CSV and normalized futures rows with provenance and revisions.
* `ingest_project_b_viewpoint_alsi.py` — explicit offline ingestion using pinned source evidence.
* `project_b_viewpoint_replay.py` — raw/store equality verification and read-only historical replay.
* `project_b_paper.py` — Project B API wiring; integrity failures return a local 503 instead of substituting synthetic data.
* `static/js/project-b-terminal.js` — visible capture receipt and CSV/normalized equality status.
* `test_project_b_viewpoint_replay.py` — ingestion idempotency, revisions, read-only GET, raw/store/API integrity and corruption handling.

The latest focused regression run passed **24 tests**. Python compilation, JavaScript syntax validation and `git diff --check` passed. The JSON records are:

* `runtime/project-b-audit/project_b_futures_store_verification_20261204.json`
* `runtime/project-b-audit/project_b_futures_ui_verification_20261204.json`
* `runtime/project-b-audit/viewpoint-guid-download-attribution-2026-12-04.json`

This is verified persistence and historical chart integration for the captured CSV. It is **not** automatic futures collection, live-feed verification, a fresh market quote, or evidence of trading entitlement.

## Download attribution and the worksheet collision

The earlier download used a GUID-like name. A read-only content/hash scan examined 268 stable CSV-shaped artifacts across three temporary Playwright download roots. The pinned ALSI SHA identified the matching artifact even though its name did not describe the instrument. Other contents matched equity rows for `ETF_STX40`, `ETF_STXRES`, `GFI`, `IMPJ` and `MTN`; 45 artifacts remained unattributed. Filenames alone were not treated as evidence of instrument identity. The attribution manifest is `runtime/project-b-audit/viewpoint-guid-download-attribution-2026-12-04.json`.

During native browser accessibility inspection, the displayed chart changed from `GPL.JSE` to `SOL.JSE` while a background collection process was active. This is consistent with the reported worksheet contention; it does not identify which process initiated each download. We did not retry input against that shared chart after the authorized computer-input path failed with `GetCursorPos failed: Access is denied (0x80070005)`. No chart, worksheet, account selector, collector or session was changed.

The owner-proposed separation is adopted for the next isolated collection design:

* Dedicated futures worksheet routing label: `ALMI`.
* Equity collection worksheet routing label: `SHARES`.
* The collector must verify worksheet **and** chart-widget identity **and** exact contract/security identity before download. A worksheet label is only a routing hint; it never substitutes for the returned security code.
* Serialize chart selection/export and wait for file stability/completion. Identify opaque downloads by content, instrument/time/interval validation and SHA-256, never by GUID filename.
* The Project B collector must not control or share Worksheet 2 with the existing equity collector.

The worksheets have **not** been renamed yet. The current interaction failure prevents us from safely applying the rename through this session. A one-time owner action is required: rename the dedicated Worksheet 3 used for Project B futures to `ALMI`, and the existing equity-collector worksheet to `SHARES`; leave the displayed contracts, futures account, permissions and active background collection unchanged. Then report that both labels are visible. The existing operational equity collector itself was not recoded here; that would cross the isolated-only boundary and requires separate authorization. Its future use of the `SHARES` label must be coordinated independently.

## Remaining limits and next executable task

1. After the owner confirms `ALMI` and `SHARES` worksheet labels, inspect only the dedicated futures worksheet through an authorized interaction route; do not use or compete for the shared equity worksheet.
2. Search ALMI by its actual description, record exact code and expiry, explicit quote/delay status, and acquire permitted native CSV evidence. Also obtain a fresh ALSI CSV if permitted. Preserve source bytes, acquisition clock and SHA separately.
3. Confirm applicable data-use rights before implementing automatic export/collection. If permitted, add isolated chart pinning, serialized export, bounded retries, stable-file detection and per-contract error states. Do not alter the operational equity collector or scheduler.
4. Reconcile exact native rows through raw CSV → isolated SQLite → API → visible tooltip. Keep stale/historical/replay distinct from live/delayed. Keep volume-dependent VWAP and executable sizing disabled while their semantics and contract/account terms are unverified.

## Preservation

No operational repository, database, scheduler, dashboard, collector, broker session or account setting was changed. No order was submitted; live execution remains disabled. No merge, deployment or commit was made. Existing dirty development changes remain preserved.
