> **Owner correction, 5 December 2026:** Any instruction below requiring separate written futures export/storage permission, a permission flag, or a permission reference is superseded by [the M3 export-gate correction](PROJECT_B_M3_EXPORT_GATE_CORRECTION_2026-12-05.md). Historical observations and original clocks remain evidence; use the corrected Monday plan for action.

# Project B functional recovery report

Updated 4 December 2026, 12:46 SAST. Isolated development branch `email-report-phase2`; no recovery commit.

## Owner summary

Project B now has a separate, usable **research and synthetic-simulation** terminal rather than only a collection of disconnected controls. Its chart can display a retained historical ALSI sample, and the isolated browser proved the source/API values reach the visible chart correctly. The simulation flow saves and recovers synthetic positions, reviews, notices and reports. It does not yet have verified native ViewPoint ALMI/ALSI data or the current contract and account terms needed to size a real trade. Treat it as an isolated research tool, not a live futures terminal.

## What works now

- Dedicated `/project-b` route and navigation back to swing strategies.
- Existing causal Project B hypothesis engine, selected instrument/timeframe controls, lineage and explicitly labelled synthetic replay.
- Candlesticks and 5m/15m/30m aggregation; chart overlays, crosshair/tooltip, zoom and drawing tools were exercised in synthetic browser journeys.
- The locally retained 1m ALSI 2026M historical sample is normalized from Chicago time to SAST and aggregated to complete 5m bars. Its visible tooltip matched its API bar exactly. The sample remains `REPLAY_HISTORICAL_SAMPLE`, not live or licensed full history.
- Local error handling degrades an empty or failed series without disabling unrelated terminal navigation.
- A synthetic lifecycle, review sequence, in-app notice and report persist in a dedicated isolated SQLite database and recover after refresh. No broker action or external notification occurred.
- The risk percentage setting changes an illustrative budget and rejects out-of-range values. Contract sizing remains unavailable.

## What was repaired

- Added `1m=60s` to the existing intraday timeframe contract; this fixed the retained historical adapter rejection.
- Preserved sample provenance, hash, source/local clocks and native futures price units; incomplete 5m buckets are omitted rather than filled.
- Reconciled the MTN equity CSV to its API by instrument, interval and canonical UTC start. Cents-to-rand handling and five-minute rows are correct for this MTN sample. Two same-key discrepancies are retained as source revisions from a later CSV; provider cause is unresolved.
- Corrected the risk input lower bound so the calculation matches the control's 0.01%–5% range.
- Prior repairs enforce next-completed-bar simulated fills, review-before-note/report, isolated persistence and component-local data error states.

## Evidence and tests

- Latest focused Project B + Strategy Radar CSV integration run: **47 passed**.
- Fresh full development regression: **2,363 passed, 5 skipped** in 185.388 seconds; protected-artifact check: **54 checked, 0 failures**.
- JavaScript syntax, Python compilation and `git diff --check`: passed.
- Synthetic and historical browser journeys and reproduction artifacts: `PROJECT_B_USER_JOURNEY_RESULTS.md` and `runtime/project-b-audit/`.
- No screenshot-derived market prices. Native chart data comparison uses the API/source row values.

## What remains external or incomplete

- Current ViewPoint futures account selection, ALMI/ALSI native quote status, active contract/expiry, 5m Table View/CSV, and permission for automated personal storage were not verified. The existing Edge session reported ViewPoint Online; the displayed chart remained GPL.JSE. `@oai/sky` clicks and window activation returned `GetCursorPos failed: Access is denied (0x80070005)`. This is a computer-input limitation, not proof the account lacks access.
- Current multiplier/tick, broker margin, all-in fees, full licensed history, export/API rights, and native live-data flow remain unverified. Synthetic/historical values cannot supply them.
- M3 formal acceptance remains open; M4 empirical/holdout research is gated; M5 is partial pending genuine broker-fill reconciliation; M6 overall acceptance and integration remain pending. No M3 criteria were invented.

## Preservation and readiness

- Operational master, PostgreSQL, the dashboard, five-minute monitor, collector, scheduler and broker sessions were not changed or restarted. The latest isolated server on port 5001 was stopped; the port is clear.
- Existing development edits were preserved. Current implementation remains uncommitted on the isolated branch; no merge, deploy, or operational promotion occurred.
- No broker order was placed and live execution remains off.
- **Readiness recommendation:** continue the isolated research/simulation repair. Do not promote this as a native live futures terminal until the account/source terms and permitted native bars are verified and the existing M3–M6 criteria are met.

