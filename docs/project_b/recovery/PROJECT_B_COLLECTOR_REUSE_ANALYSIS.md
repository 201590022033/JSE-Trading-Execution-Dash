# Project B collector reuse analysis

## Existing ViewPoint collection path

The repository already has a capable read-only equity export path:

1. `application/strategy_radar/viewpoint_collector.py::_viewpoint_chart` (line 23) selects the first ViewPoint page exposing Table View. It does not identify or pin a specific chart widget among several charts.
2. `_export` (line 125) opens Security Search if needed, expects an exact five-minute chart symbol, opens Table View, ensures Volume is visible and waits for a Playwright download event. It validates the export name against the existing equity format.
3. `ViewPointCollector.export_watches` (line 238) maps watch IDs through Strategy Radar's equity mappings, builds `<symbol>.JSE`, parses the returned bytes with `viewpoint_table_csv`, hashes the export and retains new rows in `IntradayCache`.
4. `ViewPointCollector.serve` (line 308) services the existing request queue while the collector-owned browser is open. The queue uses a heartbeat and bounded timeout/retry behavior.
5. `application/strategy_radar/intraday_adapters.py::viewpoint_table_csv` (line 40) is explicitly an equity parser: its JSE ticker validation, `ZAR_CENTS` normalization and share-volume assumptions must not be applied to futures.
6. `application/strategy_radar/intraday_store.py::IntradayCache` (line 259) provides a versioned SQLite cache, raw evidence retention, duplicate/revision merge and provenance fields for the existing Strategy Radar pipeline.

## Existing Project B path

The isolated Project B terminal's API is `project_b_paper.py::replay_fixture` (line 52). It dispatches `ALSI-DEC26.EDM` to `project_b_viewpoint_replay.py::load_viewpoint_alsi_capture` and `build_viewpoint_alsi_packet`. The parser emits the existing `IntradayBar` contract and the existing aggregation and hypothesis engine supplies the replay response. The terminal renders that response through `static/js/project-b-terminal.js` and `templates/project_b_terminal.html`.

This is a direct, repeatable raw-file-to-API-to-chart path. It does not use or write the Strategy Radar `IntradayCache`, and it does not persist normalized Project B OHLCV rows to SQLite. The raw source artifact remains the durable evidence. The historical Portara adapter remains a distinct source path.

## Reuse assessment

| Capability | Reuse | Required boundary |
| --- | --- | --- |
| Signed-in ViewPoint browser lifecycle, browser profile, request queue and bounded waits | Reuse as technical reference | Do not interrupt or retarget the operational collector during this task. |
| Table View, five-minute periodicity, additional columns and completed download event | Reuse after controlled validation | A separate chart/widget identity must be selected; the existing helper only identifies a page. |
| Raw hash, immutable evidence and receipt structure | Reuse | Carry source/receipt clocks separately; keep evidence outside the live inbox. |
| Existing OHLCV object and 5-minute aggregation | Reuse | Map raw futures values in index points; never pass through the equity-cent normalization. |
| Existing Project B API, chart renderer and hypothesis engine | Reuse | Keep historical capture distinct from live/delayed collection and disable financially consequential actions without verified terms. |
| Strategy Radar `IntradayCache` | Potentially reusable only in an isolated Project B runtime | It is currently owned by the Strategy Radar collection path. Do not point Project B at an operational/shared cache without explicit routing proof. |

## Futures incompatibilities in the current collector

- Futures ID `ALSI-DEC26.EDM` is not present in the current equity-only symbol map. Without a dedicated source mapping, the collector returns `MAPPING_UNAVAILABLE`.
- The collector constructs `.JSE` symbols and validates `.JSE` export names. A ViewPoint EDM future identifier is not an equity `.JSE` symbol.
- `viewpoint_table_csv` requires an equity ticker and writes `ZAR_CENTS`; its CSV Volume is treated as a share count. Direct reuse would mislabel ALSI values.
- `_viewpoint_chart` chooses the first matching page, while the user reports a background job can change the currently selected chart. Multiple chart widgets therefore need explicit selection/verification and a serialized download lock; current code does not guarantee that the selected widget is the futures chart.
- Existing caching preserves source hashes and revisions, but the new Project B route currently rereads the audit artifact and has no normalized-bar persistence or automated freshness schedule.

## Safe next collector design

1. Keep `ALSI-DEC26.EDM` and a future ALMI contract as explicit futures identities; never reuse the public-equity mapping table.
2. Add instrument-specific widget selection that verifies the exact selected contract before opening Table View. Serialize download and selection actions so another collector cannot redirect the chart mid-request.
3. Use a futures header/semantic validator, immutable raw bytes, SHA-256, acquisition receipt, source UTC time, receipt time and source status. Preserve the raw `Volume` label until its unit is confirmed.
4. Deduplicate by contract, interval and source timestamp. Store revisions separately. Never promote an in-progress bar to complete; handle gaps and out-of-session rows locally.
5. Reuse the `IntradayBar` contract and existing Project B API/chart. Persist in an isolated, explicitly configured Project B SQLite store only after its ownership and backup behavior are verified.
6. Return per-instrument states and retry independently. An ALSI/ALMI lookup or download failure must not interrupt MTN/equity collection or the other index future.
7. Keep activation out of the operational scheduler until separately authorized. First verify a manual CSV and a focused isolated collector test; then prove automatic collection in an isolated runtime.

No operational collector, schedule, database or signed-in session was changed in this work package.
