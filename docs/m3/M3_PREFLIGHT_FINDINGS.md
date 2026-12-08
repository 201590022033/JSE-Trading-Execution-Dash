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

The shared-space page `Autonomous Coding Playbook — Projects A & B` (29
November 2026) is explicitly marked a planning draft, not implementation
authorization. It proposes a useful B1–B6 sequence from data feasibility and
workspace/charts through research, risk, paper/demo and integration, but does
not map those items or IT01–IT14 onto master-roadmap M3–M6. The user's M3 GO
authorizes this milestone, but the draft does not supply its missing detailed
acceptance criteria. It is recorded as planning evidence, not as a substitute
for that approval.

A read-only path inventory across local Git refs found no separate Project B
acceptance or milestone-mapping document; the only other repository file named
M3 is the unrelated Strategy Radar milestone. The M0/M2 preparation workspace
likewise contains only the provisional Project B seed.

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
| IT06 costs/risk | Partial. The JSE 2026 exchange rates and OST displayed initial margins were found. Public OST pages list index-futures brokerage at R12.50 per contract excluding VAT, with examples charging both opening and closing legs. The owner authorized this as a provisional model input on 30 November; recheck the authenticated account's Cost Structure page on Wednesday 2 December at 09:00 SAST. Account applicability, all-in costs, financing and market-data fees remain unverified. |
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
| Futures quote access and classification | OST returned ALMI/ALSI quote pages with a `Bid & Offer (Live)` label and five displayed depth levels at 11:37–11:38 SAST on 30 November 2026. However, the quote route includes `priceTypeSelection=Delayed`, and the product finder defaults to `Delayed`. The public OST fees page lists generic index quotes at 11 cents each, but does not establish whether that tariff covers futures quotes/depth or their use in this dashboard. Treat feed class, futures tariff and paid entitlement as unresolved until OST confirms them; no quote prices were copied into this record. |
| Chart/history, OHLCV, exports/API | The contract page describes an intraday graph whose blue line is VWAP per 5-minute interval and exposes history controls. This proves a chart view is present, not downloadable 5-minute OHLCV. No historical data range, CSV/API access or reuse right is verified. |
| Source clocks and bars | OST displayed quote timestamps of 11:37–11:38 SAST, but the contractual source clock, interval start/end convention, delay, session handling and freshness SLA for a permitted research feed remain unknown. |
| License for a personal research dashboard | JSE's market-data policy treats live derivatives data and non-display use as separately governed. It states that a Non-Display User must enter a JSE Data Agreement and pay the applicable price-list fees; classification and unit count depend on the described use. The public JSE FAQ says its price list and licensed-product details are available in Market Data Connect to data customers; exact prices were not exposed on public pages. Ask JSE to classify this app's mix of chart display and strategy calculations, and confirm fees before using live data. Do not scrape OST or repurpose its screen data. |

The owner's undated OST Cost Structure screenshot and the current signed-in
Cost Structure page inspected on 30 November show cash, equity/warrants and CFD
rows but no Futures row. The separate public OST fees and futures pages, checked
30 November 2026, list index-futures brokerage at R12.50 per contract excluding
VAT; the futures page's examples apply that charge separately to open and close
legs. On 30 November the owner authorized R12.50 ex VAT as a **provisional**
model input, pending a repeat account-page review on Wednesday 2 December at
09:00 SAST. The public page does not prove the fee is enabled or will be debited
on this account. It also does not settle exchange-fee pass-through/bundling,
other fees, spread, financing or futures market-data charges. CFD values must
not be applied to futures.

### Exchange fee component

JSE Market Notice 371/2025 states that, effective 2 January 2026, equity index
futures trading fees are 0.100 basis points for on-screen trades and 0.137
basis points for reported trades. It says the clearing fee is included in the
fee charged by the JSE for derivative trading. This verifies an exchange-level
rate component only. The public OST page separately lists R12.50 per contract
plus VAT brokerage, with examples applying it to both legs. Neither public
figure establishes this account's fee application or exchange-fee
pass-through/bundling. The account schedule still has no Futures row, so the
full round-trip cost cannot be stored as account-verified.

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

