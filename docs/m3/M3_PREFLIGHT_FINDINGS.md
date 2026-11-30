# Project B M3 preflight findings

**As of:** 30 November 2026 (SAST)
**Worktree:** isolated `development` branch
**Status:** preflight evidence recorded; feature acceptance remains gated.

## Authority and recovered scope

The owner explicitly authorized the Project B M3 preflight on 30 November
2026. The governing `JSE_M0_CODEX_GO_PACK.md` had set M3–M6 as downstream work
outside the original M0 GO; the M2 entry gate requires detailed approved scope
and verified data/contract/fee evidence before live-data-dependent features.
The pack describes Project B as an independent intraday workspace for ALMI
execution and complementary ALSI research, with licensed market data,
interactive charting, separate research, risk/cost arithmetic and manual broker
execution. It names the broad M3–M6 progression as foundation, research,
assisted execution and acceptance. It does not define detailed M3 acceptance
criteria or allocate `IT01`–`IT14` to those four milestones.

The local Project B document remains the provisional seed. The searched
`Intraday Terminal Planning`, `Locate Project B`, and `Explain ALMI Top 40`
conversations recover useful intent but no signed, detailed M3 specification
or package-to-milestone map. The planning conversation identifies a dedicated
ALMI/ALSI intraday workspace, charts, strategies, sizing, risk, a demo/paper
path, alerts and manually confirmed execution. The four research hypotheses
mentioned in the older discussion are opening-range breakout, VWAP trend
continuation, long impulse and short impulse. Treat these as research ideas,
not proof of an approved final strategy set. The older calculator examples
contain unverified margin and cost assumptions; none are carried into this
checkpoint as broker facts.

### Project B package status

The seed does not map the packages to master-roadmap milestones. These rows
record preflight evidence only; they do not close any IT package.

| Package | Preflight result |
|---|---|
| IT01 architecture audit | Static boundary audit recorded below; acceptance criteria were not recovered. |
| IT02 data feasibility | Partial. OST returned ALMI/ALSI quote pages and five displayed depth levels, but the page's `Live` label conflicts with a delayed-price route and account feed terms/history rights remain unverified. |
| IT03 charts | Candidate review exists in the M0 report; no library was selected or installed. |
| IT04 workspace | No detailed layout or journey acceptance was recovered. |
| IT05 contracts | Partial. OST shows the December 2026 contracts, expiry, point multipliers and account margin display; minimum tick and full current contract terms remain unverified. |
| IT06 costs/risk | Partial. The JSE 2026 exchange rates and OST displayed initial margins were found; the account cost schedule still has no Futures row, and broker charges, financing and market-data fees remain unverified. |
| IT07–IT14 | No package acceptance claimed. These include research, ticket/stops, demo, replay/paper, session risk, journey and integration. |

## Current-repository architecture audit

- `intraday_data.py` defines a provenance-conscious bar contract: explicit
  source and data grade, aware UTC event/availability/decision/ingestion times,
  session identity, OHLCV, optional bid/ask/VWAP, delay and stale state. This
  is a reusable research boundary, not a provider entitlement or live feed.
- `intraday_instruments.py` can represent futures, multiplier, tick, margin,
  fees and data capabilities. Its default registry has no ALMI or ALSI
  execution-contract definition. Unknown products do not fall back to an
  equity or proxy.
- `intraday_costs.py` requires a matching instrument cost schedule and required
  unit metadata. A missing or mismatched schedule makes the calculation
  unavailable. This fail-closed behavior is suitable as a design constraint;
  no ALMI/ALSI values were added.
- Strategy Radar intraday capture is a separate research subsystem. Its
  retained ViewPoint input is a manual CSV convention for mapped share symbols;
  its EODHD adapter is explicitly delayed historical 5-minute data, gated by
  entitlement, mapping, units and quota. Neither establishes licensed
  ALMI/ALSI live quotes, futures history or broker execution capability.
- M0 reviewed OpenAlgo Charts, KLineChart, Lightweight Charts and TradeCanvas.
  It selected and installed none because the exact interactions and data gates
  were open. No Project B chart dependency has been added.

