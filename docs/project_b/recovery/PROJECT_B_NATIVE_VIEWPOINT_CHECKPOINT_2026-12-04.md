# Project B — Native ViewPoint Recovery Checkpoint

> **Superseded status note — 4 December 2026, 13:59 SAST:** The earlier “no untouched CSV acquired” outcome below was true at that checkpoint time. An opaque ViewPoint-associated ALSI CSV was subsequently recovered and matched to the recorded 12:45 Table View row. See `PROJECT_B_NATIVE_FUTURES_RECOVERY.md` and `PROJECT_B_NATIVE_DATA_PROVENANCE.md` for its hash, clocks, and remaining provenance limits. This does not establish a separate Edge receipt, live/delayed state, or automatic collection.

**Date:** 4 December 2026 (SAST)  
**Scope:** Read-only native data discovery and audit preparation in the isolated Project B development checkout. No production import, publishing, code change, broker order, or operational change.

## Outcome

A separate ViewPoint chart was added in the active `Worksheet 3`; the existing GPL chart was left untouched. Security Search returned `ALSI-DEC26.EDM`, with displayed expiry `17DEC26`. The new chart was set to five-minute periodicity and its data table was opened. This is direct evidence that the signed-in ViewPoint surface can display an explicitly identified ALSI futures contract and five-minute OHLCV rows.

## Observed data

- ViewPoint tab: `https://viewpoint.iress.co.za/st/`.
- Instrument displayed in the chart and table: `ALSI-DEC26.EDM`.
- Security Search expiry shown: `17DEC26`.
- Chart interval: five minutes. The chart accessibility description identified a five-minute candle series; visible table timestamps included 04/12/2026 12:40 and 12:45.
- With **Show Additional Columns** enabled, the table exposed Date, Open, High, Low, Close, % Change, % Change vs Average, and Volume.
- Example row at 04/12/2026 12:45: Open 101,522; High 101,552; Low 101,488; Close 101,501; Volume 48.
- The values appear to be futures index points, not equity cents. Treat that as a source-consistent interpretation pending contract metadata; no unit conversion was implemented.
- The latest table row observed was 12:45. The chart description’s visible range ended at 12:55. These UI observations do not establish that the displayed quote was live or delayed, and the timestamp discrepancy requires CSV reconciliation.
- The clock check during the session read 11:06:06 UTC (13:06:06 SAST). The UI acquisition itself was not captured at second-level precision.

## Export and access status

- The ViewPoint table’s Download control was invoked. Edge displayed a Downloads panel with opaque GUID-like entries, but the standard `C:\Users\Deon\Downloads` listing had no newly modified export; its newest listed files were from 30 November.
- No untouched CSV was acquired into the audit workspace. There is no CSV SHA-256, complete row count, or CSV-to-chart comparison yet.
- After this discovery, the Computer Use tool stopped further interaction because it could not determine the current browser URL on Windows with sufficient confidence to enforce its policy. No additional UI attempt was made after that stop.
- The separate chart remains the only ViewPoint layout change. No futures account selector was changed; no orders or trade actions were taken.

## Still unverified

- ALMI contract search and five-minute table/export.
- Whether either chart feed is live, delayed, or otherwise stale, including quote freshness.
- Native CSV bytes, hash, full row count, exact timestamp convention, and CSV/chart/parser reconciliation.
- Contract multiplier, tick size/value, active-contract/rollover rules, margin, fees, other account costs, and data-use permissions.
- Native data ingestion into the isolated Project B store/API/chart/hypothesis path. No code changes or tests were performed in this session.

## Next executable steps

1. Obtain the untouched ViewPoint CSV for `ALSI-DEC26.EDM` with five-minute periodicity and additional columns enabled. Attach it or place it in the isolated recovery evidence directory, outside any live import inbox; record its acquisition time and hash.
2. When authorized browser access is available again, use the separate chart’s Security Search to identify and export the appropriate ALMI contract without altering the existing collector chart.
3. Compare raw CSV rows to the visible table and the existing isolated parser/chart path. Preserve source timestamps and acquisition time separately; do not convert futures points as if they were share cents.
4. Verify live/delayed status and contract/fee terms from authoritative sources before enabling actionable sizing. Keep it disabled while required inputs remain unverified.

## Checkout and protection

- Isolated checkout: `C:\Users\Deon\Documents\GitHub\JSE-Trading-Execution-Dash-dev`.
- Branch and HEAD at checkpoint: `email-report-phase2` / `40c3dc2ec2572f079cc1d8b6e69d11ce1c52a966`.
- Existing user modifications were already present and preserved. This checkpoint is a new documentation file only; operational master, databases, scheduler, services, collectors, and broker state were not modified.
- Existing test results in the prior recovery checkpoint are historical and were not rerun for this browser-only discovery.
- Live execution remains disabled. No Project A work was started.
