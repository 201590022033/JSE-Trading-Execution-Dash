# Native ViewPoint data provenance

**Evidence reviewed:** 4 December 2026. All times below are SAST unless labelled UTC.

## Original artifact

| Field | Recorded value |
| --- | --- |
| Recovered artifact | `runtime/project-b-audit/evidence/native-futures/2026-12-04/530d62e6-259e-4abf-a101-7bdaf61f2b3a` |
| Bytes | 13,468 |
| SHA-256 | `44865911b1bb130ec2de4bbd8b9e0b68e171f10bd573e5bb81634cbad08d5ec4` |
| CSV headers | `Date, Open, High, Low, Close, % Change, % Change vs Average, Volume` |
| CSV data rows | 154 |
| Instrument association | ViewPoint `ALSI-DEC26.EDM`, displayed expiry `17DEC26` |
| Interval selected in ViewPoint | 5 minutes |
| Source file created | 4 Dec 2026 13:04:47 SAST (filesystem clock) |
| Source file last write | 4 Dec 2026 13:04:48 SAST (filesystem clock) |
| Recovery into audit workspace | 4 Dec 2026 13:42:24.049826 SAST (recorded recovery clock) |

The original bytes are extensionless and untouched. The adjacent file `530d62e6-259e-4abf-a101-7bdaf61f2b3a.provenance.json` is a derived audit receipt; it is not part of the original export. The artifact GUID appeared in the earlier Edge Downloads pane; its raw 12:45 row exactly matches the previously observed ViewPoint Table View record. File timestamps are compatible with that acquisition. Edge's download-history database was locked, so no separate browser download-completion record or source-delivery timestamp was verified.

## Timestamp and interval findings

- `Date` values use ISO-8601 UTC with `Z`. Example: `2026-12-04T10:45:00.000Z` converts to `12:45 SAST` (UTC+02:00), matching the ViewPoint row.
- The source row carries OHLCV fields together. It is one bar record, not separate open and close observations.
- Sorted CSV timestamps have 151 five-minute deltas, one 75-minute delta and one 13-hour-50-minute delta; there are no duplicate timestamps. The longer intervals lead to the 18:40 SAST out-of-session row and the overnight boundary.
- 153 rows fall within the JSE regular equity-derivatives session and are shown as five-minute bars. One row (`2026-12-03T16:40:00Z`, 18:40 SAST; volume 0) is retained in the raw CSV but excluded from chart/hypothesis input because it is outside the published 08:30–17:30 regular session. No same-session gap remains in the 153 eligible rows. The first day begins at 09:05 (partial session); 4 December begins at 08:30 and ends at 12:45.
- Mapping source `Date` to interval start is inferred from the 12:45 source/table match and the existing ViewPoint CSV convention. IRESS bar-boundary semantics were not independently verified. The terminal preserves the source timestamp label and explicitly marks “bar start inferred.” For replay only, event/decision time is simulated as timestamp + five minutes; that is not the original provider availability clock.
- The chart range previously appeared to end at 12:55 while the latest table row was 12:45. This capture supplies a 12:45 source row and a simulated 12:50 interval end. The 12:55 chart-range endpoint was not a CSV row and remains unexplained beyond possible chart-axis padding.

## Units and status

- Raw values are in the futures index-price scale (about 101,000), and the JSE contract references quote index futures in whole index points. No `/100` share-cents conversion is performed.
- The `Volume` field is retained as exported. Its precise contract-count/aggregation meaning is not verified, so the VWAP hypothesis is withheld for this source.
- The dataset proves a ViewPoint-associated historical CSV capture for the selected ALSI contract. It does **not** prove the quote was live or delayed, actual download completion time, full session completeness, export rights, automated collection, futures order entitlement or current contract terms.
- The file last-write time was 19 minutes 48 seconds after the latest source timestamp label. If the timestamp is a bar start, the simulated bar end is 12:50, still 14 minutes 48 seconds before the file write. Neither interval establishes the export's true receipt time or a live/delayed classification.

## Reconciliation and processing

The parser verifies the raw SHA-256 against the pinned receipt, requires the exact header and UTC `Date`, rejects duplicate or out-of-order rows and invalid OHLC/volume, and uses the existing JSE session calendar. All 153 eligible five-minute OHLCV rows reach the existing Project B replay API and chart. The source row at 12:45 SAST agrees in all five fields: `101522 / 101552 / 101488 / 101501 / 48`.

The API deterministically derives normalized replay records from the raw evidence on each GET. It does not write the market bars to SQLite. The historical replay is read-only, no financial sizing or paper workflow is enabled, and no synthetic row replaces the captured source. No screenshot values were used as price evidence.

## Relevant evidence paths

- Untouched source: `runtime/project-b-audit/evidence/native-futures/2026-12-04/530d62e6-259e-4abf-a101-7bdaf61f2b3a`
- Derived source receipt: same path plus `.provenance.json`
- Browser/API/chart result: `runtime/project-b-audit/viewpoint-native-capture-ui.json`
- Parser: `project_b_viewpoint_replay.py`
- Focused tests: `test_project_b_viewpoint_replay.py`

The raw futures CSV is retained for local isolated research evidence only. Data licensing, redistribution and automated reuse rights were not established; do not distribute it or turn it into an external feed without confirming the applicable ViewPoint/JSE terms.
