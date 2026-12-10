# Project B native 30-minute futures interval — 10 December 2026

> **Reconciled:** the current interval, cadence, collector, and timeframe
> conclusions are recorded in
> [PROJECT_B_INTERVAL_CADENCE_RESULT_2026-12-10.md](PROJECT_B_INTERVAL_CADENCE_RESULT_2026-12-10.md)
> and ADR 0108. This earlier record remains as the 15:22–16:17 operational
> transition history; its original UI lock to 30m was superseded by the
> multi-timeframe correction. Five-minute and native 30-minute source claims
> must be read according to their evidence state in the newer result.

## Outcome

The owner was right: the development collector explicitly requested `5 Min`,
queued `interval_minutes: 5`, and rejected non-five-minute CSV rows. That was
an implementation assumption, not verified ViewPoint behavior. New ALSI and
ALMI downloads now use native 30-minute candles throughout the collector,
receipt, parser, store, replay timeline and terminal. Existing five-minute
evidence remains unchanged and keeps its original interval and source hash.

## Current data evidence

Read-only inspection of the operational `project_b_futures.sqlite3` store found
five-minute captures only for `ALSI-DEC26.EDM` and `ALSIMN-DEC26.EDM`; no
eligible native 30-minute capture exists yet. ALSI's latest retained capture is
from 8 December. ALMI's latest retained capture was acquired at
`2026-12-10T13:10:31Z`; its latest eligible source interval ended at
`2026-12-10T12:35:00Z`. Provider publication delay is unknown, so this is
historical research evidence, not a live observation.

The separate development browser fixture is older and was left read-only. Its
hash before and after the browser journey matched. The browser test verified
the 30-minute selector for ALSI and ALMI, disabled 5/15-minute choices, and
truthfully labelled the available replay as five-minute source data. This does
not establish a native 30-minute export or current market data.

## Changed files

