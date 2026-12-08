# Project B master-roadmap M4 checkpoint

## Current M4 disposition — 9 December 2026

The retained-data replay, frozen evaluation and summary-only matrix are
selectively integrated into the Project B release candidate and were exercised
through the actual integrated dashboard using the retained ALSI/ALMI store.
The isolated SQLite backup was checked for integrity and exact ordered-row
parity with its development source; its byte hash differs because the
candidate copy was produced through SQLite's backup API. The candidate browser
run did not modify the store.

This integration proves neither point-in-time market availability nor
strategy performance. Provider publication clocks, complete current
contract/account costs, and adequate prospective or out-of-sample results
remain unestablished. Formal M4 acceptance remains open because the original
approved criteria and IT01–IT14 allocation were not recovered. See the
[M6 candidate result](../m6/PROJECT_B_M6_RELEASE_CANDIDATE_RESULT_2026-12-09.md)
and [milestone disposition](../project_b/recovery/PROJECT_B_MILESTONE_DISPOSITION.md).

## Current disposition — 8 December 2026

M4's retained-data timeline, frozen evaluation and read-only comparison are
implemented and synthetically verified as recorded below. The 5,592
evaluation rows and their signal counts remain diagnostics, not trades,
performance or profitability. Formal M4 acceptance stays open because the
original detailed approved criteria and IT01–IT14 allocation were not
recovered. Point-in-time availability, provider publication clocks, complete
current contract/cost terms and adequate out-of-sample evidence are not
established. The owner's retained-data acceptance authorizes implementation;
it does not convert those limitations into verified evidence.

M5's current manual workflow and M6 handoff are recorded in
[M5 execution](../m5/M5_EXECUTION.md) and the
[M6 acceptance work package](../m6/M6_ACCEPTANCE.md). No additional M4
historical-data audit or acceptance exercise is recommended.

## 8 December 2026 — frozen comparison and M5 risk-scenario slice

The read-only comparison view is implemented in the existing Project B
terminal. It returns 12 summary rows per replay mode for the two exact retained
contracts, four base hypotheses per contract, and the ALMI variant requiring
exact-time ALSI confirmation. The browser receives summary rows only. A
selected evaluation retrieves its decision cutoff, bounded observation
references and source/revision clocks; numeric signal values remain redacted.
The three replay modes remain separately selectable.

