# Project B M5 manual fill reconciliation result

**Date:** 8 December 2026
**Worktree:** isolated development checkout
**Scope:** owner-entered post-fill reconciliation and manual position
management; no broker or operational activation.

## Status

| Requirement | Result |
|---|---|
| Isolated implementation | Complete for the owner-entered post-fill workflow described here. |
| Synthetic verification | Complete, including persistence across browser refresh and partial/full exits. |
| Native broker verification | Not performed; no authenticated current-price or broker-fill source was used. |
| Operational activation | Not performed; no operational database, PB01 deployment or broker session was changed. |

## Implemented

The existing isolated Project B store persists owner-entered entry and closing
fills, risk scenarios and append-only advisory-stop updates. Records include
exact supported contract identity, direction, whole quantity, intended/actual
entry, timezone-aware execution time, optional broker reference,
hypothesis/signal references, intended stop/target, known actual costs and
owner notes. Stable position/fill identifiers and duplicate checks prevent
silent replacement. Owner-entered records remain explicitly
`NOT_INDEPENDENTLY_VERIFIED` and are separate from synthetic replay positions.

The existing risk calculator compares intended and actual fills using
explicitly supplied, unverified research assumptions. It reports slippage,
stop distance, modeled exposure, estimated margin, transaction-cost inputs
and remaining configured daily risk when the necessary terms are present.
It is not actual-account sizing. Known closing fills support remaining
quantity and gross realised-P&L estimates where a point value is available;
net P&L is withheld when actual costs are incomplete. Final positions produce
a journal summary.

Position cards display entry, direction, quantity/status, stop/target,
recorded risk and source. The latest retained close is labelled historical,
stale and non-live; its timestamp and stop/target distances do not establish a
current quote. Unrealised P&L is withheld. Advisory stop events do not amend
broker orders.

A read-only PB01 comparison helper matches by stable position ID or fallback
account/contract/direction/open-time identity and returns broker quantities,
prices, P&L, working orders and conflicts without importing or overwriting
values. It is not yet wired to `PortfolioSnapshotStore` or a native snapshot.
No duplicate suppression against actual PB01 positions is claimed.

## Verification

- **23 focused tests passed** across manual positions, the existing Project B
  API and research-risk calculation.
- **54/54 protected artifacts passed.**
- The fresh headless Edge journey verified synthetic signal reference,
  owner-entered fill, persistence after browser refresh, saved risk scenario,
  advisory stop, partial and full closing fills, and final journal.
- Unexpected console/page/request/HTTP errors: **0**. Two expected 404s were
  the initial absent synthetic position and an ALMI legacy-recovery selection
  with no eligible bars.
- Browser context, temporary server and temporary SQLite store were
  closed/removed.
- The retained futures-store SHA-256 was unchanged:
  `63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.
- Python compilation, JavaScript syntax and `git diff --check` passed.

## Changed files

- `project_b_manual_positions.py`
- `project_b_store.py`
- `project_b_research_risk.py`
- `project_b_paper.py`
- `templates/project_b_terminal.html`
- `static/js/project-b-terminal.js`
- `static/css/project-b-terminal.css`
- `test_project_b_manual_positions.py`
- `scripts/check_project_b_frozen_terminal.py`
- `docs/m5/M5_EXECUTION.md`
- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`
- This result report.

## Limitations and next action

No actual owner fill was entered. Native broker verification, current
authenticated prices, verified current contract specifications, complete
transaction costs and actual-account risk calculations remain unavailable.
The supported contract identities are limited to the exact development
registry; no Standard Bank terms are inferred. Formal M3/M4 acceptance remains
open because the original detailed criteria and IT01–IT14 allocation were not
recovered. PB01 native portfolio verification remains independently pending.
No broker order preparation, submission, amendment or cancellation is
supported or was invoked.

**Single next executable M5 task:** connect the read-only compatibility
helper to the development-side `PortfolioSnapshotStore` and display
matched/unmatched/conflicting positions and working orders using synthetic
snapshot fixtures only. Do not promote or modify the operational PB01 release.

See the [canonical recovery checkpoint](PROJECT_B_RECOVERY_CHECKPOINT.md)
and [M5 execution record](../../m5/M5_EXECUTION.md).
