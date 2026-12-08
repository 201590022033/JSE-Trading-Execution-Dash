# Project B M4 retained native futures replay — 8 December 2026

## Outcome

Completed a read-only provenance, data-quality and hypothesis replay using
owner-accepted retained ALSI/ALMI captures. No new download, login, broker
interaction, original-source edit, operational change or empirical performance
claim was made.

## Coverage and provenance

- The isolated SQLite store contains **130 captures**: 91 ALSI and 39 ALMI.
  Their 2,545 capture-row observations include repeated snapshots; 2,446
  capture rows are eligible under the regular-session and capture-completion
  rules.
- Deduplicated by contract and interval start, the store covers **309 ALSI
  intervals (304 eligible) across four sessions** and **85 ALMI intervals
  (81 eligible) across three sessions**. These are coverage counts, not a
  reconciled backtest input.
- All 130 captures reparsed with matching hash/identity, and each set of
  normalized rows matched the corrected raw parser exactly. **129 receipts**
  use `download_completed_at_utc`; one legacy ALSI receipt uses
  `recovered_into_audit_workspace_at`; none uses acquisition time. The
  acquisition fallback was separately exercised in-memory. Malformed
  download-completion and acquisition clocks failed closed rather than
  falling back.
- Across all 2,545 persisted source rows, both replay-eligibility and
  completion-state flags matched the corrected parser; zero rows were
  incomplete at capture.
- The persisted source-metadata JSON predates the cutoff/basis fields for all
  130 captures. Raw receipts retain the clocks, the API now exposes the
  recomputed cutoff and basis, and normalized rows still match. No migration
  or database write was performed.

## Data-quality findings

- Chronology, within-capture duplicate rejection, exact contract/expiry/source
  attribution and OHLC consistency passed for all captures.
- All volume fields parsed; no incomplete-at-capture bars were found.
  Volume unit semantics remain unverified. Five ALSI and four ALMI unique
  intervals contain a zero-volume source version.
- Across captures, **228 timestamps repeat**. The previously reported 154
  timestamps (104 ALSI, 50 ALMI) differ in serialized OHLCV text; decimal
  normalization identifies **87 distinct numeric revisions** (81 ALSI, six
  ALMI), with 67 formatting-only differences. All original rows remain
  retained; this replay did not select or overwrite a preferred revision.
- The pinned ALSI CSV has 154 rows, 153 eligible and one 18:40 SAST row
  excluded after the 17:30 session close; there are no same-session gaps.
  The pinned ALMI CSV has 13 rows, 11 eligible and two after-session rows
  excluded. It has four same-session gap boundaries, representing eight
  absent five-minute slots.
- The unique stored timeline has two ALSI gap boundaries/50 absent slots and
  33 ALMI boundaries/91 absent slots within session dates. Normal overnight,
  weekend and session-boundary intervals are not counted as gaps. Available
  evidence cannot distinguish sparse contract-specific trading from
  incomplete source exports, so no bars were imputed and discrepancies were
  not treated as proven source defects.

## Hypothesis and API checks

Frozen defaults and definitions were unchanged. On the pinned ALSI archive:

| Hypothesis | Evaluations | Available | Diagnostic signals / limitation |
|---|---:|---:|---|
| Opening-range breakout | 153 | 50 | 2 long signals |
| Impulse long | 153 | 122 | 25 long signals |
| Impulse short | 153 | 122 | 24 short signals |
| VWAP trend continuation | 153 | 0 | Source VWAP unavailable/unverified |

Pinned ALMI has 11 bars; all four hypotheses were unavailable due to incomplete
session prefix or impulse warm-up, with zero signals. The current API-selected
capture has 14 eligible bars per contract; all four hypotheses are unavailable
there due to prefix/warm-up, also with zero signals.

These are row-level diagnostic signals, not trades or fills. Hypothesis input
record IDs resolve to the displayed 5-minute bars, and no input event exceeds
its decision time. The API returned HTTP 200 for both current contract
selections; API and chart 5-minute timestamp/OHLCV payloads matched the
corrected parser. Original provider publication time is absent, so simulated
bar-close availability does not establish historical point-in-time
availability. No performance or profitability inference is warranted.

## Verification and preservation

- Focused suite: **50 passed** (`test_project_b_viewpoint_replay`,
  `test_project_b_collector_integration`, `test_viewpoint_export_coord`).
- Protected-artifact verification: **54 checked, zero failures**.
- Python compilation, JavaScript syntax and `git diff --check`: passed.
- Runtime futures-store SHA-256 remained
  `63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.
- No operational database, process, broker session, PB01 release, order path
  or retained source file was changed.

## Changed files

- `project_b_viewpoint_replay.py` — expose the selected cutoff and clock basis
  in the native replay API packet.
- `static/js/project-b-terminal.js` — show the selected eligibility clock
  beside the replay cutoff.
- `test_project_b_viewpoint_replay.py` — exercise acquisition/recovery
  fallback, malformed-clock rejection and API/chart/hypothesis row parity.
- `docs/m4/M4_EXECUTION.md` — record coverage, findings and next action.
- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md` — record the
  completed package and handoff.
- `docs/project_b/recovery/PROJECT_B_CAPTURE_CLOCK_ELIGIBILITY_RESULT_2026-12-08.md`
  — mark its next step complete.
- `docs/project_b/recovery/PROJECT_B_M4_RETAINED_REPLAY_RESULT_2026-12-08.md`
  — this result report.

## Limitations and next action

Capture snapshots overlap and include 87 distinct numeric revisions. The
original API selected one latest capture per contract, producing only 14 bars
per current selection. The subsequent read-only, revision-aware timeline now
selects 304 ALSI and 81 ALMI candles in latest-retained mode; see the [timeline
result](PROJECT_B_M4_REVISION_AWARE_TIMELINE_RESULT_2026-12-08.md).
Source-publication timestamps, the meaning of zero volume, and whether
within-session gaps indicate no trades or omitted source rows remain unknown.
The signal counts above are not an empirical backtest, and current contract
terms, full costs and fills are unverified.

**Next Project B executable action:** run the broader frozen-hypothesis replay
against the verified revision-aware timeline, preserving cutoff semantics and
limitations without tuning or profitability claims.