The endpoint reuses the accepted frozen-evaluation evidence only when its
recorded source-store SHA-256 matches the current isolated futures store. If
the evidence is absent or stale, it invokes the existing read-only evaluator;
it never selects stale results for a changed source store. The retained store
hash before and after headless verification remained
`63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.

The independently authorized M5 slice adds an explicitly labelled research
contract-assumption model. It requires the user to enter exact contract and
expiry, point value, tick size, margin, stop, round-trip cost, slippage,
available scenario capital and daily-risk inputs. Stop distance rounds up to
the assumed tick; whole-contract size is capped by per-position risk, remaining
daily risk and assumed margin. No broker terms are defaults or described as
verified. The output is not account sizing, a broker ticket or an order; it is
not linked to the account or journal.

**Disposition:** the engineering work in this package is implemented and
verified. Formal M3 foundation and M4 milestone acceptance remain unresolved:
the repository still does not contain detailed approved M3/M4 acceptance
criteria or an IT01–IT14 allocation. This missing prose prevents a formal
acceptance claim, not authorized offline development. The owner has accepted
the retained native captures for isolated implementation; no further login,
CSV or historical-data acceptance exercise is a prerequisite. Point-in-time
availability, live/delayed status, actual account contract terms, complete
costs and strategy performance remain unverified research limitations.

**Validation:** 15 focused tests passed; the fresh headless Edge run rendered
all three matrix modes, the ALSI/ALMI comparison, bounded detail and both an
incomplete and fully specified illustrative risk scenario. The existing
synthetic-only lifecycle remained functional. No unexpected console, page,
network or HTTP errors occurred; the two expected 404s were the initial
unsaved synthetic-position lookup and the retained ALMI selection with no
eligible legacy-recovery observations. The temporary server, browser context
and synthetic store were closed or removed. Protected artifacts passed
**54/54**. Python compilation, JavaScript syntax and `git diff --check`
passed. No broker, operational store or live session was touched.

Full disposition, changed files, limitations and the next action:
[M4 matrix and M5 risk result](../project_b/recovery/PROJECT_B_M4_MATRIX_M5_RISK_RESULT_2026-12-08.md).

**Current owner directive (5 December 2026):** Historical requests below for another owner data sample, written export approval, or a repeated historical acceptance exercise are superseded by [Issue #1](https://github.com/201590022033/JSE-Trading-Execution-Dash/issues/1). The retained native ALSI and ALMI captures are accepted for isolated software development. Unknown broker terms and unproven live status remain explicit; no live order path is enabled.

**Status:** ACTIVE — RESEARCH ENGINEERING AND DATA ACCESS; EMPIRICAL RESEARCH GATED

**Owner authorization:** 30 November 2026 in this Codex task.
Scope: Project B M4 research stage in the master roadmap, not a similarly
numbered research or Strategy Radar milestone.

## 8 December 2026 — frozen-hypothesis evaluation and synthetic lifecycle

The read-only evaluator ran all four frozen version-1 hypotheses against
304 latest-retained ALSI and 81 ALMI candles in each of the three replay modes.
The latest-retained ALSI diagnostic produced 3 opening-range longs, 1
opening-range short, 36 impulse longs and 43 impulse shorts; VWAP remained
unavailable because source VWAP/volume requirements are unmet. No ALMI
directional signal was produced. Every acquisition-as-of and
legacy-recovery-as-of decision had zero eligible current candles at its
original decision time. The 12 exact-time ALSI-confirmation summaries also
produced no directional signals and preserve the separate contracts.

The detailed evaluation contains 5,592 decision rows, 36 summaries and 2,043
provenance entries. Missing-current-candle rows retain older selected context
IDs/clocks separately from actual input IDs. Source numeric indicator values
are redacted from persisted evidence. Read-only replay left the retained
futures-store hash unchanged.

The existing synthetic-only lifecycle was exercised in a fresh headless Edge
context through signal, next-bar-close entry, stop monitoring/target exit,
review and isolated journal. Risk sizing remained unavailable without
user-supplied terms. The native historical terminal rendered selected ALSI
evaluation rationale/entry conditions and the three distinct replay modes.
There were no unexpected browser or HTTP errors; two expected not-found
responses were the initial unsaved-position lookup and an ALMI selection with
no eligible observations. Temporary browser/server/store resources were
closed or removed.

Focused Project B regressions: **59 passed**; protected artifacts: **54/54**;
headless Edge acceptance, JavaScript/Python syntax and `git diff --check`
passed. The retained futures-store SHA-256 remained
`63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.
Full matrix, rejection reasons, limitations and changed files: [frozen-hypothesis
evaluation result](../project_b/recovery/PROJECT_B_M4_FROZEN_HYPOTHESIS_EVALUATION_2026-12-08.md)
and [decision-level evidence](../project_b/recovery/PROJECT_B_M4_FROZEN_HYPOTHESIS_EVALUATION_2026-12-08.json.gz).

M4 remains active, not complete: the approved M4 acceptance criteria were not
recovered, M3 formal foundation acceptance remains open, and the historical
evidence is not point-in-time performance or profitability evidence. No
broker or operational action was performed.

**Next executable task:** expose the verified frozen matrix in the existing
terminal through a read-only comparison view that carries mode/cutoff and
decision provenance. Keep native history read-only and broker actions manual.

## 8 December 2026 — revision-aware retained timeline

The read-only timeline is implemented over the retained ALSI/ALMI SQLite
captures. It preserves every eligible numeric OHLCV source version and capture
provenance, selects deterministically by the accepted download/acquisition/
labelled-recovery clock hierarchy, and identifies equal-clock conflicts rather
than choosing arbitrarily. Replay modes are distinct: latest retained view,
acquisition-aware as-of with a required cutoff, and legacy recovery-clock
only. Incomplete/future observations are excluded; the chart and frozen
hypothesis evaluator consume the same selected 5-minute rows. Provider
publication time remains unknown.

At the latest retained frontier, coverage is 304 ALSI and 81 ALMI candles, with
zero unresolved same-clock conflicts. At `2026-12-08T12:16:00Z`, the
acquisition-aware mode selects 151 ALSI and 81 ALMI candles; the separate
legacy-only mode selects 153 ALSI and no ALMI candles. The latest API returned
HTTP 200 for both exact contracts. The actual API impulse-long evaluation was
available with no signal for ALSI and unavailable for ALMI due to a retained
within-session gap; these are diagnostics, not trading or performance results.