## Data and licensing gate

| Requirement | Evidence and status |
|---|---|
| Futures trading permission | The authenticated OST contract pages explicitly say **You are unable to trade “Index Futures” on this account**. The Product Registration page offers an `Enable Futures trading` option and `Apply`; it was left untouched. This is direct evidence that account trading permission is not available in the inspected session. The prior application-received message does not override the current denial. |
| Futures quote access and classification | OST returned ALMI/ALSI quote pages with a `Bid & Offer (Live)` label and five displayed depth levels at 11:37–11:38 SAST on 30 November 2026. However, the quote route includes `priceTypeSelection=Delayed`, and the product finder defaults to `Delayed`. Treat feed class/paid entitlement as unresolved until OST confirms it; no quote prices were copied into this record. |
| Chart/history, OHLCV, exports/API | The contract page describes an intraday graph whose blue line is VWAP per 5-minute interval and exposes history controls. This proves a chart view is present, not downloadable 5-minute OHLCV. No historical data range, CSV/API access or reuse right is verified. |
| Source clocks and bars | OST displayed quote timestamps of 11:37–11:38 SAST, but the contractual source clock, interval start/end convention, delay, session handling and freshness SLA for a permitted research feed remain unknown. |
| License for a personal research dashboard | JSE's market-data policy treats live derivatives data and non-display use as separately governed. It states that a Non-Display User must enter a JSE Data Agreement and pay the applicable price-list fees; classification and unit count depend on the described use. The public JSE FAQ says its price list and licensed-product details are available in Market Data Connect to data customers; exact prices were not exposed on public pages. Ask JSE to classify this app's mix of chart display and strategy calculations, and confirm fees before using live data. Do not scrape OST or repurpose its screen data. |

The owner's undated OST Cost Structure screenshot and the current signed-in
Cost Structure page inspected on 30 November show cash, equity/warrants and CFD
rows but no Futures row. This confirms that the account page does not present a
Futures fee schedule. It does not establish per-side futures brokerage, VAT,
exchange-fee pass-through, spread, financing or market-data charges. CFD
values must not be applied to futures.

### Exchange fee component

JSE Market Notice 371/2025 states that, effective 2 January 2026, equity index
futures trading fees are 0.100 basis points for on-screen trades and 0.137
basis points for reported trades. It says the clearing fee is included in the
fee charged by the JSE for derivative trading. This verifies an exchange-level
rate component only. It does not establish the exact cost debited by Standard
Bank for this account, any broker fee/VAT treatment, or whether fees are
bundled. The inspected OST schedule still has no Futures row, so no full
round-trip cost can be calculated or stored as verified.

### Contract evidence and limits

The authenticated OST Index Futures catalogue and contract pages inspected on
30 November 2026 list `ALMI DEC-26` and `ALSI DEC-26`, both with displayed expiry
17 December 2026, underlying `TOP 40 - (TRADEABLE)`, and status `Trading/Open`.
The account pages display initial margin of R13,618.50 for ALMI and R136,185.00
for ALSI. Their contract detail shows 1 rand per point for ALMI and 10 rand per
point for ALSI; both show 7.46-times gearing. These are time-sensitive OST
display values, not a fixed margin promise or permission to trade. No minimum
price movement/tick, current settlement procedure, daily limit or rollover
rule was established. The Product Registration form was not submitted.

The OST quote pages returned a five-level bid/offer panel, chart controls for
intraday through longer history, and a graph described as VWAP per 5-minute
interval. The quote pane labels itself `Live`, while its URL identifies a
delayed price selection. Do not classify this as an approved live feed or
exportable historical series until OST resolves that discrepancy in writing.

The public OST futures page lists ALSI and ALMI, but also presents changeable
example margin/cost figures. Its margin text says requirements can change with
SAFEX. Those public examples are not substituted for the account-specific
values above.

