# Project B master-roadmap M4 checkpoint

**Current owner directive (5 December 2026):** Historical requests below for another owner data sample, written export approval, or a repeated historical acceptance exercise are superseded by [Issue #1](https://github.com/201590022033/JSE-Trading-Execution-Dash/issues/1). The retained native ALSI and ALMI captures are accepted for isolated software development. Unknown broker terms and unproven live status remain explicit; no live order path is enabled.

**Status:** ACTIVE — RESEARCH ENGINEERING AND DATA ACCESS; EMPIRICAL RESEARCH GATED

**Owner authorization:** 30 November 2026 in this Codex task.
Scope: Project B M4 research stage in the master roadmap, not a similarly
numbered research or Strategy Radar milestone.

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
| ALMI/ALSI historical 5-minute OHLCV rights and source | Not verified. OST's delayed/live label conflict and visible chart do not prove downloadable history or reuse rights. No proxy or synthetic data substitutes for ALMI. |
| Current expiry-specific contract and tick | Not verified. Current multiplier display was observed, but minimum tick and full contract/roll terms are unresolved. |
| Full cost and fill model | Incomplete. R12.50/contract ex VAT is provisional; per-contract model support and all-in costs are missing. |
| Local ALMI/ALSI research dataset | None was identified in the inspected Project B repository workspace. |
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

The written question set is in `docs/m4/M4_DATA_REQUEST.md`. No request has been
sent and no data has been downloaded. Keep M4 empirical work gated until the
source terms and format are confirmed in writing.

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
- Do not create empirical results without permitted ALMI/ALSI data.
- Request an authorized ALMI/ALSI data sample and intended-use terms using
  `docs/m4/M4_DATA_REQUEST.md`; build a format-specific importer only after JSE
  or CME provides the licensed file and specification.
- At the scheduled OST review, inspect the same account page read-only, capture
  the displayed values and update provisional/account-confirmed status.
- Obtain written OST/JSE confirmation of feed/history rights, contract tick and
  expiry terms, and complete fees before data-dependent research.
- Keep broker entry, submission and fill confirmation manual. Do not enable a
  paid data package, submit a product application, promote to operational
  `master`, or push this checkpoint.

## 2 December 2026, 09:00 SAST — OST cost follow-up

The scheduled Cost Structure recheck was blocked when the existing session redirected to login. Owner sign-in is needed before rechecking account margin, spreads, market-data charges and current brokerage. The 1 December account display showed index-futures brokerage R12.50 per contract, minimum R12.50, excluding VAT; it did not establish a complete verified round-trip cost schedule.