The earlier report's 154 repeated timestamps with differing serialized
OHLCV fields comprise 87 numeric revisions (81 ALSI, six ALMI) and 67
formatting-only differences. Original bytes and normalized source rows were
not changed. The read-only runtime store hash remained
`63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.
Focused tests: **68 passed**; protected artifacts: **54 checked, zero
failures**; Python compilation, JavaScript syntax and `git diff --check`
passed. Full evidence and examples: [revision-aware timeline result](../project_b/recovery/PROJECT_B_M4_REVISION_AWARE_TIMELINE_RESULT_2026-12-08.md).

**Completed:** broader frozen-hypothesis evaluation is recorded in the
[frozen-hypothesis result](../project_b/recovery/PROJECT_B_M4_FROZEN_HYPOTHESIS_EVALUATION_2026-12-08.md).

## 8 December 2026 — retained-capture implementation update

The owner accepts the retained native ALSI and ALMI captures for isolated
implementation; no further login, manual export, screenshot or historical
acceptance exercise is required. This acceptance does not establish live versus
delayed status, additional licensing rights, complete costs or empirical
performance. The replay importer now uses the recorded download-completion
clock (then acquisition time, then an explicitly labelled legacy recovery
fallback) to exclude bars unfinished at capture. See the [capture-clock
result](../project_b/recovery/PROJECT_B_CAPTURE_CLOCK_ELIGIBILITY_RESULT_2026-12-08.md)
and [canonical checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md).

**Completed 8 December 2026:** validated retained ALSI/ALMI provenance, replay
eligibility, gaps, revisions and frozen hypothesis outputs. See the [M4
retained replay result](../project_b/recovery/PROJECT_B_M4_RETAINED_REPLAY_RESULT_2026-12-08.md).

The isolated store contains 130 captures (91 ALSI, 39 ALMI), 2,545
capture-row observations and 2,446 eligible rows; these include overlapping
snapshots. The deduplicated coverage is 304 eligible ALSI intervals across
four sessions and 81 eligible ALMI intervals across three. All captures
reparsed with matching contract identities and normalized rows. There were
228 repeated timestamps. The prior 154 count was based on serialized OHLCV
text differences; decimal normalization identifies 87 numeric revisions (81
ALSI, six ALMI) and 67 formatting-only differences. No incomplete-at-capture
bars or invalid OHLCV rows were found. Within-session gaps remain unclassified
(two ALSI gap boundaries/50 absent slots; 33 ALMI/91); sparse futures activity
and incomplete exports cannot be distinguished from these captures alone.

Frozen hypothesis diagnostics on the pinned ALSI archive produced two
opening-range long, 25 impulse-long and 24 impulse-short signals; VWAP was
unavailable because source VWAP is absent/unverified. All pinned ALMI
hypotheses were unavailable due to short/incomplete session history. The
current API-selected captures contain 14 bars per contract, insufficient for
all four hypotheses. Signals are not fills or performance evidence. API/chart
bar data matched the parser for both contracts, and no future input record
entered a decision. Provider publication time remains unknown.

## Handoff and boundary

The owner directed transition from the M3 preflight checkpoint to M4 research
preparation. M3's formal foundation acceptance remains open: the detailed
approved M3 criteria and IT01–IT14 milestone map were not recovered. This M4
authorization allows research protocol and readiness work. It does not waive
data licensing, contract, cost, or eventual acceptance evidence.

Project B's approved planning seed concerns ALMI execution with complementary
ALSI signals. Candidate hypotheses are opening-range breakout, VWAP trend
continuation, long impulse, and short impulse. They remain candidates; no
profitability or approved final-strategy claim is made.

## Provisional cost input

The owner authorized **R12.50 per contract, excluding VAT**, as a provisional
brokerage input. Public OST futures examples charge brokerage separately on
opening and closing legs. The authenticated account's Cost Structure page has
no Futures row, so account applicability and full round-trip charges remain
unverified. A one-time Codex reminder is scheduled for **Wednesday 2 December
2026 at 09:00 SAST** to inspect `My Account → Cash → Cost Structure` in the
existing signed-in OST session and update this record. The reminder is not
evidence of account-specific fees.

The existing `intraday_costs.py` schedule represents `broker_fee_per_order`,
not a per-contract brokerage charge; R12.50 must not be put into that field.
The new `project_b_costs.py` model charges it per contract on each side, but
returns only a partial subtotal until VAT and other costs are known.
Exchange-fee treatment, spread/slippage, financing, market-data charges and
other account fees also need evidence.

## Research readiness status

| Gate | Status |
|---|---|
| Approved M4 research acceptance criteria | Not recovered; use the approved Project B planning seed and record remaining detail as open. |
| Retained ALMI/ALSI five-minute OHLCV | Owner-accepted for isolated implementation from retained captures. Historical source status and broader reuse rights remain unverified; no proxy or synthetic data substitutes for ALMI. |
| Current expiry-specific contract and tick | Not verified. Current multiplier display was observed, but minimum tick and full contract/roll terms are unresolved. |
| Full cost and fill model | Incomplete. R12.50/contract ex VAT is provisional; per-contract model support and all-in costs are missing. |
| Local ALMI/ALSI research dataset | Retained native captures are available in the isolated Project B store and accepted for implementation; their live/delayed status remains unknown. |
| Empirical backtest | Not run. No approved input series and complete cost/contract specification are available. |
| Candidate signal layer | Implemented in `project_b_hypotheses.py`; parameter values below remain provisional, uncalibrated research assumptions. |
| Contract-unit cost estimate | Implemented in `project_b_costs.py`; R12.50 is carried as a partial brokerage subtotal and the all-in total fails closed. |

### Official historical-data route

The JSE's current public Historical Market Data page says historical Equity
Derivatives tick data is available through CME DataMine and describes it as
full-depth order-book messages. It says data can be packaged to customer
requirements and accessed by purchase. The page does not confirm ALMI/ALSI
availability by expiry, date range, current quote or permitted personal
dashboard/non-display use. The same public page's general disclaimer restricts
its data to personal use and says written JSE permission is needed to develop
or create a product using the data. That wording does not settle the terms of a
separately purchased historical feed, so the proposed local dashboard and
non-display research use must be approved in writing under the applicable
license before any data is ingested. The Market Data Connect policy index
separately lists Professional and Non-Professional End User and Non-Display
Training policies; the applicable classification and fees are unconfirmed.

A 2022 JSE brochure mentioned a limited complimentary extract for strategy
backtesting; the current historical-data page does not promise that offer, so
it must be re-confirmed. The Dec-2024 Equity Derivatives non-live specification
lists daily statistics, open interest, contract details, margin and close-out
reports; it does not establish five-minute OHLCV.

The written question set is in `docs/m4/M4_DATA_REQUEST.md` for any future,
separately approved data product. No additional request or download is needed
for implementation with the retained captures. Keep empirical claims gated
until source semantics, applicable terms and research acceptance evidence are
established.

Official references checked 30 November 2026:

- [JSE Equity Derivatives market data](https://www.jse.co.za/market-data/our-market-data-products/equity-derivatives-market-data) — live/intraday, end-of-day and historical products; full-depth historical tick data via CME DataMine.
- [JSE Historical Market Data](https://www.jse.co.za/market-data/historical-market-data) — custom historical requests and DataMine access; current availability and intended-use rights still need confirmation.
- [JSE Market Data Connect policies](https://marketdataconnect.jse.co.za/pages/market-data-policies) — lists separate professional/non-professional end-user and non-display policies; exact product classification and fees remain unconfirmed.
- [Equity Derivatives Non-Live Market Data Products Specifications 6.0 (Dec-2024)](https://clientportal.jse.co.za/Content/Market%20Data%20Equity%20Derivatives/Equity%20Derivatives%20Non-Live%20Market%20Data%20Products%20Specifications.pdf) — product list is daily/weekly/monthly statistics and reference/close-out reports, not five-minute bars.
- [JSE Market Data Connect FAQ](https://www.jse.co.za/market-data/market-data-connect-portal-faq) — product licences, fees and data agreements are handled through the client portal.

### Provisional candidate rules

These initial rules make the four seed hypotheses computable; they are not
claimed as detailed owner-approved acceptance criteria, calibrated strategies
or trading recommendations. All use completed 5-minute bars and signal at the
bar decision time:

- **Opening-range breakout:** first three bars after the supplied session open
  define the range; signal only when a later close crosses the range high or
  low. No buffer is assumed because the current contract tick is unverified.
- **VWAP trend continuation:** require source-reported interval VWAP and volume;
  signal only when the prior and current closes remain on the same side of
  cumulative session VWAP and cumulative VWAP slopes in that direction over
  three bars. Typical-price approximations are not substituted for source VWAP.
- **Impulse long/short:** compare the close move over three bars with one times
  the mean true range of the preceding fourteen bars. The current bar is
  excluded from the volatility threshold.
- **ALSI confirmation variant:** retain an ALMI signal only when the same
  hypothesis on ALSI has the same direction at the exact same event and
  decision times. A missing or misaligned ALSI signal is unavailable, not a
  pass.

The code returns signal records with input record IDs. It does not submit
orders, choose stops or generate fills. The existing HR11 evaluator can provide
later next-bar-open paper evaluation at configurable 5/15/30/60-minute and
session horizons, but that zero-latency entry is hypothetical, not an actual
broker fill.

## Existing code-path review

- `intraday_data.py` provides an immutable completed-bar contract with source
  identity, data grade, UTC-normalized event/availability/decision/ingestion
  times, interval validation, OHLCV and optional bid/ask. Its canonical loader
  rejects duplicate or overlapping records and `as_of` limits bars to the
  decision cutoff. This is a candidate input boundary, not an ALMI feed or data
  license.
- `intraday_instruments.py` can describe futures and fails closed for unknown
  instruments, but the default registry contains no ALMI/ALSI execution
  contracts. The observed multipliers alone are not enough to define them.
- `intraday_costs.py` requires an instrument-matched schedule and explicit
  unit metadata, then reports unavailable when metadata is missing. Its
  `broker_fee_per_order` is fixed per transition and cannot faithfully charge
  a fee per contract for multi-contract positions.
- `project_b_hypotheses.py` is a separate M4 layer over canonical 5-minute bars.
  It reports source-lineaged candidate signals, requires complete same-session
  prefixes, uses source-reported VWAP, and supports an exactly time-aligned
  ALSI confirmation variant. It never submits orders or fabricates fills.
- `project_b_costs.py` carries the provisional OST fee in a per-contract,
  per-side schedule. It separates VAT, exchange, spread and slippage; missing
  components keep the all-in total unavailable rather than treating them as
  zero.
- `hr11_research.py` is an offline, explicit-input runner with no synthetic
  default series. It uses the general HR11 technical ensemble and hypothetical
  next-interval-open paper assumptions; it does not establish actual ALMI
  fills/costs. Treat it as a possible evaluator reference, not M4 acceptance
  evidence.
- Existing Strategy Radar intraday collectors and EODHD historical adapters
  concern other mapped products and do not establish ALMI/ALSI entitlement or
  contract data.

Project B-specific candidate signals and a partial per-contract cost model are
implemented. No empirical results were added. The approved data path, complete
contract/cost schedule and actual fill evidence remain M4 implementation and
acceptance gates.

## Implementation validation checkpoint

- The new candidate signal and cost modules plus the directly related HR11
  data, feature, evaluation and cost regressions passed **38 focused unittest
  cases** on 30 November 2026.
- The protected-artifact check passed **54/54** with zero failures. No legacy
  benchmark hash changed.
- No full offline suite or empirical market-data backtest was run in this
  checkpoint. Synthetic bars were used only as software test fixtures.

## M4 protocol before any empirical claim

1. Preserve source/provider identity, license and data grade for every input;
   retain source event time, availability time, ingestion time and decision
   time in a consistent timezone.
2. Confirm bar interval boundaries, session calendar, contract identifier,
   expiry and rollover handling. Reject missing or stale inputs rather than
   filling them from another product or provider.
3. Freeze hypothesis definitions and parameters before evaluation. Keep a
   chronological development window and untouched later holdout; prevent
   look-ahead, overlapping-label leakage and tuning on the holdout.
4. Model actual ALMI contract units, per-contract fees on each side, VAT,
   exchange charges, spread and slippage. Separate simulated/paper fills from
   broker-confirmed fills.
5. Report trade counts, costs, drawdown and uncertainty alongside gross and
   net results. Do not describe a hypothesis as profitable from an in-sample
   result or a small sample.

## Next actions

- The listed parameterization is frozen as version 1 of the first M4 candidate
  comparison. Treat any future changes as a new version decided before the
  corresponding data run; do not tune on the later holdout.
- The revision-aware timeline, frozen-hypothesis evaluation and read-only
  terminal comparison are complete; see their result sections at the top of
  this record. Continue with the M5 manual broker-fill reconciliation work
  item without adding an order path.
- No owner login, recapture or additional data request is a prerequisite for
  this implementation task. Any future data product, account-specific terms or
  claims beyond retained-data software validation require their own evidence.
- Keep broker entry, submission and fill confirmation manual. Do not enable a
  paid data package, submit a product application, promote to operational
  `master`, or push this checkpoint.

## 2 December 2026, 09:00 SAST — OST cost follow-up

The scheduled Cost Structure recheck was blocked when the existing session redirected to login. Owner sign-in is needed before rechecking account margin, spreads, market-data charges and current brokerage. The 1 December account display showed index-futures brokerage R12.50 per contract, minimum R12.50, excluding VAT; it did not establish a complete verified round-trip cost schedule.
