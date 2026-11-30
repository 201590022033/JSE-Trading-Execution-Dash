# Master-roadmap M2 — shared-interface compatibility

Status: **COMPATIBILITY REVIEW COMPLETE** at the provisional A/B/C planning
scope, 30 November 2026. This is the master-roadmap M2 from the M0 GO pack's
linear roadmap. It is not Strategy Radar M2, UIM2, or the older research M2.

## Verified interface inventory

| Concern | Existing interface | M2 finding and boundary |
|---|---|---|
| Shared intelligence evidence | `packages/jse_intelligence_core` 0.4.0: closed, versioned evidence, scope, release and execution-feedback records | Reuse exact schema versions, immutable evidence references, source identity and separately represented publication/acquisition/receipt/observation clocks. These records validate structure and lineage, not truth, source entitlement, approval or execution authority. |
| Daily market bars | `domain/contracts/market.py`: `SourcePolicy` and `CanonicalBar` | Useful neutral bar boundary with `instrument_id`, timeframe, interval/event/availability times and source lineage. Its source-grade vocabulary is not interchangeable with intraday or UI vocabularies. |
| Intraday bars | `intraday_data.py`: `SourcePolicy` and `IntradayBar`; Strategy Radar has its own normalized intraday store | Preserve session, decision-time and ingestion-time fields. Share only agreed identity/time fields through explicit adapters; do not coerce or discard clocks or use daily bars as synthetic intraday data. |
| Instrument/product mapping | `instrument_registry.py`, `intraday_instruments.py`, and `StrategyMapping`/`InstrumentPermission` in the core package | Keep underlying/research instrument, listing, source symbol, product type, execution instrument and exact contract identity distinct. The current intraday default registry has no ALMI or ALSI contract definition. Existing proxy and cash-equity definitions do not qualify those futures or grant data entitlement. |
| Event/evidence lifecycle | `market_intelligence/research_calendar.py`, `market_intelligence/schemas.py`, and core `EvidenceReference` | Calendar records version events through `event_key`/`event_id`, source confirmation/cancellation and observed warning states. The core package supplies evidence references and clocks, not a shared event aggregate. Project A needs a thin mapping that keeps revisions, source evidence and lifecycle states distinct. |
| Strategy/release | Core `StrategyRelease` and `application/strategy_releases` | The release schema can describe versioned strategies, but the current evaluator accepts a restricted daily Swing/cash-share subset. It is not an ALMI intraday evaluator or an approved execution capability. Keep strategy rules and scoring models separate by project. |
| Trade observation | Core `ExecutionFeedback` and `application/execution_feedback` | The journal can retain paper, manual-reported and broker-confirmed observations. An order intent is not a fill; feedback records do not authorize orders or deliver notifications. Partial/cumulative fill accounting is outside the contract. |
| Alerts and delivery | Strategy Radar `Alert`/`MonitorStore` and optional Windows desktop sender | Current delivery is a local strategy transition path. No general email/calendar outbox or trade-fulfilment delivery contract was found. Project C remains planning-only; daily research digest/calendar and future immediate fill notice must be separate notification kinds and delivery records. |

## Shared contract decisions

1. **Identity:** carry stable explicit IDs. Keep the economic underlying and
   research identity separate from listing, product, source mapping, and
   execution contract. A future ALMI/ALSI mapping must include independently
   verified contract identity, expiry/roll, multiplier, tick and source
   entitlement; unknown mappings stay unresolved.
2. **Time and provenance:** retain event/interval time, source publication
   precision and basis, acquisition, local receipt, observation and recording
   times as separate facts. Use the existing aware UTC/RFC3339 contracts for
   instants and `PublicationClock` for exact, date-only or unknown publication
   clocks. Never substitute a receipt time for publication or event time.
3. **Market observations:** keep `CanonicalBar`, `IntradayBar` and the
   Strategy Radar/UI bar types native to their consumers. If a later project
   exchanges them, use an explicit versioned adapter with round-trip tests and
   prove every additional session/decision/ingestion field is preserved.
