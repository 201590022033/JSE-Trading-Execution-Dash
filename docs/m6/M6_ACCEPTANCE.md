# Project B M6 acceptance review

30 November 2026. M6 is active. Overall Project B acceptance remains pending.

| Area | Evidence | Status and remaining work |
|---|---|---|
| M3 foundation | OST previously displayed the DEC-26 contract and R1 per-point ALMI multiplier. | Open. The owner expects futures activation to be available for review on 1 December. Confirm account status, current expiry/tick terms and fees after activation. Formal M3 criteria were never recovered. |
| M4 research | Causal candidate signals and fail-closed per-contract costs are implemented. | Open. No licensed ALMI/ALSI intraday dataset or written intended-use terms are recorded, so no empirical backtest or holdout result exists. The JSE inquiry remains unsent at the owner's direction. |
| M5 assisted paper flow | Dashboard route, long/short P&L, provisional two-leg brokerage, local journal and configurable session loss alert are implemented. Isolated Edge verified saving/reopening, exclusion of a prior SAST day from the current-session calculation, and the alert persisting after reload. | Partial. Manual broker-fill reconciliation waits for account access and a genuine owner-entered fill. No order interface is present in this workflow. |
| M6 regression and integration | Full offline suite passed **2,345 tests with 5 skips**. Protected artifacts passed **54/54**. The dashboard Flask entrypoint returned the worksheet. Edge exercised the paper workflow and session alert. `node --check` and `git diff --check` passed. | Local software checks pass on 30 November. Operational deployment, activation-dependent review and final acceptance remain open. |

The paper risk alert uses a user-entered threshold and today's saved paper gross result less provisional brokerage. VAT, spread, slippage and exchange costs remain unknown, so the displayed amount is not a complete net result or an account risk measure. Paper records and the threshold are stored in browser local storage.

R12.50 per contract per side excluding VAT remains provisional pending the signed-in account Cost Structure review. The existing one-time OST review reminder is scheduled for Wednesday 2 December at 09:00 SAST. M5 workflow details are in `docs/m5/M5_EXECUTION.md`; the research and data gates are in `docs/m4/M4_EXECUTION.md`.