The public OST futures page lists ALSI and ALMI, gives R10/point for ALSI and
R1/point for ALMI, lists R12.50 per contract plus VAT brokerage, and says
quarterly contracts expire on the third Thursday. It states that OST rolls
clients into the next contract on the morning of close-out and that margin
requirements change with SAFEX. These are public broker statements, not proof
of this account's enabled status, current margin or account-specific rollover
terms. The public unit values agree with the inspected account display. The
historical 2012 JSE fact sheet still conflicts on the ALMI on-screen minimum
movement (it says one index point equals R10); the 2010 JSE notice and OST's
R1-per-point figures support point value, but do not replace a current tick
specification. No production contract definition is created from these pages.

The JSE's public index-futures fact sheet is dated August 2012. It lists ALSI
as R10 per point and ALMI as R1 per point, with quarterly expiry conventions.
However, its ALMI minimum-movement row says one index point is R10, while the
JSE's 2010 ALMI notice says one index point is ZAR1. The source documents are
old and conflict on the ALMI tick value. They do not establish today's exact
expiry-specific contract identifiers, tick, margin, settlement or rollover
terms. No production or research contract definition has been created from
them.

The current public JSE Equity Derivatives overview describes quarterly
close-out at 12:00 on the third Thursday and daily variation margin. The public
Derivatives Rules PDF reviewed is dated 22 October 2021 and provides general
mark-to-market and variation-margin rules, not an ALMI-specific tick. The
current product overview corroborates general market mechanics but does not
repair the product-level contract-specification gap.

## Gate decision and next evidence

**M3 feature implementation is not cleared by this preflight.** The full
approved M3 scope and package map are absent. OST quote views are available,
but the account explicitly cannot trade Index Futures, feed classification and
history rights are unresolved, and no account-specific Futures cost schedule
is available. Keep all 14 IT packages open until acceptance mapping and
data/contract/cost terms are approved and evidenced.

To clear the external gates, obtain a current answer from OST/JSE covering:

1. whether the futures trading application has completed, which ALMI/ALSI
   maturities are enabled, and why the account currently receives the Index
   Futures trading-denied message;
2. confirmation that the published R12.50-per-contract-plus-VAT brokerage
   applies to this account; current broker margin, exchange/clearing charge
   pass-through or bundling, spread treatment,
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

