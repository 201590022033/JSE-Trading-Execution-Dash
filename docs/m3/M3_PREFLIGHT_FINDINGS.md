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
| IT02 data feasibility | Partial. Exchange products and licensing obligations identified; the user's entitlement, feed and usable history are unverified. |
| IT03 charts | Candidate review exists in the M0 report; no library was selected or installed. |
| IT04 workspace | No detailed layout or journey acceptance was recovered. |
| IT05 contracts | Blocked on current contract and expiry-specific evidence. |
| IT06 costs/risk | Partial. The JSE 2026 on-screen/reporting fee rates for equity index futures were found; OST account charges, margin, financing and market-data fees remain unverified. |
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
| Futures-account activation | Prior read-only OST page showed **Futures Application Received**, with enabling described as taking up to two business days. This shows application receipt, not present activation. No later authenticated activation check is recorded. |
| Live/delayed quote entitlement and price | Unverified for ALSI/ALMI. OST's public fees page lists a 15-minute delayed ViewPoint package and live depth tiers, but does not establish which futures contracts those tiers cover. Share/index per-quote prices are not evidence of futures pricing. |
| Depth, spread, OHLCV, exports/API | No current futures-specific quote showing these fields or terms was obtained. No API, export or historical access right is verified. |
| Source clocks and bars | Contractual source timestamp basis, interval start/end convention, quote delay, session handling and freshness SLA remain unknown for the intended futures source. |
| License for a personal research dashboard | JSE's market-data policy treats live derivatives data and non-display use as separately governed. It states that a Non-Display User must enter a JSE Data Agreement and pay the applicable price-list fees; classification and unit count depend on the described use. The public JSE FAQ says its price list and licensed-product details are available in Market Data Connect to data customers; exact prices were not exposed on public pages. Ask JSE to classify this app's mix of chart display and strategy calculations, and confirm fees before using live data. Do not scrape OST or repurpose its screen data. |

The owner's undated OST Cost Structure screenshot shows account-specific cash,
equity/warrants and CFD rows, but no Futures row. It does not verify any
ALSI/ALMI fee, margin, VAT, spread, finance or market-data charge. Its CFD
values must not be applied to futures.

### Exchange fee component

JSE Market Notice 371/2025 states that, effective 2 January 2026, equity index
futures trading fees are 0.100 basis points for on-screen trades and 0.137
basis points for reported trades. It says the clearing fee is included in the
fee charged by the JSE for derivative trading. This verifies an exchange-level
rate component only. It does not establish the exact cost debited by Standard
Bank for this account, any broker fee/VAT treatment, or whether fees are
bundled. The OST screenshot still has no Futures schedule, so no full
round-trip cost can be calculated or stored as verified.

### Contract evidence and limits

The public OST futures page lists ALSI and ALMI, but also presents changeable
example margin/cost figures. Its margin text says requirements can change with
SAFEX. These examples are not treated as current account terms.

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
approved M3 scope and package map are absent; licensed futures data and current
contract/cost terms are also unverified. Keep all 14 IT packages open until
their acceptance mapping is approved and evidenced.

To clear the external gates, obtain a current answer from OST/JSE covering:

1. whether the Futures application is active for this account and which ALMI/
   ALSI maturities are enabled;
2. the current broker margin, per-side brokerage, VAT, exchange/clearing
   charge pass-through or bundling, spread treatment,
   financing/variation-margin rules and any other account fees;
3. whether ViewPoint gives futures Level 1 or Level 5 depth, quote delay and
   per-quote/package pricing, and whether the quote can be exported;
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
