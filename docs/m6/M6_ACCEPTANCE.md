# Project B M6 acceptance review

**Current owner directive (5 December 2026):** [Issue #1](https://github.com/201590022033/JSE-Trading-Execution-Dash/issues/1) supersedes any historical dependency below that blocks implementation on another owner login, CSV, or separate written export gate. The retained native futures data is accepted for development. Live operation and broker terms still need truthful runtime status; no order submission is authorized.

30 November 2026. M6 is active. Overall Project B acceptance remains pending.

| Area | Evidence | Status and remaining work |
|---|---|---|
| M3 foundation | OST previously displayed the DEC-26 contract and R1 per-point ALMI multiplier. | Open. The owner expects futures activation to be available for review on 1 December. Confirm account status, current expiry/tick terms and fees after activation. Formal M3 criteria were never recovered. |
| M4 research | Causal candidate signals and fail-closed per-contract costs are implemented. | Open. No licensed ALMI/ALSI intraday dataset or written intended-use terms are recorded, so no empirical backtest or holdout result exists. The JSE inquiry remains unsent at the owner's direction. |
| M5 assisted paper flow | Dashboard route, long/short P&L, provisional two-leg brokerage, local journal and configurable session loss alert are implemented. Isolated Edge verified saving/reopening, exclusion of a prior SAST day from the current-session calculation, and the alert persisting after reload. | Partial. Manual broker-fill reconciliation waits for account access and a genuine owner-entered fill. No order interface is present in this workflow. |
| M6 regression and integration | Full offline suite passed **2,345 tests with 5 skips**. Protected artifacts passed **54/54**. The dashboard Flask entrypoint returned the worksheet. Edge exercised the paper workflow and session alert. `node --check` and `git diff --check` passed. | Local software checks pass on 30 November. Operational deployment, activation-dependent review and final acceptance remain open. |

The paper risk alert uses a user-entered threshold and today's saved paper gross result less provisional brokerage. VAT, spread, slippage and exchange costs remain unknown, so the displayed amount is not a complete net result or an account risk measure. Paper records and the threshold are stored in browser local storage.

R12.50 per contract per side excluding VAT remains provisional pending the signed-in account Cost Structure review. The existing one-time OST review reminder is scheduled for Wednesday 2 December at 09:00 SAST. M5 workflow details are in `docs/m5/M5_EXECUTION.md`; the research and data gates are in `docs/m4/M4_EXECUTION.md`.

## Functional recovery continuation — 3 December 2026

M6 remains active for local integration review; overall Project B acceptance
remains pending. In the isolated development worktree a distinct
/project-b synthetic-replay terminal was added and visually exercised in
Edge. The tested journey covers fixture selection, 5m/15m/30m candles,
indicators, crosshair and drawings, existing causal hypothesis evaluation,
exact-time ALSI confirmation, fail-closed contract sizing, a synthetic
trailing-stop/target lifecycle, local simulated reporting, and return to the
swing workspace. This is UI and synthetic-fixture evidence only; it is not
live or historical ALMI/ALSI data, a futures data integration, empirical
backtesting, broker execution or M3 acceptance.

The focused Project B suite passed 22 tests; the full offline suite passed
2,351 tests with five skips; protected artifacts passed 54/54. The reproducible
journey and screenshots are recorded under runtime/project-b-audit/; the
canonical functional recovery checkpoint is
docs/project_b/PROJECT_B_FUNCTIONAL_RECOVERY.md.

The development-only changes are uncommitted and were not promoted. M3 formal
foundation acceptance and current account/data/contract/cost evidence remain
open; M4 empirical research remains gated; M5 remains partial pending genuine
manual fill reconciliation. No order was sent.
