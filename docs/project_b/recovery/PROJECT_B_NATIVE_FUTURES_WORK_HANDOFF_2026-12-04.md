# Project B Native Futures — Work Handoff

**Prepared:** 4 December 2026 (SAST)  
**Purpose:** Carry the native ViewPoint futures recovery forward at work without repeating the completed environment and synthetic-terminal audits.  
**Current disposition:** **Native futures export acquired; isolated historical integration verified; automatic collection and live/execution readiness remain incomplete.**

## 1. Executive summary

A ViewPoint-associated five-minute CSV for `ALSI-DEC26.EDM` was recovered from the local Playwright artifact directory. Its filename matches the GUID-like item previously seen in Edge Downloads, and its 12:45 SAST OHLCV row exactly matches the ViewPoint Table View row recorded during the earlier session. The Edge-managed download history could not be read, so the browser's download-completion receipt was not independently verified.

The raw CSV is preserved unchanged in the isolated development checkout. A small Project B historical-replay path now reads that captured file, serves it through the existing replay API, renders it in the existing terminal chart, and evaluates the existing opening-range hypothesis. The raw CSV, parsed bar, API response and chart tooltip agree. This verifies a **historical file-to-chart replay**, not ongoing collection or a live market feed.

No ALMI contract or CSV was obtained. Live versus delayed status, Volume meaning, data-use rights, current account-specific margins and costs are unresolved. Risk sizing and broker-order preparation must remain disabled until the necessary terms are verified.

## 2. Starting point and preservation

- Isolated checkout: `C:\Users\Deon\Documents\GitHub\JSE-Trading-Execution-Dash-dev`
- Branch: `email-report-phase2`
- HEAD at handoff: `40c3dc2ec2572f079cc1d8b6e69d11ce1c52a966`
- The checkout has existing modified and untracked files, including owner work and earlier Project B work. Nothing was reset, stashed, cleaned, committed or pushed. Recheck `git status --short` before the next work package and preserve all entries.
- This recovery did not modify operational master, production databases, the operational collector, scheduler settings, background services or broker sessions. No order was submitted; live execution remains disabled.
- The temporary isolated browser server used for verification has been stopped. Port 5001 was confirmed not listening after verification.
- P0.0–P0.3B and M0 remain accepted. Do not reopen them, create P0.4, begin Project A, or treat this handoff as authorization for operational integration.

## 3. Recovered source artifact and provenance

| Field | Verified value |
| --- | --- |
| Artifact path | `runtime/project-b-audit/evidence/native-futures/2026-12-04/530d62e6-259e-4abf-a101-7bdaf61f2b3a` |
| Size | 13,468 bytes |
| SHA-256 | `44865911b1bb130ec2de4bbd8b9e0b68e171f10bd573e5bb81634cbad08d5ec4` |
| CSV rows / columns | 154 data rows; 8 columns |
| Header | `Date, Open, High, Low, Close, % Change, % Change vs Average, Volume` |
| Instrument association | `ALSI-DEC26.EDM` |
| Displayed expiry | `17DEC26` |
| ViewPoint interval | Five minutes |
| Matched Table View row | 4 Dec 2026 12:45 SAST; O/H/L/C `101522 / 101552 / 101488 / 101501`; Volume `48` |
| Filesystem created / last write | 13:04:47 / 13:04:48 SAST |
| Recovered into audit evidence | 13:42:24.049826 SAST |
| Browser verification | 13:51:10.700182 SAST |

The clocks above record different events. Filesystem timestamps do not prove download completion. The Edge history database was locked, so there is no verified browser receipt time, original publication time, or download-completion time. The artifact is strongly correlated to the prior ViewPoint export by its GUID-like name, filesystem timing and exact Table View row match; keep that distinction explicit.

The adjacent `.provenance.json` is an audit sidecar, not part of the original bytes. Do not edit the raw artifact. If it is copied for another isolated task, verify the SHA-256 first and preserve the original path.

