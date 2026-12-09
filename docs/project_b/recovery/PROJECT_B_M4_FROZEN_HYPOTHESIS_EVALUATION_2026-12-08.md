# Project B M4 frozen-hypothesis evaluation — 8 December 2026

**Status:** The frozen-evaluation implementation and isolated synthetic
terminal check are complete. M4 remains active; this is not a profitability,
point-in-time performance, native-paper-trading or operational acceptance.

## Scope and method

The read-only evaluator ran the four existing version-1 hypotheses against
both retained contracts: `ALSI-DEC26.EDM` and `ALSIMN-DEC26.EDM`. Definitions
and configuration were not tuned. Acquisition-aware and legacy-recovery
selection were rerun independently at every historical candle decision time.
The three modes remain distinct:

- `LATEST_RETAINED` uses the latest retained version and is diagnostic only.
- `ACQUISITION_AS_OF` uses only recorded download/acquisition clocks at each
  decision cutoff.
- `LEGACY_RECOVERY_AS_OF` uses the separately labelled recovery clock and is
  not evidence of market-time availability.

All rows are marked `point_in_time_claim: false`. Source publication time,
live/delayed status, complete instrument terms and full execution costs are
unknown. ALSI confirmations use an exact-time, separate ALSI contract; ALSI
prices are never treated as ALMI execution prices.

## Actual base-hypothesis matrix

Each cell is **eligible decisions; long/short/neutral; unavailable
evaluations**. Evaluated decisions are 304 per ALSI rule/mode and 81 per ALMI
rule/mode.

| Contract / instrument | Replay mode | Opening range | VWAP continuation | Impulse long | Impulse short |
|---|---|---:|---:|---:|---:|
| `ALSI-DEC26.EDM` | `LATEST_RETAINED` | 91; 3/1/87; 213 | 0; 0/0/0; 304 | 211; 36/0/175; 93 | 211; 0/43/168; 93 |
| `ALSI-DEC26.EDM` | `ACQUISITION_AS_OF` | 0; 0/0/0; 304 | 0; 0/0/0; 304 | 0; 0/0/0; 304 | 0; 0/0/0; 304 |
| `ALSI-DEC26.EDM` | `LEGACY_RECOVERY_AS_OF` | 0; 0/0/0; 304 | 0; 0/0/0; 304 | 0; 0/0/0; 304 | 0; 0/0/0; 304 |
| `ALSIMN-DEC26.EDM` | `LATEST_RETAINED` | 0; 0/0/0; 81 | 0; 0/0/0; 81 | 0; 0/0/0; 81 | 0; 0/0/0; 81 |
| `ALSIMN-DEC26.EDM` | `ACQUISITION_AS_OF` | 0; 0/0/0; 81 | 0; 0/0/0; 81 | 0; 0/0/0; 81 | 0; 0/0/0; 81 |
| `ALSIMN-DEC26.EDM` | `LEGACY_RECOVERY_AS_OF` | 0; 0/0/0; 81 | 0; 0/0/0; 81 | 0; 0/0/0; 81 | 0; 0/0/0; 81 |

Distinct selected context across the mode's decision cutoffs, and session
coverage with an eligible current candle, were:

| Replay mode | ALSI observations | ALMI observations | ALSI sessions | ALMI sessions |
|---|---:|---:|---:|---:|
| `LATEST_RETAINED` | 304 | 81 | 4 | 3 |
| `ACQUISITION_AS_OF` | 187 | 48 | 0 | 0 |
| `LEGACY_RECOVERY_AS_OF` | 52 | 0 | 0 | 0 |

These are mode-level distinct counts, not a per-decision count; the JSON
records each decision's available-observation count and selected context.

`LATEST_RETAINED` has 304 ALSI and 81 ALMI selected candles. Its ALSI
directional diagnostics were three opening-range longs, one opening-range
short, 36 impulse longs and 43 impulse shorts. All 81 ALMI decisions were
unavailable; no ALMI signals were generated.

Across each instrument's independent acquisition cutoffs, 187 distinct ALSI
and 48 distinct ALMI observations were available as historical context, but
**zero current decision candles were eligible at their original decision
times**. The acquisition-mode rows therefore all reject with
`NO_ELIGIBLE_CANDLE_AT_DECISION_TIME`. Legacy-only selection found 52 ALSI
context observations and no ALMI observations; again, none of the current
decision candles was eligible. These outcomes reflect retained capture
clocks, not an inferred market publication clock.

### Frozen rejection detail

For latest-retained ALSI, opening-range rejections were 189 incomplete session
prefixes, 17 gap-related prefixes, four incomplete opening ranges and three
decisions outside the configured session. Each impulse side had 60 warm-up,
30 gap-window and three session rejections. VWAP had 189 incomplete prefixes,
17 gap-related prefixes, 89 unavailable source VWAP/volume cases, six slope
warm-ups and three session rejections.

