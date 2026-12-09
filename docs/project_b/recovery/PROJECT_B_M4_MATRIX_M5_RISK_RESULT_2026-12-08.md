# Project B M4 frozen matrix and M5 risk-scenario result

**Date:** 8 December 2026
**Worktree:** isolated development checkout
**Scope:** existing M4 frozen-matrix implementation plus an independently
authorized M5 contract-assumption/risk-calculation slice.

## Result

The existing Project B terminal now exposes a read-only, side-by-side frozen
hypothesis matrix. The API returns summary rows rather than the 5,592
decision-level evaluations. Each of the three historical modes can be selected
separately. The latest-retained mode displays 12 rows: four base hypotheses
for ALSI, four for ALMI, and four ALMI hypotheses requiring an exact-time ALSI
confirmation. ALSI and ALMI retain separate contract identities and prices.

A selected row retrieves one decision's UTC timestamp and selection cutoff,
signal/unavailability state, observation identifiers and bounded
source/revision provenance (at most 20 observations and five capture receipts
per observation). Clock basis, download/acquisition/recovery clocks and
revision status are displayed. Numeric signal/indicator values are not
returned. Cached decision evidence is used only when its saved source-store
hash and path match the current store; a missing or stale evidence artifact
falls back to the existing read-only evaluator.

### Frozen evaluation comparison

| Contract/instrument | Frozen hypothesis | Latest-retained directional signals | Availability context |
|---|---|---:|---|
| ALSI-DEC26.EDM | Opening-range breakout | 3 long, 1 short | Remaining decisions are separately shown as neutral or unavailable. |
| ALSI-DEC26.EDM | VWAP trend continuation | 0 | Unavailable because source VWAP/volume requirements are unmet. |
| ALSI-DEC26.EDM | Impulse long | 36 long | Diagnostic signal count only. |
| ALSI-DEC26.EDM | Impulse short | 43 short | Diagnostic signal count only. |
| ALSIMN-DEC26.EDM | Four frozen base hypotheses | 0 directional | No ALMI directional signal in the retained evaluation. |
| ALSIMN-DEC26.EDM | Four exact-time ALSI-confirmation variants | 0 directional | ALSI prices are not used as ALMI execution prices. |

The prior evaluation contains 304 ALSI and 81 ALMI decisions per replay mode;
all acquisition-as-of and legacy-recovery-as-of decisions had no eligible
current candle at their original decision time. These are counts of frozen
hypothesis evaluations, not trades, fills, win rates, profitability or
point-in-time market-availability evidence. The latest-retained view is
diagnostic only.

## M5 risk-scenario implementation

Added an explicit research-only contract assumption model and API-backed
calculator. The user must supply exact contract identity and expiry, point
value, tick size, assumed margin, stop distance, round-trip costs, slippage,
available scenario capital, per-position risk percentage, daily risk limit and
daily risk already used. No current Standard Bank fee, tick, multiplier or
margin is inserted as a default or represented as verified.

The calculator rounds stop distance up to the assumed tick and computes a
whole-contract count capped by the per-position risk budget, remaining daily
risk and available scenario capital versus assumed margin. The isolated test
scenario returned five contracts using invented test values; this confirms
the arithmetic only. It is not account sizing, is not connected to a live or
paper position, and cannot create or prepare a broker order. An incomplete
scenario explicitly returns unavailable with the missing assumptions.

## M3/M4 requirement disposition

| Disposition | Finding |
|---|---|
| Implemented and verified | Revision-aware retained replay, three distinct modes, frozen evaluation, summary-only comparison API, bounded detail/provenance retrieval, and the M5 scenario calculator passed focused and headless checks. |
| Implemented but awaiting native runtime verification | The single-owner M3 export/collector path and isolated storage exist; authenticated collector activation/restart, current source freshness/live-delay classification, native source reconciliation and runtime continuity evidence remain open. The matrix reads retained historical captures, not a live feed. |
| Genuine outstanding implementation | M5 manual broker-fill reconciliation remains incomplete in the existing M5 record. |
| Research limitation | Detailed approved M3/M4 acceptance criteria and an IT01–IT14 allocation were not recovered. Provider publication time, live/delayed classification, current expiry-specific tick/margin, complete account costs, rollover semantics and adequately powered out-of-sample results are unverified. No performance claim is made. |
| Superseded by owner directive | Separate written export/storage permission for the already retained captures, another ViewPoint login, another CSV/recapture, and repeated historical-data acceptance are not prerequisites for isolated implementation. The retained ALSI/ALMI data are accepted for development; this is not a claim about wider licensing, live operation or broker terms. |

Formal M3 foundation and M4 milestone acceptance remain open because the
detailed approved acceptance criteria were not recovered. This limits the
formal status claim; it does not block owner-authorized offline engineering.
The complete current status is in the [milestone disposition](PROJECT_B_MILESTONE_DISPOSITION.md).

## Verification and integrity

- Focused API/UI tests: **11 passed**.
- Research-risk tests: **4 passed**.
- Fresh isolated headless Edge verification: matrix summary-only response,
  all three replay modes, ALSI and ALMI hypothesis coverage, bounded decision
  detail, unavailable risk state, and an explicitly labelled risk scenario
  passed. The existing synthetic signal → next-bar-close entry → monitoring
  → exit → review → report journey also passed.
- Browser page errors, unexpected console errors, failed requests and
  unexpected HTTP errors: **0**. Two expected 404s were the initial unsaved
  synthetic-position lookup and the ALMI legacy-recovery selection with no
  eligible observations.
- Protected-artifact checks: **54/54 passed**.
- Python compilation, JavaScript syntax and `git diff --check`: passed.
- Retained futures-store SHA-256 before and after browser verification:
  `63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.
- Temporary test server, browser context and synthetic SQLite store: closed
  or removed. No operational database, broker session, account or order
  action was used. PB01 native portfolio verification remains separate.

## Changed files

- `project_b_paper.py`
- `project_b_research_risk.py`
- `templates/project_b_terminal.html`
- `static/js/project-b-terminal.js`
- `static/css/project-b-terminal.css`
- `test_project_b_paper.py`
- `test_project_b_research_risk.py`
- `scripts/check_project_b_frozen_terminal.py`
- `docs/m4/M4_EXECUTION.md`
- `docs/m5/M5_EXECUTION.md`
- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`
- `docs/project_b/recovery/PROJECT_B_MILESTONE_DISPOSITION.md`

**Single next executable Project B task:** implement an isolated,
owner-entered, post-fill broker-fill reconciliation record. Keep it strictly
manual and post-fill; do not add order submission, preparation, amendment or
cancellation.

PB01 native portfolio verification remains an independent pending operational
task and is not a prerequisite for this Project B work.
