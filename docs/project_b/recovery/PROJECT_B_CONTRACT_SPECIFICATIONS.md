# Futures contract and cost specification evidence

**Reviewed:** 4 December 2026.
**Disposition:** Research identities and some public reference terms are established. Current execution-critical account terms are not. Position sizing and order preparation remain disabled.

## 8 December 2026 — dated reference model

The isolated implementation now exposes dated public references for the two
retained historical identities, `ALSI-DEC26.EDM` and `ALSIMN-DEC26.EDM`.
These references are display-only and explicitly disable execution and
actual-account sizing:

| Term | ALSI reference | ALMI reference | Use and limitation |
|---|---:|---:|---|
| Public point value | R10/index point | R1/index point | OST public reference; current account/contract applicability is unverified. |
| Public margin display | R25,500/contract | R2,550/contract | Undated and subject to change; not an account margin value and not used for sizing. |
| Observed historical expiry | 17 Dec 2026 | 17 Dec 2026 | Exact retained DEC26 identity only; not a current/future listing claim. |
| Brokerage | R12.50/contract/side ex VAT | Same public schedule | Account tariff/effective date not confirmed. |
| Standard VAT on brokerage reference | 15% | Same general rate | Public reference calculation only; does not establish tax treatment of every charge. |
| Tick size/value | Unknown | Unknown | Historical references conflict; not defaulted. |
| Exchange, clearing, levies, spread, slippage | Unknown | Unknown | Current client rates and scenario assumptions remain incomplete. |

The public brokerage reference plus 15% VAT gives a **partial**
R28.75-per-contract round-trip brokerage subtotal. Exchange/clearing charges,
other levies, spread and slippage remain unknown, so the all-in estimate is
unavailable. The implementation retains the earlier provisional ex-VAT
worksheet schedule unchanged for compatibility; the dated public-reference
schedule is separate and does not make an actual-account calculation.

The exact-contract reference endpoint rejects unknown/future contract
identities rather than extrapolating DEC26 values. Public sources checked
8 December 2026 are linked in `project_b_specs.py`: Standard Bank OST Futures
and Fees and Costs, JSE Contract Specifications, the JSE 2026 price list and
SARS tax rates. The current JSE client price-list categories were found, but
an applicable ALSI/ALMI exchange or clearing client rate was not mapped.
See the linked [M5 completion result](PROJECT_B_M5_MANUAL_ASSISTANCE_COMPLETION_RESULT_2026-12-08.md)
for the verification scope.

