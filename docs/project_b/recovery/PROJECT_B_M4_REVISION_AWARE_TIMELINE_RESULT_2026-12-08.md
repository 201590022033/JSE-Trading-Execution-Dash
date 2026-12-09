# Project B M4 revision-aware retained timeline — 8 December 2026

## Outcome

Implemented a deterministic, read-only projection over retained ALSI/ALMI
captures. It keeps the original capture rows and receipts unchanged, selects
one completed version per source/instrument/exact-contract/candle, retains
version provenance, and reports unresolved equal-clock conflicts instead of
choosing a winner. No operational or isolated futures database was modified.

## Replay semantics

- `LATEST_RETAINED` selects the latest retained version per candle using the
  receipt clock hierarchy: download completion, acquisition, then labelled
  audit recovery. Its cutoff is the latest retained clock frontier, not a
  point-in-time market-data claim.
- `ACQUISITION_AS_OF` requires `decision_cutoff_utc`, permits only download or
  acquisition clocks, and selects only completed candles whose effective
  capture clock is no later than that decision cutoff.
- `LEGACY_RECOVERY_AS_OF` requires the same explicit cutoff but includes only
  labelled audit-recovery-clock observations. That clock is not evidence that
  a broker published the observation at that time.
- Malformed preferred clocks fail closed. Identical numeric OHLCV versions are
  deduplicated while every distinct capture hash remains in provenance.
  Distinct versions with indistinguishable effective clocks are marked
  ambiguous and excluded from the selected series.
- The replay API accepts `replay_mode` and `decision_cutoff_utc`. The terminal
  requests `LATEST_RETAINED` by default; a page query can select another mode.
  The chart and frozen hypothesis evaluator receive the same selected 5-minute
  series. The new `capture_clock` availability basis distinguishes local
  capture availability from provider publication time.

## Retained ALSI/ALMI replay

Every stored capture was re-read through the read-only store API, hash/identity
validated, reparsed and reconciled with its normalized rows.

| Contract | Captures | Source rows | Latest retained | Acquisition-as-of at 2026-12-08 12:16 UTC | Legacy-recovery-only |
|---|---:|---:|---:|---:|---:|
| ALSI-DEC26.EDM | 91 | 1,835 | 304 | 151 | 153 |
| ALSIMN-DEC26.EDM | 39 | 710 | 81 | 81 | 0 |

Across both contracts, 130 captures and 2,545 rows were revalidated; 2,446
capture-row observations pass the completed-bar/session eligibility rules.
The latest retained selection contains 385 unique candles. No equal-clock
conflict remains unresolved in the latest selection. As-of modes do not mix
legacy recovery with acquisition-clock observations.

### Revision-count reconciliation

The earlier retained replay report counted 154 repeated timestamps as having
different serialized OHLCV text (104 ALSI, 50 ALMI). Numeric Decimal
normalization shows that 67 of those differences are formatting-only (23
ALSI, 44 ALMI). The actual distinct numeric OHLCV revisions are 87: 81 ALSI
and six ALMI. The 87 numeric revisions remain represented in the timeline;
no source row was rewritten. The canonical checkpoint and earlier result
report now distinguish these counts.

### Selection examples

- ALSI candle opening `2026-12-07T07:00:00Z`: immediately before the later
  capture clock `2026-12-07T07:26:51.694341Z`, the selected close was
  `101905.00`; at that clock the later version selected close `101779.00`.
- ALMI candle opening `2026-12-07T07:20:00Z`: immediately before
  `2026-12-07T07:45:35.644983Z`, the selected close was `101940`; at that
  clock the later version selected close `101950`.

The timeline retains the source-version hash, capture hash, all relevant
receipt clocks, effective clock and basis, selected revision, revision count,
and provenance references. Both native API selections returned HTTP 200:
304 ALSI bars and 81 ALMI bars in latest mode. The hypothesis input IDs resolve
to the chart's 5-minute bars. ALSI's API impulse-long evaluation was available
with no signal; ALMI was unavailable due to `IMPULSE_WINDOW_HAS_GAP`. These
are software/replay diagnostics, not trade, fill or performance results.
The legacy-only mode has no retained ALMI observations and returns an explicit
no-eligible-data response rather than silently switching modes.

## Verification and integrity

- Focused regression tests: **68 passed** across
  `test_project_b_revision_timeline`, `test_project_b_viewpoint_replay`,
  `test_project_b_paper`, `test_project_b_collector_integration` and
  `test_viewpoint_export_coord`.
- Protected artifacts: **54 checked, zero failures**.
- Python compilation, JavaScript syntax and `git diff --check`: passed.
- Runtime futures-store SHA-256 before and after the retained-data exercise:
  `63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.
- No source file, futures database, hypothesis definition, operational
  database, PB01 release, broker session or order path was changed.

## Changed files

- `project_b_revision_timeline.py` — read-only timeline selection, provenance,
  ambiguity reporting and chart/hypothesis packet construction.
- `project_b_futures_store.py` — read-only retrieval of all captures for one
  exact instrument/contract.
- `project_b_paper.py` — opt-in replay-mode and decision-cutoff API parameters.
- `intraday_data.py` — explicit `capture_clock` availability semantics.
- `static/js/project-b-terminal.js` — timeline-mode display and metadata.
- `test_project_b_revision_timeline.py` — selection, clocks, ambiguity,
  deduplication, cutoff, read-only storage and API parity regressions.
- `docs/m4/M4_EXECUTION.md`, the canonical recovery checkpoint and the
  retained replay result report — package evidence and corrected revision
  counts.

## Limitations and next action

Provider publication time and live-versus-delayed status remain unknown.
Legacy recovery clocks support only a separately labelled recovery view.
Within-session gaps, zero-volume meaning, licensing, contract terms, complete
costs and real fills remain unresolved. The 385 retained candles are not
sufficient evidence of a trading edge; no parameters or protected hypotheses
were changed, and no broad performance replay was claimed.

PB01 native portfolio verification remains an independent pending operational
item and did not block this work.

**Next Project B executable task:** run the broader frozen-hypothesis replay
against the verified revision-aware timeline, recording acquisition cutoffs,
excluded/ambiguous intervals and limitations without tuning or profitability
claims.
