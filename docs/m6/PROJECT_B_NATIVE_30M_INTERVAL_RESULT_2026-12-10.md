# Project B native 30-minute futures interval — 10 December 2026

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
- Full offline suite before that last correction: **2,558 passed, five skipped**; rerun pending.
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
pass**; the full suite is pending for this final correction.

## Limits and status

Implementation and synthetic/browser verification are complete in the
isolated development worktree. At this checkpoint operational files are at the
follow-up candidate, but the running dashboard still reports revision
`ca12be520e68e5b8ba7eef4e0e009cba52db5181` and the collector is exited. Native
30-minute acquisition and its first end-to-end operational receipt remain
pending. The UTC `Date` start-time
interpretation follows the accepted operator convention; provider boundary and
publication-delay semantics remain unverified. Equity collection, manual-only
broker submission and the operational authenticated session are preserved.
M3/M4 gates and overall M6 remain open.

**Single next executable task:** promote the maintenance-guard correction with
the native 30-minute collector change, run the existing graceful maintenance
and dashboard restart controls once, then verify a naturally scheduled
30-minute ALSI/ALMI receipt through store, API and chart without asking for
another login, export or screenshot.
