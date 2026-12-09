# Project B M6 integrated release-candidate result

- **Date:** 9 December 2026
- **Candidate branch:** `project-b-m6-release-candidate-20261209`
- **Candidate worktree:** isolated `JSE-Trading-Execution-Dash-pb01-release`
- **Baseline:** `a242c24ed34e2691d238e09270cacf2ac0e763a9`
- **Release payload commit:** `15155c95cd2ab5983c00aa72da67e104805b48ec`

**Record scope:** this is the pre-activation candidate report. The later
owner-authorized operational transition is documented in the
[M6 operational activation result](PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md).

## Status

| Area | Result |
|---|---|
| Selective implementation | Complete in the isolated candidate. It is based on the verified operational baseline, not a merge of the development branch. |
| Integrated synthetic verification | Passed through the actual dashboard entry points with a fresh headless Edge context and private stores. |
| Full offline regression | **2,483 passed, five skipped**, 185.652 seconds, Python 3.12. |
| Protected artifacts | **54 checked, zero failures.** |
| Native broker verification | Not complete. No authenticated account or operational PB01 snapshot was read. |
| Operational activation | Not performed. No push, merge, service transition, database change, schedule/profile change, email send or broker action occurred. |
| Formal M3/M4 acceptance | Open; original detailed M3/M4 criteria and IT01–IT14 allocation were not recovered. No replacement gate was invented. |

The selective release payload is committed locally on the candidate branch.
This result/checkpoint identifier update is a separate documentation-only
follow-up commit; neither commit has been pushed or promoted.

## Candidate scope and verified behavior

The candidate preserves baseline `app.py` functionality and adds a direct
navigation link to the dedicated Project B terminal while retaining the legacy
paper-fills link. The existing PB01 `PortfolioSnapshotStore` remains the only
portfolio source. Project B snapshot reading is disabled by default; enabling
it requires `PROJECT_B_PORTFOLIO_SNAPSHOT_READ_ONLY_ENABLED=true`. An optional
`PROJECT_B_PORTFOLIO_SNAPSHOT_PATH` override must be absolute. No collector,
browser owner, portfolio database or broker information source was added.

The consolidated Playwright journey used the actual integrated `app.py` with
isolated SQLite, snapshot and report paths. It verified:

- Swing dashboard / market overview / Strategy Radar render, direct entry to
  Project B, return to swing, and re-entry without losing the journal.
- Instrument and hypothesis interaction, signal and rationale, entry
  conditions, worksheet, research-risk state, and all three replay modes.
- Retained ALSI/ALMI histories, 12 summary-only matrix rows, bounded detail,
  explicit unavailable replay states and no cross-instrument signal inputs.
- Synthetic owner-entered fills, review receipts, partial/full exits,
  reconciliation, protective-order display, local alerts and persistence
  after refresh and a fresh isolated application instance.
- No broker ticket, order route, external notification or non-loopback browser
  request.

Browser evidence: zero page errors, unexpected console errors, unexpected
HTTP errors, unexpected request failures or external requests. The harness
classified five fixture 404s, two `UNAVAILABLE` 503 responses from the
intentionally empty isolated swing-report summary, and 15 local
`ERR_ABORTED` requests during explicit full-page navigation/refresh. These
events remain disclosed in the harness output; none was hidden as success.
The browser context and server were closed and temporary synthetic stores
were removed.

## Retained data integrity

The consistent candidate SQLite copy passed `PRAGMA integrity_check`. Exact
ordered columns/rows match the development source for both tables:

| Table | Rows | Source and candidate logical SHA-256 |
|---|---:|---|
| `futures_source_bars` | 2,545 | `7df4c87560be0924c6a453bf365b98a172608853e905d034d61f067ee1160660` |
| `futures_source_captures` | 130 | `0bdde56e6f408e11a0fe9704a990b3a3423f605da5a1def6e620914095ea4326` |

