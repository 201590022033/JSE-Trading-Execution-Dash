# Project B user-journey results

**5 December 2026 addendum:** The isolated native historical ALSI Playwright journey at 07:36:44 SAST reverified raw/API/visible O/H/L/C/V, 5m/30m chart, RSI, Fibonacci, research hypothesis, and disabled actionable risk/simulation. A mismatched contract and an unknown data state cleared the chart and recovered after a valid response; zero non-GET requests and zero page errors. The earlier synthetic position/review/report/reload browser evidence below remains applicable and was not rerun. See [weekend M3 record](PROJECT_B_M3_WEEKEND_COMPLETION_2026-12-05.md) and `runtime/project-b-audit/viewpoint-native-capture-ui.json`. Native automatic futures collection and live/delayed status remain unverified.

Updated 4 December 2026, 12:46 SAST. Tests used the isolated development checkout and localhost port 5001 with unrelated dashboard APIs blocked. No broker order, external message, or operational UI action was performed.

## A. Terminal navigation — PASS (synthetic workspace)

- Opened the isolated dashboard and followed its Project B navigation entry to `/project-b`.
- The terminal has distinct route/UI and a return path to the swing workspace. Returning to the Trading Strategies workspace passed in the earlier isolated Edge journey.
- Instrument/hypothesis/risk preferences are distinct terminal preferences. No operational configuration was modified. Full cross-product state isolation is not demonstrated by this local journey.
- Reproduction/evidence: `runtime/project-b-audit/project_b_ui_audit.py`, `browser-journey-after.json`, `project-b-journey-after.png`, `dashboard-after.png`.

## B. Instrument and chart — PASS for labelled replay; EXTERNALLY BLOCKED for native futures

- Synthetic ALMI/ALSI fixture selectors rendered the existing OHLC chart with 5m/15m/30m intervals, overlays, crosshair/tooltip, zoom and trendline/Fibonacci controls. The UI identifies these as synthetic.
- The retained `ALSI2026M` Portara/CQG sample rendered 211 complete 5m bars. The last chart tooltip equalled the API bar O/H/L/C/V exactly (`104818/105000/104792/104908`, V=192). Each 30m candle covered 1,800 seconds. Chart values came from the source/API, not pixels or screenshot-derived reconstruction.
- Native ViewPoint browser state reported Online but GPL.JSE was the current chart. The separate-chart action failed with `GetCursorPos failed: Access is denied (0x80070005)`. No ALMI/ALSI contract or futures CSV was opened. Do not label this native flow live or delayed.
- Reproduction/evidence: `project_b_portara_sample_ui_audit.py`, `project-b-portara-sample-ui-audit.json`, `portara-alsi-sample-reconciliation.json`; source details in `PROJECT_B_FUTURES_DATA_EVIDENCE.md`.

## C. Hypothesis evaluation — PARTIAL

- Existing candidate hypotheses are selected and evaluated through the existing engine with source/input lineage. The historical sample's `impulse_long` evaluation returned “available, no signal”; no profitability claim follows.
- Synthetic fixtures exercise directional signals and exact-time ALSI confirmation. This is deterministic software evidence, not native futures validation.
- No permitted full historical ALMI/ALSI dataset or untouched holdout was available; empirical results remain open.

## D. Risk and preparation — PARTIAL / SAFETY-BOUNDED

- The risk/aggression slider and numeric input change the illustrative budget. At R50,000, 1%=R500; 2.5%=R1,250. Values below 0.01% or above 5% are rejected and marked invalid.
- The terminal does not calculate futures contract quantity, gearing, margin, monetary stop-risk or complete cost because current multiplier/tick/margin and full account charges are not verified. Simulation copy text is not a broker-ready instruction.
- Browser evidence: `runtime/project-b-audit/project_b_risk_ui_audit.py`, `project-b-risk-ui-audit.json`; cost behavior: `test_project_b_costs.py`.

## E. Position lifecycle and reporting — PASS for synthetic simulation; NOT A BROKER FILL

- The fixture lifecycle uses a next completed bar close after signal decision, then tests trailing-stop movement and target/stop exit. Entry/decision timestamps are not backdated into the signal candle.
- Save-before-review and review-before-note/report sequencing is enforced. A synthetic position and report survive reload in isolated SQLite; a matching replay/trade identity and payload hash were verified. Synthetic in-app notices are idempotent and survive refresh.
- Broker approval/submission/fill, external alerts, true futures sizing and native-data monitoring were not tested and remain disabled.
- Browser/API/storage evidence: `runtime/project-b-audit/browser-journey-r6-after.json`, `verify_project_b_r6_store.py`, `test_project_b_replay.py`.

## Failure recovery — PASS for isolated frontend paths

- Empty response -> `UNAVAILABLE`; malformed OHLC, HTTP 503 and aborted request -> `ERROR` with stale candles cleared and simulation disabled; a subsequent valid replay restored the chart. Zero uncaught page errors after the repair.
- Evidence: `project_b_ui_failure_audit.py`, `project-b-ui-failure-audit.json`.

## CSV and clocks — RECONCILED FOR THESE SOURCES ONLY

- Original 12 Nov MTN five-minute CSV had eight dated rows, each five minutes apart and each containing OHLCV. Raw equity prices are cents; dividing by 100 matches rand display on six rows. Two same-key differences trace to a later source revision, not parser spacing or scale. The reason for provider revisions is unknown.
- ALSI sample source rows are one-minute futures bars in Chicago-local time. Aggregated five-minute OHLCV and visible chart match; timestamps are start-of-bar and converted to SAST. Values are index points, with no equity-cent scaling.
- These conventions are not generalized to other ViewPoint tables or futures contracts without a sample/header/contract check.

## Evidence limitations

Screenshots are retained only as UI-navigation evidence; no market value was read from screenshot pixels. Raw ViewPoint accessibility text was not saved because it included unrelated account/contact information. Evidence timestamps distinguish browser observation time, source event/bar time, sample acquisition/receipt time and local import receipt time in their respective machine artifacts.
