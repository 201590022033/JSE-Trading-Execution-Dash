# Project B capture-clock eligibility correction — 8 December 2026

## Result

Replay eligibility now uses the original capture clocks, in order:
`download_completed_at_utc`, `acquired_at_utc`, then
`recovered_into_audit_workspace_at` for legacy receipts without an earlier
clock. Invalid or timezone-naive preferred clocks fail closed. Replay metadata
and persisted source metadata include the eligibility cutoff and clock basis.

A retained ALSI regression fixture is timestamped so its final five-minute bar
ends after download completion but before later audit recovery. The bar is now
excluded from replay and stored with `INCOMPLETE_AT_ACQUISITION`; earlier
recovery-time logic incorrectly admitted it. Legacy receipts preserve the
previous behavior with the fallback clock explicitly labelled. Prior
read-only analysis found no persisted rows currently affected by the narrower
cutoff.

## Changed files

- `project_b_viewpoint_replay.py` — clock precedence, validation, eligibility
  classification and provenance metadata.
- `project_b_futures_store.py` — persist cutoff and clock-basis metadata.
- `test_project_b_viewpoint_replay.py` — late-recovery regression, malformed
  clock rejection, storage assertion and explicit legacy-fallback assertion.

## Verification and runtime state

- `python -m unittest test_project_b_viewpoint_replay test_project_b_collector_integration test_viewpoint_export_coord -v` — **48 passed**.
- `python scripts/verify_protected_artifacts.py` — **54 checked, zero failures**.
- Python compilation and `git diff --check` — passed.
- Isolated futures database was not modified; current SHA-256:
  `63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.
- No operational process, authenticated browser, broker account or order
  operation was accessed or changed. No empirical performance claim was made.

## Limitations and next action

This correction bounds replay using capture completion time; it does not prove
provider publication time, live/delayed status, licensing, or trading
performance. PB01 native portfolio verification remains a separate pending
operational task.

**Next action when recorded:** run an isolated provenance and data-quality
replay over retained ALSI and ALMI captures using the corrected clocks; report
eligibility, gaps and revisions without scoring profitability or presenting
historical data as live.

**Completion:** this action was completed in the [M4 retained native futures
replay result](./PROJECT_B_M4_RETAINED_REPLAY_RESULT_2026-12-08.md), which
records coverage, revisions, hypothesis diagnostics, API parity, validation
and the current next task.