## 4. What the data does and does not establish

### Established for this historical capture

- The source CSV contains one OHLCV record per timestamp; Open and Close are fields on the same five-minute bar.
- `Date` values are ISO-8601 UTC (`Z`). For example, `2026-12-04T10:45:00Z` converts to 12:45 SAST (UTC+02:00), matching the recorded ViewPoint table row.
- The raw values are retained as futures index-point scale. No equity cents-to-rands conversion is applied.
- There are 154 source rows, 153 of which fall inside the published JSE regular session used for this research view. One 18:40 SAST row is retained in the raw evidence but excluded from chart/hypothesis input as out of session.
- Five-minute interval-start semantics are inferred from the row match and the established ViewPoint CSV convention. Independent IRESS documentation confirming the bar boundary was not found. Replay uses timestamp + five minutes as its simulated decision time; that is not the provider's original availability time.
- The displayed chart range had previously ended at 12:55 while the latest table row was 12:45. The recovered CSV contains the 12:45 row; it does not explain the 12:55 chart-axis endpoint.

### Still unknown

- Whether the capture was live, delayed or stale when displayed.
- Whether `Volume` represents contract count or another aggregation, so VWAP is unavailable for this source.
- Whether automated collection, persistent local storage, or redistribution is permitted by the applicable ViewPoint/JSE terms.
- Whether the account has current trading entitlement for ALSI or ALMI.
- The exact active ALMI instrument identifier and expiry.
- Current account-specific multipliers, tick values, margin, brokerage, exchange/clearing fees and other costs.

Do not call this a real-time feed, a complete session, or proof of trading entitlement. Do not infer missing contract facts from an index value or an older public product page.

## 5. Isolated implementation and verification

### Files added or changed for this native replay slice

- `project_b_viewpoint_replay.py` — hash- and provenance-checked parser and historical packet builder for the captured futures CSV; outputs the existing `IntradayBar` contract and keeps source units.
- `project_b_paper.py` — existing Project B replay API dispatches the captured ALSI instrument to this source. Missing evidence returns a localized unavailable response.
- `static/js/project-b-terminal.js` — labels the source as historical captured replay, retains the source timestamp in the tooltip and prevents the historical capture from enabling trade workflow.
- `templates/project_b_terminal.html` — exposes the clearly labelled captured-replay selection.
- `test_project_b_viewpoint_replay.py` — focused parser, API, hypothesis and read-only workflow regression coverage.

The native capture is read from the immutable raw file on API GET. No normalized futures-bar SQLite table, automatic ViewPoint collection, scheduled monitor integration, or operational chart connection was implemented. The current Project B replay path and the historical Portara/CQG replay remain separate.

### Verification results

- Focused tests: **39 passed** across the ViewPoint replay, historical replay, hypothesis, replay API, paper workflow and cost suites using the checkout `.venv` Python.
- Python compilation, `node --check static/js/project-b-terminal.js`, and `git diff --check`: passed.
- Headless Playwright loaded an isolated Flask app that registered only the Project B blueprint; no operational dashboard or PostgreSQL connection was used.
- The API supplied 154 source rows and 153 eligible five-minute bars. The chart displayed all 153. The final tooltip matched the raw and API 12:45 row exactly.
- Thirty-minute bars span 1,800 seconds; incomplete intervals were not synthesized.
- Opening Range returned an available historical evaluation with no signal. VWAP was unavailable because source volume semantics are unknown.
- Historical trade simulation stayed disabled. Browser requests were GET-only; there were zero page errors. One expected 404 GET checked for a nonexistent position in an initial synthetic fixture; no store was created.
- No screenshot was used to establish market prices. The value comparison was from the raw CSV, API response and rendered chart tooltip.
- The full 2,363-test development suite is earlier checkpoint evidence, not rerun as part of this native slice.

