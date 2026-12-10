# ADR 0108 · Separate futures source interval from acquisition cadence

**Status:** Accepted for Project B implementation, 10 December 2026. A native
30-minute receipt and provider publication cadence remain unverified.

## Context

The owner observed that ALSI and ALMI candles appear in ViewPoint on a
30-minute publication cycle. Retained native CSV evidence is five-minute for
both contracts. Repeated five-minute acquisitions therefore cannot establish
that the provider publishes a new observation every five minutes, while the
owner's observation does not prove that five-minute historical exports are
unsupported or that a native 30-minute CSV has been captured.

The old scheduler could retry the same futures slot after 30 seconds. The
operational status retained three attempts for each contract about 46 seconds
apart. Those requests failed while selecting/clearing the chart, before any
download event. Separate historical captures also show repeated unchanged CSV
hashes during five-minute acquisition loops.

## Decision

- Keep native candle resolution and acquisition cadence as separate,
  per-contract settings. ALSI and ALMI allow native 5-minute and 30-minute
  requests. Each currently defaults to a native 30-minute export and a
  30-minute acquisition cycle, labelled as the owner's observation pending a
  native 30-minute receipt.
- Keep automatic futures work on the existing serialized collector. It
  requests ALSI before ALMI, allows one outstanding futures request, suppresses
  duplicate pending requests, and spaces bounded same-slot failures by at
  least five minutes. A successful, already-retained, or review-required slot
  does not trigger another download. Equity collection remains on its existing
  five-minute path.
- Record the export-action start, download-event time, file-completion time,
  raw-read time, full request clocks, and measured export/file-completion
  durations. Keep provider publication delay `UNVERIFIED` until source
  publication evidence supports a calculation.
- Preserve native five-minute rows as five-minute candles. Use complete
  five-minute rows to build an explicitly labelled 15/30-minute display;
  preserve incomplete windows. Native 30-minute rows remain native and are
  never split into fabricated smaller candles.
- Evaluate frozen Project B rules only on their existing native five-minute
  basis. A 30-minute display aggregated from five-minute rows keeps those
  five-minute evaluation semantics. Native 30-minute input is displayed
  natively, but the frozen rules are unavailable because their lookbacks and
  session-prefix thresholds are five-minute bar counts. A new compatible
  30-minute ruleset requires separately approved definitions; this change
  does not alter strategy parameters.
- Reuse the retained collector profile and existing supervisor. Only a
  visible password form on a Standard Bank/OST or ViewPoint host is classified
  as authentication-required. Other restore failures retain a sanitized
  stage/error classification. No competing collector or automatic login is
  introduced.

## Consequences and limits

The default request and display follow the 30-minute owner observation while
keeping verified historical five-minute evidence usable. Current publication
frequency, actual native 30-minute support, timestamp boundary semantics, and
provider delay remain unverified until a controlled native receipt is
validated through raw bytes, storage, API, and chart. The dashboard's
minute-level retained-store read is not a collection request. No strategy
profitability, execution readiness, live data, or broker action is implied.

The isolated focused suite passed 113 tests, and the integrated headless
terminal journey passed with the retained store unchanged. Operational
collector authentication and current equity freshness remain unverified.