- `application/strategy_radar/viewpoint_collector.py`
- `application/strategy_radar/viewpoint_supervisor.py`
- `application/strategy_radar/viewpoint_export_coord.py`
- `project_b_futures_store.py`
- `project_b_paper.py`
- `project_b_revision_timeline.py`
- `project_b_viewpoint_replay.py`
- `static/js/project-b-terminal.js`
- `scripts/check_project_b_frozen_terminal.py`
- `test_project_b_viewpoint_replay.py`
- `test_viewpoint_collector.py`
- `test_viewpoint_recovery.py`
- `docs/adr/0106-native-viewpoint-futures-interval.md`
- `docs/adr/0107-bounded-operator-maintenance-restart.md`
- `docs/m6/M6_ACCEPTANCE.md`
- `docs/m6/PROJECT_B_NATIVE_30M_INTERVAL_RESULT_2026-12-10.md`
- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`

## Verification

- Focused ViewPoint collector, recovery, replay and revision-timeline tests:
  **91 passed** after the final release-confirmation correction.
- Full offline suite after the final correction: **2,559 passed, five skipped**.
- Fresh headless Edge integrated terminal journey: passed; no page errors,
  unexpected HTTP errors, request failures or external requests; source-store
  hash unchanged.
- Python compilation, JavaScript syntax, and `git diff --check`: passed.
- Pre-maintenance operational `/health` read: `SHADOW`, `live_execution=false`, port 5000,
  database `localhost:5433/trading`, loaded dashboard revision
  `ca12be520e68e5b8ba7eef4e0e009cba52db5181`; collector lifecycle
  `PANEL_VERIFIED` with a fresh heartbeat. This was a pre-maintenance runtime
  observation; the later collector-exit state is recorded below.

## Maintenance guard found during controlled promotion

After the reviewed 30-minute candidate was pushed to operational master, the
established maintenance command returned `DAILY_ATTEMPT_LIMIT` before writing
a maintenance request or stopping the collector. A read-only recheck confirmed
that the same collector PID remained `PANEL_VERIFIED` with a fresh heartbeat,
and the dashboard still served its earlier loaded revision. No authenticated
browser or market feed was disconnected.

The guard incorrectly used the automatic two-start budget for a deliberate
maintenance transition. ADR 0107 now gives explicit maintenance its own
one-per-day counter and request identity. Automatic attempts are neither reset
nor incremented; existing process, heartbeat, cooldown, profile, queue and
graceful-release checks remain. A restart already in progress cannot be
launched twice. The follow-up focused suite passed **90 tests** and the full
offline suite passed **2,558 tests with five skipped**. Python compilation and
`git diff --check` also passed. The operational recheck is pending this
follow-up promotion.

The first retry then exposed a second handoff edge: the collector’s generic
setup path wrote the owner release marker but recorded `COLLECTOR_STOPPED_CLEANLY`;
after 120 seconds, the waiting command marked the request `RELEASE_TIMEOUT`.
The collector process exited with code 0, the authenticated Edge process was
not stopped, and the dashboard stayed on its prior loaded revision. The
supervisor remained fail-closed and did not spend another automatic attempt.
The correction accepts that release only when marker, state request ID,
original collector PID, verified ViewPoint startup state, serve stage, clean
exit, empty queue and current profile checks all agree. It does not grant a
second maintenance quota slot or relax the automatic cap. **91 focused tests
pass**; the full offline suite passed **2,559 tests with five skipped**.

## Final operational check - 10 December 2026, 16:17 SAST

The final candidate is pushed on the Project B development branch and
fast-forwarded to operational `master` at `7630fadca073c267a3ebed05fa4baaa2b0cb73c1`.
The guarded dashboard restart returned `RESTARTED`; `/health` now reports that
revision, `SHADOW`, `live_execution=false`, port 5000 and
`localhost:5433/trading`. The preflight passed before restart.

The scheduled supervisor accepted the exact outstanding maintenance request
once, but collector setup stopped at `MAINTENANCE_AUTHENTICATION_REQUIRED` while
restoring the ViewPoint session. The lifecycle is `EXITED` at `restore ViewPoint
session`; heartbeat is missing. No additional collector restart was attempted.
The automatic-start counter remains 2 and the one-per-day maintenance counter
remains 1. No browser process was forcibly stopped and no new login was
requested.

The 16:20 scheduled supervisor tick returned exit code 2 after the
authentication gate and made no new launch. `/health` still reports the
dashboard revision above, collector `EXITED`, and a missing heartbeat.

Read-only `30m` replay GETs on the running dashboard return the explicit
historical fallback for both contracts: ALSI has source interval 5 minutes,
14 eligible five-minute bars and 0 native 30-minute bars; ALMI has source
interval 5 minutes, 11 eligible five-minute bars and 0 native 30-minute bars.
Both packets display `30m` with `base_timeframe=5m`. The operational futures
store hash remains `926477da5cbbfdf931c01e65866f94e23fe1a5dc146cab2472d1f04a71ca8435`.
Thus the 30-minute selector and legacy aggregation are active, but no native
30-minute CSV receipt or end-to-end collector-to-chart proof exists yet.

## Limits and status

The native 30-minute collector, parser, store, replay and terminal changes are
implemented, fully tested and active in the dashboard. Historical five-minute
rows are clearly identified when used for display aggregation. The collector
is currently stopped at the normal authentication gate because its retained
Edge profile did not restore a verified ViewPoint chart. No additional login
was requested. Native 30-minute acquisition and the first operational receipt
remain pending; provider publication delay and exact timestamp-boundary
semantics remain unverified. Equity collection, manual-only broker submission,
M3/M4 gates and overall M6 remain unchanged/open.

**Single next executable task:** diagnose why the existing signed-in ViewPoint
session is not being recognized in the retained collector profile without
asking for another login; then resume one natural 30-minute ALSI/ALMI collection
and verify the receipt through store, API and chart.
