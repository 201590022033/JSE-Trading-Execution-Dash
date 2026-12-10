# ADR 0106 · Native ViewPoint futures candles use 30-minute intervals

**Status:** Accepted for isolated Project B implementation, 10 December 2026. Operational activation is tracked in the current M6 recovery result.

## Context

The futures collector had treated the existing five-minute implementation as
provider behavior: its request queue, chart selector, parser and normalized
store all required five-minute rows. The owner clarified that ALSI and ALMI
candles are published in ViewPoint at 30-minute intervals. The retained
operational store currently contains only five-minute captures, so it cannot
prove that a native 30-minute export has already been acquired.

## Decision

- New manual and automatic ALSI/ALMI export requests use a native 30-minute
interval. The collector selects and verifies the exact `30 Min` chart before
opening the table and exporting its CSV.
- Automatic futures scheduling advances on completed 30-minute source
intervals. Equity collection remains on its existing five-minute path.
- The raw CSV receipt and every normalized bar retain the source interval.
Existing five-minute captures remain immutable, readable historical evidence;
they are never relabelled as native 30-minute data.
- A 30-minute replay prefers eligible native 30-minute captures. Until one is
retained, eligible legacy five-minute observations may be aggregated for a
historical 30-minute display and the UI continues to identify their five-minute
source interval. Smaller display intervals cannot be reconstructed from native
30-minute observations.
- The native ALSI/ALMI terminal selects 30 minutes and disables 5/15-minute
choices. Other instruments and the equity collector retain their existing
interval choices.
- `Date` remains interpreted as the UTC interval start under the accepted CSV
operator convention. ViewPoint's published boundary convention and actual
publication delay have not been independently documented or verified.

## Consequences and limits

The download, parser, storage, replay and UI now share an explicit native
interval. Source integrity and acquisition clocks remain attached to each
capture. Historical rows remain historical; this decision does not establish a
live or delayed feed, execution readiness, contract terms or profitability.
No new login, manual export or recapture is required to complete the code path.

The isolated implementation passed 89 focused tests, the full offline suite
(2,557 passed, five skipped), and a fresh headless Edge Project B journey. The
browser journey checked that both native contracts select 30 minutes and
disable smaller intervals; its retained store contained five-minute evidence
only. No native 30-minute capture was available for live bar-to-chart
verification.