- [Standard Bank OST futures](https://onlinesharetrading.standardbank.co.za/pages/OST/futures.html) — public brokerage, point values, quarterly expiry, rollover statement and changeable margin terms; not account-specific confirmation.
- [Standard Bank OST fees and costs](https://onlinesharetrading.standardbank.co.za/standimg/OST/fees-and-costs.html) — public index-futures brokerage of R12.50 per contract plus VAT and generic index-quote tariff; not proof of this account's fees or futures quote entitlement.
- [JSE Equity Derivatives](https://www.jse.co.za/trade/derivitive-market/equity-derivatives) — public market overview describes quarterly close-out at 12:00 on the third Thursday and daily variation margin; contract-level rules still need current confirmation.
- [JSE Derivatives Rules (22 October 2021)](https://www.jse.co.za/sites/default/files/media/documents/market-regulation/Derivatives%20Rules_0.pdf) — general mark-to-market and variation-margin framework; no ALMI-specific minimum tick specification was found.
- [JSE Market Notice 371/2025: 2026 Equity Derivatives fee changes](https://clientportal.jse.co.za/Content/JSENoticesandCircularsItems/JSE%20Market%20Notice%2037125%20EDM%20-%20Equity%20Derivatives%20Market%20Price%20Changes%20for%202026.pdf) — current exchange-level on-screen and reported index-futures rates; not a complete OST account schedule.
- [JSE Index Futures Contract Specifications (August 2012)](https://www.jse.co.za/sites/default/files/jse_document_manager/RW/Internal/Equity%20Index%20Futures/ContractSpecifications.pdf) — historical multiplier/expiry reference; not current validation.
- [JSE Market Notice F4384 (2010)](https://clientportal.jse.co.za/Content/JSENoticesandCircularsItems/NoteF4384.pdf) — historical ALMI notice with the conflicting tick-value statement.
- [JSE Market Data Policies v5.0](https://www.jse.co.za/sites/default/files/media/documents/jse-market-data-policies/JSE%20Market%20Data%20Policies%20v5.0.pdf) — derivative pricing, non-display use and data-agreement framework.
- [JSE Market Data Connect FAQ](https://www.jse.co.za/market-data/market-data-connect-portal-faq) — the portal exposes the price list and product licences to market-data customers; public answer pages do not state the applicable personal subscription cost. Market Data Sales Support: `mdsupport@jse.co.za`, `+27 11 520 7157`, weekdays 08:00–17:00 SAST.
- [JSE Equity Derivatives Data Records](https://www.jse.co.za/files/equity-derivatives-data-records) — product-category entry point; direct product and price details still require JSE confirmation.

## Resumption audit — 30 November 2026, 14:35 SAST

The Project B Space was searched again using the checklist title, M3/ALMI
acceptance terms, and the IT01–IT14 mapping. Its complete page listing contains
only the root `Projects A & B — JSE Autonomous Development` and
`Autonomous Coding Playbook — Projects A & B`; no separate
`Project B — Implementation and Readiness Checklist` page exists in the
accessible Space. The ChatGPT thread with that title contains only the request
to create the Page, not an approved checklist or a completed-page result.

The relevant ChatGPT histories were read again, including `Intraday Terminal
Planning`, `Locate Project B`, `Explain ALMI Top 40`, `Create Coding Playbook`,
`Create Readiness Checklist`, and `Cheapest Geared Instrument JSE`. They recover
the ALMI/ALSI workspace intent and four candidate hypotheses, but contain no
formal master-roadmap M3 acceptance criteria or mapping of IT01–IT14 to M3–M6.
The shared Playbook's B1–B6 acceptance table is still explicitly a planning
draft. It does not provide that missing M3 approval or map.

The current development history now includes downstream M4–M6 changes,
including a partial brokerage model, futures research checks, a paper worksheet,
and whole-contract quantity enforcement. These later features do not establish
M3 acceptance: the paper cost remains provisional and incomplete, account
activation and current tick/roll terms are unverified, live/delayed quote class
and licensed history rights remain unresolved, and the approved M3 criteria
remain absent. M6's 30 November checkpoint likewise leaves M3 foundation
acceptance open. The earlier statement that no M3 feature code was added refers
to the original M3 preflight; it must not be read as a description of all later
downstream commits.

Immediately before this checkpoint edit, the development worktree was clean at
`d8709bc` on `development`, 17 commits ahead of `origin/development`. The
operational worktree remained at `master@3127ba9`; this audit changed only
development checkpoint documents, not application code, the OST account, any
market-data package, or broker state. The owner expects futures
activation to be reviewable on 1 December. The authenticated account should be
checked read-only after activation; the separate Cost Structure review reminder
remains 2 December at 09:00 SAST. Until those checks and the missing approved
criteria are resolved, M3 acceptance remains OPEN and no M3 promotion is
authorized by this checkpoint.

### Scope search extension — 30 November 2026, 14:46 SAST

The complete attached M0 GO pack was checked against the M3 question. Section 4
only labels the broad M3–M6 phases; the approved Project B planning seed lists
IT01–IT14 without allocating them to M3 or defining M3 acceptance. A filename
and exact-text search across local Codex documents, Downloads, and attachment
folders found no additional Project B M3 specification. The searchable active
and archived ChatGPT/Codex histories and the accessible Projects A & B Space
were also exhausted for this scope. No Project B M3 acceptance artifact was
recovered in those sources; the planning-draft B1–B6 table remains unapproved
for this mapping.

### Data prerequisite inventory — 30 November 2026, 14:52 SAST

The M2 downstream gate was checked against available local artifacts. It
requires approved detailed requirements; ALMI/ALSI contract identities;
licensed data coverage and source clocks; spread/depth semantics; rollover;
and broker unit and fee evidence. A targeted read-only scan found no
ALMI/ALSI/futures-labelled datasets in either runtime tree or Downloads. The
121 downloaded CSV files contained no ALMI or ALSI symbol strings. The
operational ViewPoint collection manifest contained no such references and
was last modified on 20 November. This search does not exclude unlabelled
exports elsewhere and cannot establish licensing or reuse rights. The data
gate therefore remains OPEN. No operational database, process, feed, browser,
account, or broker state was accessed or changed. M3 remains PREFLIGHT
CHECKPOINTED; FORMAL FOUNDATION ACCEPTANCE OPEN, with no promotion.

### Public prerequisite-source review — 30 November 2026, 14:55 SAST

The public sources below refine the gate inventory without closing any
account-specific or license-dependent gate:

- The JSE August 2012 index-futures sheet identifies ALMI as the FTSE/JSE Top
  40 Mini future on J200 at R1 per point. Standard Bank's public futures page
  describes ALMI at R1 per point and ALSI at R10 per point. A prior read-only
  OST review on 30 November observed `ALMI DEC-26` and `ALSI DEC-26` listings.
  This documents product identity and the observed listing, not current terms
  or account trading authority.
- The official JSE documents conflict on ALMI's minimum on-screen movement:
  the August 2012 sheet says one point (R10), while its 2010 ALMI notice says
  one point equals R1. The old notice and later sheet also describe different
  expiry valuation timings. Treat exact tick, expiry clock and roll rule as
  unresolved until current contract reference/specification evidence is
  obtained; do not infer a current setting from these old sources.
- JSE's historical market-data page says Equity Derivatives historical tick
  data includes full-depth Level 2 order-book messages and is offered through
  CME DataMine. JSE's Market Data Policies describe an ad-hoc historical-data
  purchase process that requires the requested range and intended use, and
  constrain use under the applicable data agreement. Public non-live
  derivatives reports provide daily statistics/reference products, not the
  required licensed intraday depth/history. No applicable subscription,
  instrument/date coverage, sample, source timestamp basis or reuse rights
  were found in local artifacts. No data was purchased or subscribed to.
- Standard Bank's public fees page currently lists Index Futures brokerage at
  R12.50 per contract plus VAT. The user's accepted R12.50 ex-VAT input remains
  provisional pending the scheduled 2 December 09:00 SAST account Cost
  Structure review. The supplied account screenshot contains no Futures row;
  exchange-fee pass-through and total round-trip costs are unconfirmed.

Sources: [JSE 2012 index-futures specifications](https://www.jse.co.za/sites/default/files/jse_document_manager/RW/Internal/Equity%20Index%20Futures/ContractSpecifications.pdf), [JSE 2010 ALMI notice](https://clientportal.jse.co.za/Content/JSENoticesandCircularsItems/NoteF4384.pdf), [Standard Bank futures page](https://onlinesharetrading.standardbank.co.za/standimg/OST/futures.html), [Standard Bank fees page](https://onlinesharetrading.standardbank.co.za/standimg/OST/fees-and-costs.html), [JSE historical data page](https://www.jse.co.za/market-data/historical-market-data), and [JSE Market Data Policies](https://www.jse.co.za/sites/default/files/media/documents/jse-market-data-policies/JSE%20Market%20Data%20Policies%20v5.0.pdf).

No operational system, browser, OST account, subscription, or broker state
was changed during this public-source review. M3 foundation acceptance remains
OPEN.

## 2 December 2026, 09:00 SAST — scheduled account recheck

The existing Edge OST tab displayed a retained portfolio page, but opening the account Cost Structure link redirected its content to the OST login page. The session therefore could not be rechecked; no new login, account change, application or trade action was attempted. The user needs to sign in before the requested 2 December check can continue.

The 1 December authenticated account Cost Structure observation confirmed an Index Futures brokerage row of R12.50 per contract, R12.50 minimum, excluding VAT. That is evidence for the displayed brokerage component at that time, not a complete verified cost schedule or confirmation of current margin, spread, market-data charges or trading entitlement. Do not attribute those unobserved charges to the account or treat the whole model as verified.
