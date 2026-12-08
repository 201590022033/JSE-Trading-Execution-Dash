# Project B — condensed recovery handoff

**Status at:** 4 December 2026, 12:46 SAST  
**Checkout:** `JSE-Trading-Execution-Dash-dev`, branch `email-report-phase2`, HEAD `40c3dc2ec2572f079cc1d8b6e69d11ce1c52a966`.

## Where things stand

Project B is usable as an **isolated research and synthetic-simulation terminal**. It is not yet a native live ALMI/ALSI futures terminal. The dashboard remains in the operational checkout; no production import, merge, deployment, broker order or live execution occurred.

### Verified

- The dedicated Project B route, synthetic chart/replay, hypothesis evaluation, drawing/indicator controls, localized failure states, simulated position/review/report sequence and in-app synthetic notice were exercised in isolated browser journeys.
- A retained Portara/CQG ALSI 2026M sample now loads. Its 1,068 one-minute rows produced 211 complete five-minute bars; five incomplete buckets were omitted. The visible chart tooltip matched the API bar’s OHLCV. This is historical research replay, not a ViewPoint feed or profitability evidence.
- **CSV conventions were reconciled:** the sampled MTN equity CSV stores prices in cents, so OHLC is divided by 100 for rand display; volume remains shares. Each timestamped row is one candle with OHLCV, and the sampled rows are five minutes apart. The two MTN values that differ from the current dashboard/API trace to later retained source revisions, not a 30-minute interpretation or a conversion error. Keep both revisions; the provider’s reason is unknown.
- ALSI sample prices are raw futures index points, not cents. Its Chicago-local timestamps were converted to SAST. Five complete one-minute bars make a five-minute bar; longer gaps are missing buckets or overnight intervals.
- The risk worksheet accepts 0.01%–5% and changes an illustrative budget only. It does not calculate futures size, margin, gearing or stop risk.
- Tests: **47 focused passed**; fresh full development suite **2,363 passed, 5 skipped**; protected-artifact check **54/54**. JavaScript syntax, Python compilation and diff checks passed.

### Still open

- The existing Edge ViewPoint page reported Online, but the current chart showed GPL.JSE. Windows computer-use failed on the separate-chart action and window activation with `GetCursorPos failed: Access is denied (0x80070005)`. No futures account selection, ALMI/ALSI chart, CSV extraction or chart change was verified. This is an input limitation, not proof that futures entitlement is absent.
- Current ALMI/ALSI entitlement, native quote delay/live status, active contract and expiry, permitted automated export, complete account costs, margin, tick and current contract terms remain unverified.
- **M3:** formal acceptance remains open; detailed approved criteria and IT01–IT14 mapping were not found. **M4:** empirical/holdout research remains data-gated. **M5:** partial pending genuine broker-fill reconciliation. **M6:** overall acceptance pending. P0.0–P0.3B and M0 remain accepted as recorded; no P0.4 was created. Project A was not started.

## Next step — recover native ViewPoint evidence

Use the **existing signed-in Edge/ViewPoint session**; do not create another login or disturb the background chart used by other processes. If computer input remains blocked, do this manually in that same session:

1. Select the futures account using the account selector at the top.
2. Add a separate chart widget (leave the background-mutated chart alone).
3. Use Security Search to open the currently listed native ALMI and ALSI contracts.
4. Inspect quote source, quote timestamp and live/delayed status. Open Table View, enable the required additional columns, and export a small authorized CSV if available. Do not use a screenshot as price data.
5. Check the actual row timestamps and headers: confirm interval from the rows, and that each row contains its Open, High, Low, Close and Volume. Establish the unit scale from that export; apply MTN’s cents-to-rand conversion only to an equity export that demonstrates that convention.
6. Keep separate clocks for source/bar time and local acquisition time. Preserve the original CSV and its SHA-256 in the audit area, outside any live import inbox.
7. Record current contract identifier/expiry, tick, multiplier, account margin, full costs and the terms that permit the intended export/use. Do not place orders, change subscriptions or enter credentials into a new session.

If the charts/data are available, provide the small authorized CSV and the quote/contract details above. Then continue in this development checkout: verify units and timestamps from the file, wire only the supported source through the isolated adapter, compare API OHLCV to the exported rows, test duplicate/incomplete bars, and repeat the browser journey. Keep execution sizing disabled until required current terms are verified.

## Preservation and continuation

- Operational HEAD remains `7d1cbd046306e2bb1073a3841f96bb9ca120880e`; its existing six edits were preserved. Port 5000 remained listening.
- Development HEAD remains the recorded reference above; existing edits were preserved and no recovery commit was made. Isolated port 5001 is clear.
- No operational database, collector, scheduler, dashboard or broker session was restarted or modified. Live execution remains off.
- Do not repeat the environment audit or previous synthetic journeys. Reuse the detailed evidence below and update the checkpoint after the next meaningful work package.

## Detailed reports

- [Recovery checkpoint](PROJECT_B_RECOVERY_CHECKPOINT.md)
- [Futures and CSV evidence](PROJECT_B_FUTURES_DATA_EVIDENCE.md)
- [Repair register](PROJECT_B_REPAIR_REGISTER.md)
- [User-journey results](PROJECT_B_USER_JOURNEY_RESULTS.md)
- [M3–M6 disposition](PROJECT_B_MILESTONE_DISPOSITION.md)
- [Functional recovery report](PROJECT_B_FUNCTIONAL_RECOVERY_REPORT.md)
- [Next executable prompt](PROJECT_B_NEXT_EXECUTABLE_PROMPT.md)