Machine evidence: `runtime/project-b-audit/viewpoint-native-capture-ui.json`.

## 6. Reuse findings for the next collection implementation

Existing Strategy Radar ViewPoint code provides reusable mechanics, but its current parser and instrument assumptions are equity-specific:

- `application/strategy_radar/viewpoint_collector.py::_viewpoint_chart` selects the first page exposing Table View. It does not pin a specific chart widget when multiple charts are present.
- `viewpoint_collector.py::_export` uses a Playwright download event, opens Table View, and handles the equity export path.
- `ViewPointCollector.export_watches` maps `.JSE` symbols and sends parsed rows into `IntradayCache`.
- `application/strategy_radar/intraday_adapters.py::viewpoint_table_csv` validates `.JSE` symbols, normalizes `ZAR_CENTS`, and assumes share-volume semantics. Do not pass futures data through it.
- `application/strategy_radar/intraday_store.py::IntradayCache` already has useful raw-evidence, hash, duplicate/revision and provenance patterns, but it is Strategy Radar-owned. Do not write Project B futures bars there without an explicit ownership design.

The safest next design is a small futures-specific adapter that may reuse the browser lifecycle, download-event handling, bounded request queue and hashing patterns. It must identify the intended chart/widget and serialize selection/export so another chart cannot redirect the download. Parse source units and timestamps independently. Add persistence only to an isolated Project B store after the data contract and permitted use are clear. A collection failure for one contract must not stop unrelated instruments or the existing equity collector.

## 7. Contract and cost research disposition

Public references provide historical context but do not yet support executable sizing:

- JSE's older index futures specification gives point multipliers but contains conflicting ALMI tick/display wording; the 2010 ALMI notice is also historical.
- The public Standard Bank OST futures page lists point values, margins and brokerage, but does not establish current account-specific requirements; its margins can change.
- The surfaced JSE EDM initial-margin file was dated 19 October 2026 and was not parsed and verified against the selected account/contract.
- The JSE price-list PDF reviewed is effective 1 August 2016 and is not a current fee schedule.

