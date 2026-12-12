# OST Authenticated Retry Result - 12 December 2026

## Outcome

The owner reported that OST was signed in. I processed the existing collector
recovery path and attempted the native read through the dedicated Edge profile.
The existing profile still showed the Standard Bank authentication form, so no
portfolio data was accepted and no OST snapshot was written. The collector is
left open in its normal authentication wait so it can continue in that same
profile if the session becomes available.

This is an authentication-session mismatch, not a portfolio selector failure:
the current startup diagnostic records `AUTHENTICATION_FORM_VISIBLE` on
`securities.standardbank.co.za`.

## Recovery defect repaired

The audited recovery control previously accepted only `COLLECTOR_ERROR`, while
the recorded authentication-form startup failure used
`VIEWPOINT_PANEL_NOT_VERIFIED`. The supervisor also returned
`AUTHENTICATION_REQUIRED` before honoring a validated one-shot recovery
request. Both conditions prevented recovery after sign-in.

Commit `5270530f6f24e87e53bb6d0e3c5c388a4beef818` updates the dashboard control
and supervisor to allow recovery only for the exact, process-matched
`AUTHENTICATION_FORM_VISIBLE` diagnostic and `AUTHENTICATION_REQUIRED` state.
Other unverified panel failures remain ineligible. The automatic start count
and its limit are unchanged; the existing daily one-shot recovery cap remains
in force.

## Runtime evidence

- Dashboard: [http://127.0.0.1:5000/#view=portfolio](http://127.0.0.1:5000/#view=portfolio)
- Controlled restart returned `RESTARTED` at revision `5270530`; `/health` is
  `ok`, mode is `SHADOW`, `live_execution` is false, database is
  `localhost:5433/trading`, and one port-5000 listener is present.
- Existing collector recovery request was accepted at **11:27 SAST** and the
  existing `JSE ViewPoint Collector Supervisor` task processed it at **11:28
  SAST**.
- The collector is currently `AUTHENTICATION_REQUIRED`, stage `waiting for
  normal OST authentication`; heartbeat is `MISSING`. The current sanitized
  diagnostic is
  `runtime/local-swing-data/strategy-radar/viewpoint-startup-diagnostic.json`:
  process-matched `AUTHENTICATION_FORM_VISIBLE`, Standard Bank host, recorded
  at **11:28:34 SAST**.
- Daily counters: automatic starts **1**, failed recoveries **1**, pending
  requests **0**. The supervisor, morning-report and dashboard startup tasks
  are `Ready`.
- `runtime/portfolio/ost-snapshot.json` is absent. Last successful native OST
  capture: **none recorded**. No manual portfolio refresh was queued because
  the collector has not verified the authenticated ViewPoint panel.
- No screenshot was taken during this attempt; the current startup diagnostic,
  dashboard health response, listener count and task state are the runtime
  evidence. The earlier dashboard screenshot remains linked from the
  [integration result](P0_OST_PORTFOLIO_INTEGRATION_RESULT_2026-12-12.md) and
  is not evidence of a native portfolio read.

## Files changed

- `application/strategy_radar/viewpoint_supervisor.py`
- `static/js/viewpoint-collector-control.js`
- `test_viewpoint_supervisor.py`
- `test_viewpoint_recovery.py`
- `docs/email_report/P0_OST_AUTHENTICATED_RETRY_RESULT_2026-12-12.md`
- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`
- `docs/email_report/P0_OST_PORTFOLIO_INTEGRATION_RESULT_2026-12-12.md`

The recovery code change is committed. Documentation follow-through is local
to this operational checkout. Nothing was pushed. Rollback reference for the
recovery release: `rollback/pre-ost-auth-recovery-20261212` at
`57871c0c19d3b52b55e4ee227a432946209d00f0`.

## Tests

- Final ViewPoint supervisor and recovery suites: **48 passed, 0 failed**.
- JavaScript syntax check and `git diff --check`: passed.
- The first run exposed two gaps in the new auth-recovery test path; the
  process-matched recovery validator and expected authentication status were
  corrected before the final 48-test run.
- Native account extraction, dashboard financial rendering and morning-report
  value checks could not run because the current authenticated portfolio page
  was unavailable. The existing synthetic end-to-end integration coverage
  remains recorded in the integration result.

## Remaining limitation and next task

No native OST fields have been imported. The collector is waiting in the
existing dedicated Edge profile; it has not been restarted again and no other
browser profile or collector was used. The dashboard and morning report
therefore continue to report the Standard Bank portfolio unavailable instead
of treating it as empty.

**Single recommended next executable task:** let the existing collector-owned
Edge session reach `PANEL_VERIFIED` (if its visible window still shows the
normal sign-in form, complete the usual sign-in in that same window), then
request one bounded portfolio capture and verify that snapshot in both the
dashboard and morning-report preview.

See the [canonical recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md).
