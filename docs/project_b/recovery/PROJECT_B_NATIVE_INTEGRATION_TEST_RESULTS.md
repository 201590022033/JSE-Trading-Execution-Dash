# Native futures integration test results

**Observed:** 4 December 2026, 13:51–13:53 SAST.  
**Scope:** isolated Project B parser, replay API, chart and hypothesis behavior.

## Automated checks

| Check | Result |
| --- | --- |
| `unittest`: `test_project_b_viewpoint_replay`, `test_project_b_external_replay`, `test_project_b_hypotheses`, `test_project_b_replay`, `test_project_b_paper`, `test_project_b_costs` | **39 passed** in 1.106 s |
| Python compile: `project_b_viewpoint_replay.py`, `project_b_paper.py` | Passed |
| `node --check static/js/project-b-terminal.js` | Passed |
| `git diff --check` | Passed; only line-ending notices on already-modified files |
| `pytest` in checkout `.venv` | Not installed; no installation attempted |

The earlier first focused run exposed two test expectation issues (missing evidence should map to localized 503; unknown market state prevented any research evaluation). Both were corrected: the API reports source absence as 503, and bars inside the published regular session are marked in-session while the overall data remains historical/unknown live-versus-delayed. The final 39-test run passed.

## Browser/API journey

An isolated Flask app registered only the Project B blueprint on `127.0.0.1:5001`; it did not import the operational dashboard or connect to PostgreSQL. A headless Playwright context loaded the actual terminal and selected `ALSI-DEC26.EDM`.

- Page load returned HTTP 200 and showed **HISTORICAL RESEARCH REPLAY** / **REPLAY_NATIVE_VIEWPOINT_CAPTURE**.
- The API returned 154 source rows, 153 regular-session five-minute bars and one excluded after-session row. The visible chart rendered all 153 eligible bars.
- The last API bar has source timestamp 12:45 SAST and OHLCV `101522 / 101552 / 101488 / 101501 / 48`; the visible tooltip showed the same source timestamp and every value.
- The 30-minute display produced only 1,800-second intervals; incomplete intervals were not synthesized.
- Opening-range evaluation returned “Available evaluation · no signal.” VWAP showed `SOURCE_VWAP_OR_VOLUME_UNAVAILABLE` because source Volume meaning is unverified. Neither output is a recommendation or a prospective signal.
- Simulation stayed disabled; the browser made no non-GET requests. No page errors occurred.
- One expected HTTP 404 GET checked for a nonexistent position from the initial synthetic fixture. No SQLite store was created. The missing-position check is not a futures-source failure.

Evidence: `runtime/project-b-audit/viewpoint-native-capture-ui.json`. No screenshot was used to establish market prices; the tooltip and API were checked against the raw CSV.

## Unverified outcomes

- No live or delayed quote state is known. The CSV is historical capture evidence.
- ALMI was not searched or exported in this run.
- No automatic collector run, native futures SQLite persistence, scheduled monitor ingestion or operational chart was tested.
- No current account margin, fees, tick schedule, data rights or trading entitlement was established.
- The existing synthetic/Portara code paths were covered by the same unit test group; no full dashboard regression was rerun in this package. Earlier full-suite evidence remains historical checkpoint evidence.

The temporary server was stopped after the browser run; port 5001 is free. No broker order, operational import or external notification was made.
