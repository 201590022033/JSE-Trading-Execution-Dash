# Project B futures data evidence

**Review date:** 4 December 2026, SAST. This report records access actually observed and separates it from historical evidence.

## Existing authenticated ViewPoint surface

- Existing Edge address is `https://viewpoint.iress.co.za/st/`. Accessibility inspection showed the ViewPoint header marked Online and chart widgets for equity symbols. No ALMI or ALSI contract, futures price, timestamp, delay flag, five-minute history, tick stream or futures security search result was visible.
- The same Edge window contains Standard Online Share Trading frames with “Sorry your session has expired. Please logon again.” No login credentials were entered.
- Computer-use could read the UI tree but a click on the chart’s Security Search failed with Windows `GetCursorPos failed: Access is denied (0x80070005)`. The existing Edge processes do not expose a remote-debugging port, so Playwright could not attach to that authenticated profile. No parallel login or profile was created.
- **Current entitlement/data conclusion:** ViewPoint application session appears online, but ALMI/ALSI entitlement and native futures market-data status are not established. Do not label current futures data LIVE or DELAYED.

## Previously retained OST exports

Source: `runtime/project-b/ost-history/2026-11-30/receipt.json` and the two untouched HTML-table `.xls` downloads.

| Contract | Rows / coverage | File SHA-256 | Evidence limit |
|---|---|---|---|
| ALMI DEC-26 | 60 daily rows, 4 Sep–30 Nov 2026 | `139edba0c21faefa5cd040535c10e387a79b21e40cdce81f9c7c686b5c04caab` | No Open field or intraday data; final session was provisional while market open. File modified time is acquisition time, not market observation time. |
| ALSI DEC-26 | 60 daily rows, 4 Sep–30 Nov 2026 | `080ad46724151152fba86097c34dc91fbd2139e1a78ceaa22d092e6e6f4359c0` | No Open field or intraday data; final session was provisional while market open. File modified time is acquisition time, not market observation time. |

Receipt records `STANDARD_BANK_OST`, `research_only=true`, and that the OST page allowed personal spreadsheet charts/calculations. It does not establish automation, redistribution, streaming, licensed five-minute history, or API rights. Files were not modified or imported.

## Account and exchange terms

- Prior 30 November OST observation: DEC-26 ALMI/ALSI listings and five-level panels; quote pane said Live while route said delayed. OST stated this account could not trade Index Futures. Current account eligibility has not been rechecked because its session timed out.
- Prior 1 December authenticated account Cost Structure showed Index Futures brokerage of R12.50 per contract (R12.50 minimum), excluding VAT. This is a dated brokerage component only; it does not establish all-in costs, spread, slippage, exchange pass-through, current margin or current eligibility.
- JSE’s linked 2012 contract sheet identifies ALMI with J200 and R1/point, but its displayed minimum-movement wording says one index point (R10) on screen, which conflicts with the stated multiplier. It is stale for current tick/expiry/roll decisions.
- Standard Bank’s public futures information page describes ALSI at R10/point and ALMI at R1/point, with margin figures on that public page. Those figures are not current account terms and were not loaded into Project B.
- The current JSE Market Data Policies page identifies a separate historical-data policy and market-data fee/licensing regime. A visible platform export does not grant automated collection or redistribution rights.

## R1 answers

| Question | Result |
|---|---|
| Can this account currently access ALMI or ALSI? | Unable to verify; historical 30 Nov page said account could not trade Index Futures; no current account check. |
| Futures data LIVE, DELAYED or unavailable? | Unverified. ViewPoint Online banner is application/session status, not quote entitlement or freshness. |
| Active contract identifier / expiry / roll? | DEC-26 contract labels existed on 30 Nov; current active selection, expiry/roll schedule and settlement terms not freshly verified. |
| Native five-minute and historical intraday bars? | Not verified in ViewPoint. Existing exports are daily only. |
| Export/automation permission? | Personal spreadsheet use was described for the daily OST page; automation, API, storage and redistribution rights remain unverified. |
| Streaming/tick access? | Not verified. |
| Current multiplier/tick/margins/costs? | Public point-value references exist; current tick conflict, broker margin and complete account charges remain unverified. |