The JSE's public index-futures fact sheet is dated August 2012. It lists ALSI
as R10 per point and ALMI as R1 per point, with quarterly expiry conventions.
However, its ALMI minimum-movement row says one index point is R10, while the
JSE's 2010 ALMI notice says one index point is ZAR1. The source documents are
old and conflict on the ALMI tick value. They do not establish today's exact
expiry-specific contract identifiers, tick, margin, settlement or rollover
terms. No production or research contract definition has been created from
them.

## Gate decision and next evidence

**M3 feature implementation is not cleared by this preflight.** The full
approved M3 scope and package map are absent. OST quote views are available,
but the account explicitly cannot trade Index Futures, feed classification and
history rights are unresolved, and the Futures cost schedule is absent. Keep
all 14 IT packages open until acceptance mapping and data/contract/cost terms
are approved and evidenced.

To clear the external gates, obtain a current answer from OST/JSE covering:

1. whether the futures trading application has completed, which ALMI/ALSI
   maturities are enabled, and why the account currently receives the Index
   Futures trading-denied message;
2. the current broker margin, per-side brokerage, VAT, exchange/clearing
   charge pass-through or bundling, spread treatment,
   financing/variation-margin rules and any other account fees;
3. whether the five-level futures quote pane is delayed or live, which
   ViewPoint level/package applies to futures, the per-quote/package charge,
   and whether the quote/history can be exported;
4. whether futures OHLCV and historical data are available, the date range and
   timestamps, and whether storage/use in a personal research dashboard is
   permitted;
5. whether an API or feed is offered, its terms, costs, quotas and required
   JSE data agreement; how JSE classifies live data displayed in this app and
   consumed by research calculations; and
6. current JSE contract specifications for ALSI and ALMI, including exact
   expiry-specific codes/identifiers, multiplier, minimum price movement,
   cash settlement, expiry procedure, market hours and rollover.

Broker order entry, submission and fill confirmation remain manual. Paper fills
must remain distinct from broker-confirmed fills. No account setting, data
package, order, operational service, database or research gate was changed in
this preflight.

## Public source record

Checked 30 November 2026. Public pages are not account-specific and do not
replace written confirmation of current terms.

- [Standard Bank OST futures](https://onlinesharetrading.standardbank.co.za/standimg/OST/futures.html) — product overview and illustrative, changeable terms.
- [Standard Bank OST fees and costs](https://onlinesharetrading.standardbank.co.za/standimg/OST/fees-and-costs.html) — public ViewPoint/live-price schedules; futures coverage is not established there.
- [JSE Market Notice 371/2025: 2026 Equity Derivatives fee changes](https://clientportal.jse.co.za/Content/JSENoticesandCircularsItems/JSE%20Market%20Notice%2037125%20EDM%20-%20Equity%20Derivatives%20Market%20Price%20Changes%20for%202026.pdf) — current exchange-level on-screen and reported index-futures rates; not a complete OST account schedule.
- [JSE Index Futures Contract Specifications (August 2012)](https://www.jse.co.za/sites/default/files/jse_document_manager/RW/Internal/Equity%20Index%20Futures/ContractSpecifications.pdf) — historical multiplier/expiry reference; not current validation.
- [JSE Market Notice F4384 (2010)](https://clientportal.jse.co.za/Content/JSENoticesandCircularsItems/NoteF4384.pdf) — historical ALMI notice with the conflicting tick-value statement.
- [JSE Market Data Policies v5.0](https://www.jse.co.za/sites/default/files/media/documents/jse-market-data-policies/JSE%20Market%20Data%20Policies%20v5.0.pdf) — derivative pricing, non-display use and data-agreement framework.
- [JSE Market Data Connect FAQ](https://www.jse.co.za/market-data/market-data-connect-portal-faq) — the portal exposes the price list and product licences to market-data customers; public answer pages do not state the applicable personal subscription cost. Market Data Sales Support: `mdsupport@jse.co.za`, `+27 11 520 7157`, weekdays 08:00–17:00 SAST.
- [JSE Equity Derivatives Data Records](https://www.jse.co.za/files/equity-derivatives-data-records) — product-category entry point; direct product and price details still require JSE confirmation.
