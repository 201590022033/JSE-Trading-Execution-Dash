# P0 OST Portfolio Integration Result - 12 December 2026

## 17 December continuation

The OST reader optionally accepts `ost_label_sha256` in the private local
portfolio target configuration when the verified broker display label differs
from the configured portfolio alias. The lowercase SHA-256 is calculated over
the exact configured `number.alias`, a newline, and the exact trimmed broker
display label, encoded as UTF-8. Configure it only after independently
verifying both identities; keep the target and pin private. Without a pin,
the existing exact account and alias verification is unchanged. An invalid pin
is rejected, and an unmatched account is not published.

The collector path and account restoration were exercised with synthetic
browser data. Native account verification remains a separate requirement; no
real pin or broker identity is configured by these changes. Futures replay
tests now use temporary synthetic captures, while native-only checks remain
separate and skip when the private capture pair is absent.

**Latest native retry status:** see [the authenticated retry result](P0_OST_AUTHENTICATED_RETRY_RESULT_2026-12-12.md). It supersedes the earlier runtime-only statement below: the owner reported OST signed in, but the existing collector profile still displayed the authentication form, so the native snapshot remains unavailable.

## Result

The offline integration is implemented from the recorded OST Portfolio route
through the existing serialized Playwright collector, atomic source-specific
snapshot, Portfolio & Demo dashboard, manual refresh request, scheduled
refresh, and morning email report. The native portfolio import is **not yet
verified**: the existing Edge profile is at an authentication form, so there
is no live session available for a read-only capture. No new browser profile,
collector, login, or broker action was started.

## Files changed