The source file remains SHA-256
`63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.
The isolated SQLite backup file is
`49aa73f0a31680aab8383e1fbda7c002c0fd7845aa5fa7ee4698badba4dc2371`; its
different byte hash does not represent a row/content difference. The final
browser journey confirmed that candidate hash remained unchanged. The runtime
database is ignored by Git and is not included in the release commit; see the
[activation procedure](PROJECT_B_M6_INTEGRATED_RELEASE_PROCEDURE_2026-12-09.md).

## Verification record

- `python scripts/verify_protected_artifacts.py` — exit 0; 54 checked, zero
  failures.
- `python scripts/run_tests.py` — exit 0; 2,483 passed, five skipped in
  185.652 seconds. This was the final full offline suite after correcting one
  stale terminal-heading assertion. Expected failure-injection log messages
  were emitted; no tests failed.
- `python -m unittest test_project_b_manual_positions` — 27 passed.
- `python scripts/check_project_b_frozen_terminal.py` — exit 0; integrated
  headless Edge journey and application-restart persistence passed.
- Python compilation, `node --check static/js/project-b-terminal.js`, and
  staged `git diff --cached --check` passed.

## Native and operational limitations

The prior [PB01 operational report](../email_report/PB01_PORTFOLIO_INTEGRATION_RESULT_2026-12-08.md)
records that native portfolio retrieval is unverified and the operational
collector has not been activated for portfolio collection. This package did
not inspect or alter the operational snapshot, database, services, Edge
profile, scheduler or account. The application remains usable with portfolio
reading disabled; no native/live status is inferred from fixture data.

The existing 08:00 email schedule and PB01 implementation were not changed.
The PB01 report contains the prior synthetic **no-send** preview and records
that a missing portfolio section does not block report rendering. No email was
sent here. Verify schedule and no-send preview compatibility during any later
authorized activation.

Published exchange references, broker-specific terms, actual account margin
and complete all-in costs remain distinct. Research sizing stays assumption-
labelled; no statistically adequate prospective performance evidence exists.
Manual broker execution remains the only execution path.

## Complete changed-file inventory

The selective release payload contains these 51 tracked files:

**Shared application and dashboard**

- `app.py`
- `templates/dashboard.html`

**Project B implementation**

- `ingest_project_b_viewpoint_alsi.py`
- `intraday_data.py`
- `intraday_instruments.py`
- `project_b_costs.py`
- `project_b_external_replay.py`
- `project_b_futures_store.py`
- `project_b_historical_evaluation.py`
- `project_b_hypotheses.py`
- `project_b_manual_positions.py`
- `project_b_paper.py`
- `project_b_replay.py`
- `project_b_research_risk.py`
- `project_b_revision_timeline.py`
- `project_b_specs.py`
- `project_b_store.py`
- `project_b_viewpoint_replay.py`

**Project B user interface**

- `static/css/project-b-terminal.css`
- `static/js/project-b-terminal.js`
- `templates/project_b_terminal.html`

**Tests and integrated browser harness**

- `scripts/check_project_b_frozen_terminal.py`
- `test_project_b_costs.py`
- `test_project_b_external_replay.py`
- `test_project_b_historical_evaluation.py`
- `test_project_b_hypotheses.py`
- `test_project_b_manual_positions.py`
- `test_project_b_paper.py`
- `test_project_b_replay.py`
- `test_project_b_research_risk.py`
- `test_project_b_revision_timeline.py`
- `test_project_b_specs.py`
- `test_project_b_viewpoint_replay.py`
- `test_project_b_workflow_alerts.py`

**M4/M5/M6 execution and recovery records**

- `docs/m4/M4_EXECUTION.md`
- `docs/m5/M5_EXECUTION.md`
- `docs/m6/M6_ACCEPTANCE.md`
- `docs/m6/PROJECT_B_M6_INTEGRATED_RELEASE_PROCEDURE_2026-12-09.md`
- `docs/m6/PROJECT_B_M6_RELEASE_CANDIDATE_RESULT_2026-12-09.md`
- `docs/project_b/recovery/PROJECT_B_CAPTURE_CLOCK_ELIGIBILITY_RESULT_2026-12-08.md`
- `docs/project_b/recovery/PROJECT_B_CONTRACT_SPECIFICATIONS.md`
- `docs/project_b/recovery/PROJECT_B_M4_FROZEN_HYPOTHESIS_EVALUATION_2026-12-08.json.gz`
- `docs/project_b/recovery/PROJECT_B_M4_FROZEN_HYPOTHESIS_EVALUATION_2026-12-08.md`
- `docs/project_b/recovery/PROJECT_B_M4_MATRIX_M5_RISK_RESULT_2026-12-08.md`
- `docs/project_b/recovery/PROJECT_B_M4_RETAINED_REPLAY_RESULT_2026-12-08.md`
- `docs/project_b/recovery/PROJECT_B_M4_REVISION_AWARE_TIMELINE_RESULT_2026-12-08.md`
- `docs/project_b/recovery/PROJECT_B_M5_MANUAL_ASSISTANCE_COMPLETION_RESULT_2026-12-08.md`
- `docs/project_b/recovery/PROJECT_B_M5_MANUAL_FILL_RECONCILIATION_RESULT_2026-12-08.md`
- `docs/project_b/recovery/PROJECT_B_M5_PORTFOLIO_RECONCILIATION_RESULT_2026-12-08.md`
- `docs/project_b/recovery/PROJECT_B_MILESTONE_DISPOSITION.md`
- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`

The private runtime SQLite file is intentionally not among these tracked
files.

## Single next executable task

After separate owner authorization, perform the controlled operational
activation in the [M6 release procedure](PROJECT_B_M6_INTEGRATED_RELEASE_PROCEDURE_2026-12-09.md).
Keep native PB01 reading disabled unless the already authorized provider has
produced a validated snapshot. Do not start a competing broker session or
collector, submit/change/cancel an order, send an email, or promote without
that authorization.
