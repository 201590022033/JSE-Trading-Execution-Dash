# Project B master-roadmap M4 checkpoint

**Status:** ACTIVE — RESEARCH PROTOCOL AND READINESS; EMPIRICAL RESEARCH GATED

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
not a per-contract brokerage charge. Do not put R12.50 into that field or use
it for multi-contract research until the cost model can represent contract
count and VAT correctly. Exchange-fee treatment, spread/slippage, financing,
market-data charges and other account fees also need evidence.

## Research readiness status

| Gate | Status |
|---|---|
| Approved M4 research acceptance criteria | Not recovered; use the approved Project B planning seed and record remaining detail as open. |
| ALMI/ALSI historical 5-minute OHLCV rights and source | Not verified. OST's delayed/live label conflict and visible chart do not prove downloadable history or reuse rights. No proxy or synthetic data substitutes for ALMI. |
| Current expiry-specific contract and tick | Not verified. Current multiplier display was observed, but minimum tick and full contract/roll terms are unresolved. |
| Full cost and fill model | Incomplete. R12.50/contract ex VAT is provisional; per-contract model support and all-in costs are missing. |
| Local ALMI/ALSI research dataset | None was identified in the inspected Project B repository workspace. |
| Empirical backtest | Not run. No approved input series and complete cost/contract specification are available. |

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
- `hr11_research.py` is an offline, explicit-input runner with no synthetic
  default series. It uses the general HR11 technical ensemble and hypothetical
  next-interval-open paper assumptions; it does not implement the four Project
  B hypotheses or establish actual ALMI fills/costs. Treat it as a possible
  plumbing reference, not M4 acceptance evidence.
- Existing Strategy Radar intraday collectors and EODHD historical adapters
  concern other mapped products and do not establish ALMI/ALSI entitlement or
  contract data.

No Project B feature code or empirical results were added in this checkpoint.
The missing ALMI hypothesis definitions, contract-unit fee representation and
approved data path are specific M4 implementation gates.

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

- Define exact entry, exit, session, fill and parameter rules for each of the
  four candidate hypotheses from the approved planning seed before coding the
  M4 research engine. Do not create empirical results without permitted
  ALMI/ALSI data.
- At the scheduled OST review, inspect the same account page read-only, capture
  the displayed values and update provisional/account-confirmed status.
- Obtain written OST/JSE confirmation of feed/history rights, contract tick and
  expiry terms, and complete fees before data-dependent research.
- Keep broker entry, submission and fill confirmation manual. Do not enable a
  paid data package, submit a product application, promote to operational
  `master`, or push this checkpoint.