- `application/strategy_radar/ost_portfolio.py`
- `application/strategy_radar/viewpoint_collector.py`
- `application/strategy_radar/viewpoint_portfolio_requests.py`
- `application/portfolio_snapshot.py`
- `connected_accounts.py`
- `connected_portfolio_api.py`
- `static/js/accounts.js`
- `templates/dashboard.html`
- `application/daily_report/sources.py`
- `application/daily_report/portfolio_contract.py`
- `application/daily_report/email_layout.py`
- `test_ost_portfolio_replay.py`
- `test_portfolio_snapshot.py`
- `test_portfolio_refresh.py`
- `test_portfolio_browser.py`
- `test_viewpoint_collector.py`
- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`
- `docs/email_report/P0_OST_PORTFOLIO_IMPLEMENTATION_2026-12-11.md`
- `docs/email_report/P0_OST_PORTFOLIO_INTEGRATION_RESULT_2026-12-12.md`

The disconnected legacy `ost_browser.py` sidecar was not used or changed. The
production path submits portfolio work only to the existing serialized
ViewPoint collector and its dedicated Edge profile.

## Defects repaired

- The portfolio request queue now dispatches to the standalone OST reader in
  the existing collector context. It does not invoke a second browser owner.
- Navigation follows the recorded same-origin nested `My account > Portfolio`
  link. It requires the selected account label to match the configured
  `FUT-JACKSON` portfolio before extracting financial values.
- The reader extracts only the observed OST labels and maps the available
  summary and position fields. It hashes the numeric account identifier,
  redacts it from results, rejects duplicate or unknown position layouts, and
  leaves working orders unavailable because they are not displayed on the
  verified page.
- The original worksheet is restored after success and failure. A failed
  restore prevents publication.
- OST uses `runtime/portfolio/ost-snapshot.json`, separate from the ViewPoint
  `snapshot.json`. Atomic writes reject an unverified target or rows assigned
  to a different account. Failed reads retain the last same-account snapshot
  as stale; they never become an empty portfolio.
- Dashboard and email now read the same OST snapshot. The dashboard labels the
  source, last successful update, broker valuation time, freshness, account
  fields, positions, unavailable orders, and collection errors. Manual refresh
  enqueues a bounded collector request and waits for its receipt. The existing
  five-minute and morning/close scheduler uses the same queue and store.
- IG Demo, Standard Bank OST, and the strategy simulator remain separated.
  No order submission path was added.

## Verification

- **215 focused tests passed**, including recorded nested navigation, exact
  target selection, extraction of the observed portfolio/position fields,
  wrong-account rejection, position/order classification, cross-source
  isolation, atomic persistence and re-read, failed-read staleness, dashboard
  rendering, manual click-to-queue-to-existing-collector-to-dashboard flow,
  scheduled refresh, morning report output, and existing ViewPoint collector,
  equity roster, and futures regression suites.
- Python compilation, `node --check static/js/accounts.js`, and
  `git diff --check` passed.
- A supplemental run including `test_project_b_viewpoint_replay` was blocked
  by absent retained 4 December CSV/receipt files under the ignored
  `runtime/project-b-audit` path. Its Project B matrix endpoint returned HTTP
  503 with that unavailable source data. These old native fixtures were not
  regenerated or altered. The final 215-test run omitted that
  source-dependent module; collector, scheduler, and futures unit regressions
  in the focused run passed.
- No screenshot was generated in this run. The synthetic Edge end-to-end
  output and the recorded HTTP request/receipt sequence are the fresh browser
  evidence. The 11 December `portfolio-workspace.png` is historical UI
  evidence and is not proof of this revision or a native OST import.

## Runtime status and evidence

- Dashboard: [http://127.0.0.1:5000/#view=portfolio](http://127.0.0.1:5000/#view=portfolio)
- The operational restart script returned `RESTARTED` for application commit
  `076e6c12b412534a438effddc7fe3bb38b4982f0`. At 11:01 SAST, `/health`
  returned `ok`, mode `SHADOW`,
  `live_execution=false`, database `localhost:5433/trading`, and exactly one
  listener on port 5000. The dashboard route returned HTTP 200.
- A read-only headless Edge check loaded the actual `/` dashboard, selected
  Portfolio & Demo, and found no page errors. It showed Standard Bank as
  unavailable because there is no saved OST capture. The screenshot is
  [dashboard-after-deploy.png](../../runtime/project-b-audit/p0-ost-portfolio-2026-12-12/dashboard-after-deploy.png).
- `scripts/restart_dashboard.ps1 -WhatIf` passed its identity, database,
  active-work, and graceful-restart preflight before and after the integration
  commit; the final preflight loaded `COMMIT_SHA=076e6c1`. Rollback tag
  `rollback/pre-p0-ost-portfolio-20261211` points to `eaac941`.
- The `JSE ViewPoint Collector Supervisor` scheduled task was Ready. The
  collector was `EXITED` with `VIEWPOINT_PANEL_NOT_VERIFIED`, classified as
  `AUTHENTICATION_FORM_VISIBLE`; broker state was
  `AUTHENTICATION_REQUIRED`, heartbeat `MISSING`, and no request was pending.
  The existing `viewpoint-edge-profile` directory is present. Daily automatic
  starts were 1, failed recovery attempts 0. No retry was triggered because
  the existing profile was already positively observed at an authentication
  form; another launch would not make a native capture possible without a
  repeated login.
- The configured OST target exists. `runtime/portfolio/ost-snapshot.json`
  does not exist. The last successful native OST portfolio capture is **none
  recorded**. The 12 December 09:54 SAST native acceptance receipt is
  `runtime/project-b-audit/p0-ost-portfolio-2026-12-11/native-acceptance.json`
  and records `WAITING_FOR_VERIFIED_COLLECTOR`; it did not start a broker
  browser or write an account snapshot.

## Remaining limitations

- No authenticated OST page was available for native extraction or import.
  All new parser and dashboard integration evidence is synthetic-fixture
  evidence, not current account data.
- Working orders are not exposed on the observed Portfolio page and are
  reported as unavailable. The captured page does not separately label
  realized P&L, unrealized P&L, account balance/equity, or available margin;
  those fields remain unavailable instead of being inferred from unrelated
  OST labels.
- The collector supervisor's schedule and attempt limit remain intact, but
  the broker session must be authenticated in its existing dedicated Edge
  profile before native collection can resume.

**Single recommended next executable task:** once the existing dedicated Edge
profile has an authenticated OST session, request one bounded dashboard
capture and verify that same native snapshot in the dashboard and morning
email.