## Shortest recovery route

With the normal signed-in session available, use ViewPoint Security Search to open the currently listed ALMI and ALSI contracts, inspect the quote’s provider timestamp and delay/live status, select the native 5-minute chart and verify whether table/export is offered. Separately inspect the current account product/entitlement and cost/contract pages. Confirm permitted personal automated storage with the broker/JSE terms. Capture only the contract/product state, quote status, required terms and a small authorized sample with separate source and acquisition clocks. No subscription change or order is part of this request.

## Authoritative references reviewed

- [JSE 2012 index futures contract specifications](https://www.jse.co.za/sites/default/files/jse_document_manager/RW/Internal/Equity%20Index%20Futures/ContractSpecifications.pdf) — historical, not current enough to set ticks or rollover.
- [Standard Bank OST public futures information](https://onlinesharetrading.standardbank.co.za/standimg/OST/futures.html) — public explanation, not account entitlement or account-specific current margin.
- [JSE Market Data Policies](https://marketdataconnect.jse.co.za/pages/market-data-policies) — policy page references historical data/licensing; contents could not be fully opened by the search tool.
- Existing detailed local records: `docs/m3/M3_EXECUTION.md` and `docs/m3/M3_PREFLIGHT_FINDINGS.md` in the development checkout.

## 4 December ViewPoint recheck and CSV/dashboard reconciliation — 11:04 SAST

- ViewPoint remained at `https://viewpoint.iress.co.za/st/`; the visible chart was MTN.JSE at 5-minute periodicity. Its symbol changed while the window was being observed, consistent with the owner’s report that a background task is reusing the first chart. I did not select or alter that chart, change the account, or use OST as a data source. The second chart widget was not created: accessibility clicks on the embedded chart surface resolved to a non-target `Chrome Legacy Window`, so I stopped instead of changing the active chart blindly.
- A read-only query of the operational SQLite cache at `runtime/local-swing-data/strategy-radar/intraday.sqlite3`, followed by the existing `merge_bars` normalizer, found **170 retained MTN CSV row records → 25 merged bars** for 4 December. The merged bar starts run from 09:00 to 11:00 SAST with **24 consecutive five-minute gaps**, not 30-minute bars. Each row contains Date plus Open, High, Low, Close, and Volume; the two percentage columns are also retained. Open and Close are fields on each timestamped bar, not separate observations.
- The newest row is 11:00–11:05 SAST, received at 11:02:04.775814 SAST. Its raw Close is 23085 ZAR cents and the merged dashboard value is R230.85; it remains provisional because that interval had not ended at receipt. The preceding 10:55–11:00 bar is now complete at R230.88. This confirms the intended cents-to-rand conversion and five-minute clock handling on the current MTN equity CSV path.
- Latest cache-reported source file: `MTN.JSE (20261204110000000 _ 20261202141000000).csv`; SHA-256 recorded on its rows: `6820246651055415bed072458086a8730dbdb5aa2efc1d4ee3805e55c56ffac7`. The file itself was not present in the default Downloads folder, so I could not independently re-hash the original full CSV; the cache retains the per-row raw values and source hash.
- Code trace: `viewpoint_table_csv` stores raw values as `ZAR_CENTS` and the selected 5/30-minute interval; `merge_bars` divides price fields by 100; the Strategy Radar API uses that merge and labels its source `MANUAL_OR_IMPORTED_ONLY`; the UI displays the merged values with `R`. The 13 focused `test_strategy_radar_intraday_integration.py` tests pass.
- Scope limit: this verifies the existing equity CSV ingestion path, not native ALMI/ALSI futures. The parser accepts `.JSE` equity symbols and applies the owner-accepted cents convention; it is not a futures adapter and cannot safely be generalized to every table or contract unit. It also trusts the selected interval supplied with the import; future imports must preserve the ViewPoint periodicity and compare it with actual Date rows, not infer it from sparse chart-axis labels. The Project B terminal still uses its explicitly labelled synthetic fixture and is not wired to these CSV records.
- **Futures disposition unchanged:** no futures-account selection, active ALMI/ALSI contract, futures quote clock/delay, or native futures CSV was verified in this pass. Do not mark futures data LIVE or DELAYED, and do not use the equity conversion as a futures unit rule.

## Exact CSV-to-dashboard reconciliation — 12 November MTN export

The owner’s warning about cents, five-minute rows and OHLC fields was checked against the untouched downloaded CSV and the retained operational SQLite records. The comparison key was instrument + interval + canonical UTC bar start.

- Original file: `C:\Users\Deon\Downloads\MTN.JSE (20261112095500000 _ 20261112092000000).csv`; SHA-256 `d64f5286d80d81995f75343ef48bceff96ff137d2c278ee8f63cdd4236a4bcd3`.
- File modified clock: 12 Nov 2026 09:56:16 SAST. The corresponding retained import receipt is 12 Nov 2026 10:14:23.851531 SAST. These are file-modified and cache-receipt clocks, respectively.
- The CSV contains eight `Date` rows from 09:20 to 09:55 SAST, every five minutes. Each row has one Open, High, Low, Close and Volume value. They are not separate Open and Close observations or 30-minute bars.
- All eight original raw rows match the retained source row values. For this accepted MTN equity convention, raw OHLC cents are divided by 100 to show rand; volume remains shares. The exact 5-minute comparison passes numerically on six rows (format-only `231.00`/`231` differences compare equal).
- Two rows differ from the dashboard’s currently selected five-minute API revision. At 09:20, this CSV is flat at R230.32 with volume 332; the current merged API has O/H/L/C `R231.83/R231.85/R230.32/R230.32`, volume 17,678. At 09:55, this CSV is flat at R230.98 with volume 477; the API has `R230.98/R230.98/R230.55/R230.55`, volume 17,679.
- The API’s selected values at both times trace to a later retained full-range export, hash `2b3f4fc53108ebc4a6bc3c37e13486287b5967dfce034ab6588fdd4f8a9e09ad`, received 4 Dec 2026 10:31:15.491628 SAST. `merge_bars` selects the latest receipt for each source field and keeps prior differing values in its `revisions` list. The parser’s cents conversion and five-minute timestamp handling are not the cause of these two differences; the CSV snapshots differ for the same instrument/interval/start. The precise provider-side reason for those revised bar values is not established.
- The Strategy Radar API retains revision provenance, but its small ViewPoint evidence line shows the selected bar values without the earlier revision details. This is a display limitation to address before relying on a Project B connection. Project B remains disconnected from this equity CSV path.

Machine-readable comparison and the read-only reproduction script are in `runtime/project-b-audit/viewpoint-csv-reconciliation.json` and `runtime/project-b-audit/compare_viewpoint_csv.py` in the isolated development checkout. The artifact does not copy or alter the source CSV or operational database. The focused 13-test CSV integration suite also passes; those tests verify parser rules, not resolution of competing export revisions.

## 4 December native ViewPoint retry after owner guidance — 11:45 SAST

- Reopened the already-running Edge window at the existing ViewPoint address. Its accessibility tree reported ViewPoint `Online`, showed the existing chart widget controls (including Security Search and Table View), and displayed the broker username without being recorded here. This confirms the application session state only; it does not prove a futures quote entitlement.
- The visible chart symbol changed between observations, consistent with the owner's warning that a background process reuses the first chart. No symbol was selected, no widget was added, and no screenshot was used as price evidence.
- The current accessibility tree did not expose an account selector. A UI Automation click on the existing `Add widget` button and the window `Raise` action both failed before input with `GetCursorPos failed: Access is denied (0x80070005)`. The supported browser connector inventory contains the in-app browser and MCP Apps only; it has no external Edge tab connector. No duplicate profile or login was opened.
- This is an input-path limitation, not a finding that the futures account or entitlement is absent. The owner’s exact instruction to select the futures account at the top and use a separate chart is retained for the next attempt once the authenticated Edge window accepts computer input. Inspect native CSV/table rows and their selected columns; do not infer prices from chart pixels.
- No OST page was activated, no credentials were entered, no broker order was prepared or submitted, and no ViewPoint workspace/account/chart state was changed in this retry.

## 4 December retained ALSI sample replay and CSV/chart reconciliation — 12:22 SAST

- The authorized local Portara/CQG sample is `runtime/project-b/external-samples/portara/ALSI2026M-1m.txt`; its SHA-256 rechecked as `3540bae3b630eb71bb6fec0c61b72d4c79ea15fb29b7a7378693f5e168777acf` (49,163 bytes). The sidecar records acquisition at 4 Dec 2026 10:09:02 SAST, `America/Chicago` source time, local isolated-replay use, and that this is a complimentary sample rather than a purchased full dataset. The vendor's [ALSI page](https://portaracqg.com/futures/int/alsi/) says the displayed/downloaded sample defaults to Chicago local time; its formatted export options identify the timestamp as start-of-bar and allow Johannesburg exchange time. The [vendor tutorial](https://portaracqg.com/futures-data-tutorials/) also describes Chicago timestamps in the raw CQG files. This confirms the local receipt's timezone setting, not a full data license or a live feed.
- A reproducible local test found why the previously present ALSI replay adapter could not load: it emitted `timeframe="1m"`, but the shared `intraday_data.TIMEFRAMES` contract did not permit one-minute bars. Added one-minute duration support (`60` seconds) without changing existing timeframe values. The other existing interval checks remain intact.
- The original sample has 1,068 one-minute rows over 11–12 June 2026. Its first row is a bar beginning 11 June 01:38 Chicago / 08:38 SAST. Each row's Date and Time identify that single one-minute bar; its Open, High, Low, Close and Volume are fields on that bar. These are ALSI futures index-price values, not share cents; no `/100` or `×100` conversion is applied.
- Existing `intraday_sessions.aggregate` converts only complete intervals. It produced 211 complete five-minute bars and omitted five incomplete buckets containing source gaps. The first complete bucket begins 08:40 SAST and ends 08:45. Recalculation from its five one-minute rows exactly matches O/H/L/C/V `101284 / 101358 / 101274 / 101327 / 30`. No missing minute is filled or passed off as a complete candle.
- The isolated terminal now offers the historical ALSI sample as a separate read-only data choice, labelled `HISTORICAL RESEARCH REPLAY`. All 211 API five-minute bars rendered in the isolated browser, and its final visible tooltip matched the API record exactly: 12 June 17:25–17:30 SAST, O/H/L/C `104818 / 105000 / 104792 / 104908`, volume `192`. The selected 30-minute records each span exactly 1,800 seconds; larger gaps between bars are omitted incomplete buckets or the overnight break, not a different interpretation of OHLC fields. The browser check at 12:19:53 SAST had zero uncaught page errors and no non-GET requests. Two browser console 404s were expected missing-position lookups on the synthetic fixture while switching into and back out of historical mode; the historical sample path skips that lookup.
- The historical mode permits charting and hypothesis evaluation but disables simulated position, notice, report and order-note writes. A test POST is rejected before the isolated SQLite store is opened. The selected `impulse_long` evaluation returned “Available evaluation · no signal”; the sample is not evidence of strategy profitability.
- The reported MTN equity CSV discrepancy remains separate: its accepted cents-to-rand convention applies only to the verified equity parser. The comparison found two same-key source revisions retained from later exports; the cause remains unknown. Do not generalize MTN's unit scale to ALSI or treat source-revision differences as chart conversion defects.
- Machine evidence and reproduction: `runtime/project-b-audit/portara-alsi-sample-reconciliation.json`, `runtime/project-b-audit/project-b-portara-sample-ui-audit.json`, `runtime/project-b-audit/reconcile_portara_alsi_sample.py`, and `runtime/project-b-audit/project_b_portara_sample_ui_audit.py`.
- Live futures entitlement, current contract/expiry, broker margin, full fees, and automated ViewPoint acquisition remain unverified. ViewPoint's account selector was not changed because native input remained access-denied. The sample replay is historical research only; financial sizing and execution remain unavailable.

## 4 December existing Edge read-only recheck — time not independently captured

- `@oai/sky` listed the already-open Edge window and its accessibility tree identified the embedded ViewPoint page at `https://viewpoint.iress.co.za/st/`. The page header reported Online and exposed Add widget, Security Search and Table View. The current chart control showed GPL.JSE. This is session/page state, not evidence of futures entitlement or live futures quotes.
- The owner-requested Add widget input and subsequent Edge activation both failed with Windows `GetCursorPos failed: Access is denied (0x80070005)`. A fresh accessibility observation still showed the original chart layout. No futures account selection, chart change, CSV/table extraction, or download was completed. The exact interaction timestamp was not captured; do not treat the report update clock as the observation clock.
- The raw accessibility tree was not saved because it included unrelated account and contact details. This computer-use input failure does not establish that ALMI/ALSI access is absent. No second login/profile was opened, and no existing session was logged out.
- Shortest recovery step: restore authorized native input to the existing Edge window, then follow the owner's separate-chart and futures-account instructions. Read Table View/CSV fields and source clocks directly; use the actual sample header to verify units and interval. No chart screenshot should substitute for CSV values.

## Later native ViewPoint CSV recovery — 4 December 2026, 13:59 SAST

This update supersedes the earlier R1 conclusion that no ViewPoint futures CSV had been recovered. The historical checkpoint above is retained as a timestamped record of the earlier state.

- An opaque file recovered from the local Playwright artifact directory matches the GUID-like item observed in the Edge Downloads pane. It is preserved unchanged at `runtime/project-b-audit/evidence/native-futures/2026-12-04/530d62e6-259e-4abf-a101-7bdaf61f2b3a`, 13,468 bytes, SHA-256 `44865911b1bb130ec2de4bbd8b9e0b68e171f10bd573e5bb81634cbad08d5ec4`.
- Its CSV contains 154 data rows and its `ALSI-DEC26.EDM` 12:45 SAST OHLCV exactly matches the earlier direct Table View observation. The separate Edge download receipt remains unverified because the browser history database was locked; filesystem times are not treated as download-completion evidence.
- The isolated parser/API/chart path now serves this artifact only as historical replay. Its 13:51 SAST browser evidence confirms raw/API/visible tooltip equality. It does not verify automatic live collection, ALMI, quote delay status, data-use rights or current account terms.
- See `PROJECT_B_NATIVE_DATA_PROVENANCE.md`, `PROJECT_B_NATIVE_FUTURES_RECOVERY.md` and `PROJECT_B_NATIVE_INTEGRATION_TEST_RESULTS.md` for detailed clocks, unit/timestamp treatment, tests and limits.

## Later owner-assisted ViewPoint target inspection — recorded 4 December 2026, 19:17 SAST

This supersedes earlier statements that no ALMI chart or code was visible. The existing authenticated Edge window exposed `COLLECTOR` / `Chart_48` with a five-minute GFI.JSE chart, `SHARES` / `Chart_46` with a thirty-minute IMP.JSE chart, and `ALMI` / `Chart_67` with a five-minute `ALSIMN-DEC26.EDM` chart. The owner selected each worksheet; computer-use input still failed with Windows access denied. The ViewPoint header remained Online although the separate OST page showed a session-expired notice. A read-only check at 19:20 SAST found the operational collector heartbeat updating and the collector and monitor processes present. No CSV, source quote clock, delay status, account-specific data-use permission, exact expiry or trading terms were obtained in this observation. The observed `ALSIMN-DEC26.EDM` code is distinct from the retained `ALSI-DEC26.EDM` CSV; no substitution or ALMI ingestion was made. Full sanitized details: `VIEWPOINT_TARGET_OBSERVATION_2026-12-04.md`.