| Item | Evidence found | Confidence and use |
| --- | --- | --- |
| ALSI identity | ViewPoint Security Search/chart previously showed `ALSI-DEC26.EDM`; the recovered CSV row matches its Table View. | Exact identity for this captured historical contract only. |
| ALSI displayed expiry | ViewPoint showed `17DEC26`; 17 December 2026 is the third Thursday of December. | Observed contract label; expiry convention independently consistent with JSE and OST public descriptions. |
| ALMI availability | Owner-assisted read-only ViewPoint inspection showed `ALSIMN-DEC26.EDM` on a five-minute chart in worksheet `ALMI` / widget `Chart_67`. The [JSE instrument reference guide](https://www.jse.co.za/content/Guidance%20Notes/ITaC%20Instrument%20Reference%20Data%20Quick%20Reference%20Guide.pdf) describes ALMI as a mini ALSI contract family. | Chart identity is observed. Exact expiry date, native CSV, account entitlement, quote delay and current contract terms remain unverified; do not enable ingestion or sizing from the chart code alone. |
| Underlying | JSE’s older index futures fact sheet identifies ALSI and ALMI as Top 40 index futures. The recovered values are raw index-level scale. | Adequate for source-unit labeling; not a current tradable contract record. |
| Multiplier / point value | Public OST product page lists ALSI R10 and ALMI R1 per index point. JSE’s August 2012 specification lists the same contract sizes. | Public reference only; not embedded as current verified Project B terms. |
| Tick size | JSE’s 2012 fact sheet lists ALMI contract size R1/point but says a one-point on-screen movement is R10; JSE’s 2010 ALMI notice says one point is R1. | Conflicting/old documents; current tick size was not verified. No actionable tick value. |
| Expiry and rollover | JSE public equity-derivatives page says quarterly close-out is noon on the third Thursday of Mar/Jun/Sep/Dec. OST public page says its clients roll on the close-out morning. | General schedule verified; account-specific roll behavior and current contract availability remain unverified. |
| Regular session | JSE Derivatives Directives list the equity-derivatives market open at 08:30 and close at 17:30. | Used only to exclude the 18:40 SAST CSV row from research bars; exceptional calendars still require session-aware logic. |
| Initial/maintenance margin | OST public page displays ALSI R25,500 / ALMI R2,550 and states margins change with SAFEX. The JSE EDM margin directory’s newest surfaced regular parameter file was `EDM IM Parameters 20261019.xlsx`; the live Dec 4 account value was not obtained. | Values not used. The public OST page has no reliable effective date; the JSE file is dated Oct 19 and was not parsed/confirmed for the selected contract. No current account-specific margin verified. |
| Brokerage | OST public page lists R12.50/contract plus VAT. | Public page reference only; account tariff and current fee schedule not verified. Not used in sizing. |
| Exchange/clearing fees | The linked JSE EDM price-list PDF is marked effective 1 Aug 2016 and therefore is not a current schedule. | Current charges, maker/taker applicability, clearing and other account costs remain unverified. No all-in cost calculation. |
| Data use rights | A native table export was accessible, but this does not establish redistribution, automated collection or commercial use rights. | Keep this artifact local and research-only until applicable ViewPoint/JSE permissions are confirmed. |
| Contract depth/liquidity | One recovered contract CSV includes a raw Volume column; its meaning is not verified. | No liquidity/execution conclusion from this export. |

## Primary references checked

- [JSE Equity Derivatives](https://www.jse.co.za/trade/derivitive-market/equity-derivatives) — quarterly close-out convention, variation margin and settlement overview.
- [JSE 2025 Derivatives Directives](https://www.jse.co.za/sites/default/files/media/documents/derivatives-directives/Derivatives%20Directives_8.pdf) — published equity-derivatives session times.
- [JSE Index Futures Contract Specifications (August 2012)](https://www.jse.co.za/sites/default/files/jse_document_manager/RW/Internal/Equity%20Index%20Futures/ContractSpecifications.pdf) — historical contract multipliers, quoted points and the ALMI tick inconsistency.
- [JSE Market Notice F4384 (2010)](https://clientportal.jse.co.za/Content/JSENoticesandCircularsItems/NoteF4384.pdf) — historical ALMI multiplier, one-point/R1 movement and expiry terms; not a current parameter sheet.
- [Standard Bank OST Futures](https://onlinesharetrading.standardbank.co.za/standimg/OST/futures.html) — public point values, illustrative margin/brokerage and rollover description; margin expressly subject to change.
- [JSE EDM Initial Margin Parameters](https://clientportal.jse.co.za/downloadable-files?RequestNode=%2FInitial+Margin+Parameter+Data%2FOfficial+Initial+Margin+Parameters%2FEDM) — parameter files are date-versioned; latest regular file surfaced during this review was dated 19 October 2026.
- [JSE Equity Derivatives Market Price List](https://www.jse.co.za/sites/default/files/jse_document_manager/RW/Internal/Can%20Do%20Futures%20and%20Options/EDMPriceList.pdf) — file states effective 1 August 2016; retained as historical context only.
- [JSE Equity Derivatives Market Data](https://www.jse.co.za/market-data/our-market-data-products/equity-derivatives-market-data) — distinguishes intraday and end-of-day/historical product categories; does not grant this account export or automated-use rights.

No manual margin estimates, fees, tick assumptions or multipliers were inserted into executable calculations. Until current exchange and account-specific terms are confirmed, the capture remains chart/research-only.