4. **Strategies and products:** share provenance and version references, not
   ranking, signal or execution semantics. Daily swing and intraday ALMI
   hypotheses keep independent entry/exit, timeframe, cost, sizing and risk
   contracts. Manual ticket state, paper fills and broker-confirmed fills stay
   distinct.
5. **Events and notifications:** use immutable evidence references linked to
   explicit event IDs. Keep a research event, strategy alert, order, fill and
   notification as different records. Any future delivery layer needs an
   idempotent notification ID, event/feedback reference, notification kind,
   channel, creation/attempt/receipt times and explicit delivery state. This is
   a downstream requirement, not an implemented interface in M2.
6. **Failure and freshness:** preserve source-specific missing, stale,
   partial and unknown states through adapters. A shared display may normalize
   presentation labels only; it must not upgrade data grade or hide source
   coverage gaps.

## Downstream gates

- **Before Project B M3:** recover its detailed approved requirements and
  independently confirm ALMI/ALSI contract identities, licensed data coverage,
  source clocks, spread/depth semantics, rollover, and broker unit/fee evidence.
  The current code inventory does not establish these.
- **OST access check (30 November 2026):** the existing signed-in OST page was
  inspected read-only. The first observation showed Quick Find set to shares
  and a delayed All Share chart; no futures quote was retrieved. The current
  portal page now shows Quick Find set to Index Futures and **Futures
  Application Received**. It says the selected account can take up to two
  business days to be enabled and that a client-agreement copy will be emailed.
  This verifies an application was submitted, not that futures trading or
  futures market-data entitlement is active.
- The owner-provided screenshot identifies the in-platform cost path as
  **My account → Cash → Cost Structure**, for the instrument cost schedules.
  It supplies a partial account-specific snapshot for cash, equity/warrants,
  and CFDs; a transcription is in the local task evidence file
  `C:\Users\Deon\Documents\Codex\2026-11-29\p\work\m2\OST_COST_STRUCTURE_EVIDENCE.md`.
  Its capture date/time is not visible, and no Futures row appears, so current
  ALSI/ALMI costs remain unverified. The menu action failed, and a refreshed
  computer-use screenshot showed the Codex window while its metadata identified
  Edge; navigation stopped rather than risk acting on a mismatched window. The
  public [fees page](https://onlinesharetrading.standardbank.co.za/standimg/OST/fees-and-costs.html)
  only describes free 15-minute delayed prices and per-quote live index pricing
  without clearly stating whether these cover futures contracts. Neither source
  yet documents futures depth, OHLCV export, streaming/API access, or historical
  coverage. Do not use the futures page's example margin figures: it says
  margins can change, and OST displayed an index/currency-futures margin-change
  notice dated 30 November.
- Standard Bank's [futures page](https://onlinesharetrading.standardbank.co.za/standimg/OST/futures.html)
  lists ALSI and ALMI, describes the existing-customer free futures-account
  registration path, and directs clients to **Find or Trade → Index futures**.
  This documents the product and account path, not a licensed research feed.
  No live quote, order, or account setting was changed. If the application is
  not enabled after the stated period or the data terms remain unclear, OST
  lists **0860 121 161** for index-futures enquiries from 08:30 to 17:30;
  confirm quote delay/cost, depth, export/API rights, historical coverage,
  current contract specifications, and rollover before treating OST as Project
  B's research source.
- **Before Project A M7:** recover the full approved A specification and exact
  workspace layouts. Its event aggregate and lifecycle mapping remain a
  consumer-level design decision.
- **Before Project C implementation:** obtain recipient, delivery time/timezone,
  calendar destination, alert selection, retention, retries, duplicate handling
  and delivery-acknowledgement requirements. Automated trading remains a
  separately authorized prerequisite for the immediate trade-fulfilment notice.
- **Operational promotion:** the unidentified 27 November manual research
  sign-off and missing verified morning five-minute ViewPoint import remain
  open. This isolated M2 review does not close either gate.

M2 verifies the shared boundaries at the available planning scope. It does not
claim end-to-end compatibility between unbuilt Project A/B/C features, live
market-data entitlement, source truth, email/calendar delivery, or trading
readiness.