For latest-retained ALMI, opening-range rejections were 54 incomplete
prefixes, 23 gap-related prefixes, two incomplete opening ranges and two
session rejections. Each impulse side had 45 warm-ups, 34 gap-window
rejections and two session rejections. VWAP had 54 incomplete prefixes, 23
gap-related prefixes, two slope warm-ups and two session rejections. These
are retained-history limitations; no candle or volume was fabricated.
Across the latest retained series, two ALSI gap boundaries contain 50 absent
five-minute slots; 33 ALMI boundaries contain 91. They remain unresolved
retained-data gaps, not forward-filled observations.

The 12 ALMI exact-time ALSI-confirmation summaries (four hypotheses across
three modes) produced zero directional signals and zero eligible decisions.
The mode-specific decision rows retain separate ALMI and ALSI context
identifiers and provenance. No cross-contract price substitution occurred.

## Decision-level evidence and integrity

The companion [compressed decision-level JSON evidence](./PROJECT_B_M4_FROZEN_HYPOTHESIS_EVALUATION_2026-12-08.json.gz)
contains 5,592 evaluation rows, 36 summary rows and 2,043 provenance entries.
It preserves decision times, eligibility, rejection reasons, selected context
and input record references, revisions and capture clocks. Numeric market and
indicator values are intentionally redacted from this persisted evidence;
the local terminal may still render the selected evaluation's relevant
indicator values.

The retained futures store SHA-256 was unchanged before and after the
read-only evaluation:
`63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.
No original capture, isolated or operational source database, broker session
or order state was modified.

## Synthetic signal-to-exit and terminal verification

A fresh headless Edge context exercised the existing synthetic-only journey:
directional opening-range signal, signal-before-entry ordering, next completed
bar-close simulated entry, trailing-stop update, simulated target exit,
position persistence, review acknowledgement and report journal. The test
confirmed the illustrative sizing worksheet did not calculate a position
without user-supplied point value, margin, stop distance and costs. The
scenario uses one invented fixture unit and is not a broker fill or a
native-futures simulation. The simulator checks the stop first where one
completed bar crosses both stop and target; no live intrabar ordering is
claimed.

The native historical terminal rendered selected ALSI rationale and entry
conditions; `ACQUISITION_AS_OF` required a cutoff and returned successfully
once supplied; `LEGACY_RECOVERY_AS_OF` remained separately labelled. An ALMI
selection with no eligible observations returned the expected unavailable
state. The headless run had no page errors, unclassified console errors,
request failures or unexpected HTTP errors. Two expected 404s were recorded:
the initial lookup for a not-yet-saved synthetic position and an ALMI
as-of selection with no eligible observations. The temporary server stopped,
browser context closed and synthetic SQLite store was removed.

## Validation and changed files

- Focused Project B evaluator, hypothesis, timeline, replay and paper tests:
  **59 passed**.
- Headless Edge terminal/lifecycle check: **passed**; no unexpected browser or
  HTTP errors.
- Protected research artifacts: **54 checked, zero failures**.
- JavaScript syntax, Python syntax and `git diff --check`: **passed**.
- No full repository suite was rerun; the focused regressions cover this
  change.

Files changed for this package:

- `project_b_historical_evaluation.py`
- `test_project_b_historical_evaluation.py`
- `project_b_hypotheses.py`
- `templates/project_b_terminal.html`
- `static/js/project-b-terminal.js`
- `static/css/project-b-terminal.css`
- `scripts/check_project_b_frozen_terminal.py`
- `docs/project_b/recovery/PROJECT_B_M4_FROZEN_HYPOTHESIS_EVALUATION_2026-12-08.md`
- `docs/project_b/recovery/PROJECT_B_M4_FROZEN_HYPOTHESIS_EVALUATION_2026-12-08.json.gz`
- `docs/m4/M4_EXECUTION.md`
- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`

## Remaining limitations and next action

No selected native series here establishes live signal delivery, actual broker
publication time, position monitoring against a live feed, a contract
multiplier, margin, complete costs or a reliable paper fill. Acquisition-aware
replay currently has no eligible current candles at their historical
decision times. The terminal supports selecting and evaluating one frozen
hypothesis at a time; the complete comparison is currently in the local
evidence/report rather than a side-by-side terminal view. M3 formal foundation
acceptance and approved M4 acceptance criteria remain unresolved, so M4 is
not marked complete and M5 is not started.

No reproducible defect remains in the targeted evaluator or selected-hypothesis
terminal path after the context-provenance and missing-cutoff corrections.
The limitations above are missing coverage, evidence or comparison UX, not a
failed signal or order workflow.

**Single next executable Project B task:** expose this verified frozen matrix
in the existing terminal through a read-only comparison view, carrying the
selected replay mode/cutoff and per-decision provenance while keeping native
historical data read-only and all broker actions manual.