Sources and specific findings are recorded in [PROJECT_B_CONTRACT_SPECIFICATIONS.md](PROJECT_B_CONTRACT_SPECIFICATIONS.md), including the [JSE derivatives page](https://www.jse.co.za/trade/derivitive-market/equity-derivatives), [JSE historical contract specifications](https://www.jse.co.za/sites/default/files/jse_document_manager/RW/Internal/Equity%20Index%20Futures/ContractSpecifications.pdf), [JSE historical ALMI notice](https://clientportal.jse.co.za/Content/JSENoticesandCircularsItems/NoteF4384.pdf), [OST futures page](https://onlinesharetrading.standardbank.co.za/standimg/OST/futures.html), and [JSE EDM initial margin directory](https://clientportal.jse.co.za/downloadable-files?RequestNode=%2FInitial+Margin+Parameter+Data%2FOfficial+Initial+Margin+Parameters%2FEDM).

Until current terms are verified, keep margin, contract count, gearing, monetary risk, all-in cost and broker-ready order preparation disabled. An illustrative worksheet must be visibly labelled illustrative and must not feed executable instructions.

## 8. Next work at the desk

### Owner's ViewPoint evidence step

Use the already-authenticated ViewPoint session. Keep the existing collector/background chart intact; use a separate chart widget or worksheet. Do not place orders, change subscriptions, expose credentials, or change account selectors/permissions under this handoff. If the required futures account is not already selected and access depends on changing it, pause and get that separate owner decision.

1. In the separate chart, search for ALMI by its human-readable instrument description. Record the exact contract identifier and displayed expiry returned by Security Search; do not guess a symbol.
2. If a contract is available, set five-minute periodicity, enable **Show Additional Columns**, open Table View, and verify Date, Open, High, Low, Close and Volume.
3. Record the source timestamp and any explicit live/delayed indicator from the platform. Do not infer the status from how recent a row looks.
4. If permitted by the account terms, download a small native CSV without changing the background chart. Retain original bytes and record the acquisition clock separately from source timestamps. Send/save it only in the isolated audit evidence folder, outside any import inbox.
5. If ALMI is unavailable, preserve the exact search outcome and any displayed access limitation. Do not invent an instrument ID or treat a blank search as proof of missing entitlement unless the UI states that.
6. If time permits, obtain a fresh small ALSI CSV from its separate chart as well. This would help establish current source status, but it still would not alone prove an automatic feed.

CSV values, not chart pixels, are the price evidence. A screenshot may document the visible status or search result, but it must not substitute for the raw CSV comparison.

### Next isolated engineering sequence

1. Verify the checkout branch, HEAD and dirty status; read this handoff and the linked native reports. Do not repeat the entire Project B audit.
2. Validate any newly supplied CSV's bytes, hash, header, row count, instrument identity and clocks before parsing. Preserve a copy unchanged.
3. Establish source timezone, timestamp boundary, unit scale, Volume meaning, session treatment, revisions and partial-bar rules from actual source evidence. Keep unknowns explicit.
4. If permission and source semantics support it, implement the smallest isolated futures adapter and Project B SQLite persistence. Include contract ID/expiry, raw-source hash, source time, acquisition/receipt time, interval, units, completion state and revisions. Do not reuse the equity cents parser.
5. Compare one chosen raw row through parsing, isolated storage, API and visible tooltip. Test duplicate, changed/revised, missing, incomplete and out-of-session data. Test that a failed instrument remains local.
6. Evaluate only eligible completed bars. Keep VWAP unavailable until volume meaning is established. Preserve historical and synthetic replay labels; never silently substitute them for native live data.
7. Only after manual file-path verification succeeds, design controlled automated collection using the existing browser/download lifecycle. Pin the chart widget and serialize export activity. Do not activate or change the operational collector or scheduler.
8. Run focused tests after each repair and the broader existing suite at the end of the meaningful isolated package. Verify swing workspace behavior remains unaffected.
9. Update the canonical checkpoint, provenance, reuse analysis, contract evidence and next prompt. Report export acquisition, replay integration, persistent storage, automatic collection, live/delayed status and visible verification as separate outcomes.

## 9. Evidence-based acceptance labels

Use the most precise label supported by the next evidence:

- **Native futures export acquired but integration incomplete** — current status.
- **Native futures ingestion verified** — only after permitted native data flows through isolated collection/storage/API/chart and is independently compared end to end. Historical replay alone does not qualify as live automatic collection.
- **Native futures table verified but export unavailable** — only if the table is directly observed but no raw export is obtained.
- **Blocked by a specific access or data dependency** — name the exact missing access, permission, feed field or artifact.

Never claim live collection, trading entitlement, execution readiness or profitability from this capture.

## 10. Related handoff files

- [Native recovery report](PROJECT_B_NATIVE_FUTURES_RECOVERY.md)
- [Native data provenance](PROJECT_B_NATIVE_DATA_PROVENANCE.md)
- [Collector reuse analysis](PROJECT_B_COLLECTOR_REUSE_ANALYSIS.md)
- [Contract specification evidence](PROJECT_B_CONTRACT_SPECIFICATIONS.md)
- [Native integration test results](PROJECT_B_NATIVE_INTEGRATION_TEST_RESULTS.md)
- [Next executable prompt](PROJECT_B_NEXT_EXECUTABLE_PROMPT.md)
- [Canonical recovery checkpoint](PROJECT_B_RECOVERY_CHECKPOINT.md)
- Raw machine evidence: `runtime/project-b-audit/viewpoint-native-capture-ui.json`
- Raw native CSV: `runtime/project-b-audit/evidence/native-futures/2026-12-04/530d62e6-259e-4abf-a101-7bdaf61f2b3a`
