# OST Authenticated Retry Result - 12 December 2026

## Outcome

The owner reported signing into OST and ViewPoint again. The bounded recovery
used the existing collector and dedicated Edge profile, but that profile still
showed the Standard Bank authentication form. The collector waited 30 minutes
for normal authentication and exited at **11:58:35 SAST** without verifying a
ViewPoint panel. No portfolio data was accepted and no OST snapshot was
written. A later process check found an Edge process that the supervisor could
not associate with the dedicated profile (`UNRELATED_EDGE_PRESENT`); the
reported sign-in is therefore not confirmed in the collector's session.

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
- Collector lifecycle is `EXITED` with `VIEWPOINT_PANEL_NOT_VERIFIED`; its last
  stage was `waiting for normal OST authentication` and broker authentication
  state was `AUTHENTICATION_REQUIRED`. It exited after its bounded wait at
  11:58:35 SAST. Heartbeat is `MISSING`. The current sanitized
  diagnostic is
  `runtime/local-swing-data/strategy-radar/viewpoint-startup-diagnostic.json`:
  process-matched `AUTHENTICATION_FORM_VISIBLE`, Standard Bank host, recorded
  at **11:28:34 SAST**.
- Daily counters: automatic starts **1**, failed recoveries **1**, pending
  requests **0**. The supervisor, morning-report and dashboard startup tasks
  are `Ready`.
- The latest Edge process classification is `UNRELATED_EDGE_PRESENT`; no second
  recovery was requested after the daily one-shot allowance was consumed.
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

No native OST fields have been imported. The collector is stopped after its
bounded authentication wait. The same-day recovery allowance is consumed, so I
did not bypass it or start a second collector. The dashboard and morning
report therefore continue to report the Standard Bank portfolio unavailable
instead of treating it as empty.

The enabled Windows supervisor trigger runs daily from **07:50 SAST**, every
five minutes for ten hours. Tomorrow, Sunday 13 December, its first run is
**07:50 SAST**. The collector waits up to 30 minutes for the authenticated
ViewPoint worksheet, so the owner should be available in the collector-owned
Edge window from 07:50 to approximately 08:20 if that window needs normal
sign-in. `PANEL_VERIFIED` is generated after the worksheet is visible; it is
not a status the owner sets. Another Edge profile does not establish that
state.

**Single recommended next executable task:** at tomorrow's 07:50 SAST
supervisor run, let the existing collector profile verify the authenticated
ViewPoint worksheet, then request one bounded portfolio capture and verify
that snapshot in the dashboard and morning-report preview.

See the [canonical recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md).

## Owner-reported session interruption - 12 December 2026

The owner reports that the OST/ViewPoint login is being displaced. The
supervisor event for the one recovery launch records an existing Edge process
classified as `UNRELATED_EDGE_PRESENT`; the collector then opened its own
dedicated-profile context. That context displayed the Standard Bank sign-in
form and exited after its 30-minute wait. This overlap could explain the
reported logout, although the available evidence cannot prove the cause.

No credentials were entered by the collector: its startup path checks whether
the normal password form is visible and waits for the owner; it contains no
username/password fill or submit step. At the latest check there were no
collector or supervisor worker processes, no heartbeat, and one open Edge
window which the profile probe could not identify as the dedicated profile.
The supervisor task remains enabled and its next daily start is 07:50 SAST on
13 December; it may open the dedicated context again. The daily attempt and
recovery counters are unchanged. No further launch was issued.

The owner subsequently reported that the OST/ViewPoint session was restored.
A read-only status check after that message still showed collector lifecycle
`EXITED`, broker authentication `AUTHENTICATION_REQUIRED`, profile probe
`UNRELATED_EDGE_PRESENT`, no heartbeat and no OST snapshot. The restored
session is therefore not yet verified in the collector profile. No new launch
was triggered; the existing schedule remains enabled.

The owner clarified that the authenticated OST and ViewPoint tabs will be in
the Edge `Matthew` profile. The collector currently launches the separate
`runtime/local-swing-data/strategy-radar/viewpoint-edge-profile`; it does not
share the Matthew tabs. No remote-debugging port was found in the running Edge
process, so a live Playwright attachment has not been verified. No profile
switch or browser restart was attempted.

**Current next task:** establish a safe handoff from the existing collector to
the authenticated Matthew profile before the 13 December 07:50 SAST start,
without opening a second OST login context; then verify `PANEL_VERIFIED` and
perform one bounded portfolio capture. The supervisor remains enabled because
it also owns equity, ALSI and ALMI collection.

## 13 December scheduled retry follow-through

The daily supervisor did start the existing collector at **07:50 SAST**. Its
dedicated profile again displayed the Standard Bank login form
(`AUTHENTICATION_FORM_VISIBLE` at 07:50:28 SAST), then the collector exited at
08:20:27 SAST without `PANEL_VERIFIED`. The current snapshot remains absent;
today's automatic attempt count is 1, failed-recovery count 0, and heartbeat
is missing. No further launch was issued.

The owner identifies the intended authenticated tabs as being in the Matthew
Profile. The current collector still uses the separate
`viewpoint-edge-profile`. A read-only process check found the active Edge
window is not that profile, no remote-debugging port is configured, and the
standard local Edge/Chrome profile metadata did not identify a profile named
Matthew. The exact accessible user-data directory for Matthew remains
unresolved. No browser was closed or restarted.

The subsequent [13 December result](P0_OST_PROFILE_HANDOFF_RESULT_2026-12-13.md)
and [canonical recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md)
record the attachment repair and remaining native check.
