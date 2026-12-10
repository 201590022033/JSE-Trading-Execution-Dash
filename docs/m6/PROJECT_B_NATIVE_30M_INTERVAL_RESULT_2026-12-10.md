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
- `docs/m6/M6_ACCEPTANCE.md`
- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`

## Verification

- Focused ViewPoint collector, recovery, replay and revision-timeline tests:
  **89 passed**.
- Full offline suite: **2,557 passed, five skipped**.
- Fresh headless Edge integrated terminal journey: passed; no page errors,
  unexpected HTTP errors, request failures or external requests; source-store
  hash unchanged.
- Python compilation, JavaScript syntax, and `git diff --check`: passed.
- Operational `/health` read: `SHADOW`, `live_execution=false`, port 5000,
  database `localhost:5433/trading`, loaded dashboard revision
  `ca12be520e68e5b8ba7eef4e0e009cba52db5181`; collector lifecycle
  `PANEL_VERIFIED` with a fresh heartbeat. These are runtime observations, not
  activation of this development change.

## Limits and status

Implementation and synthetic/browser verification are complete in the
isolated development worktree. At this checkpoint the changes have not yet
been activated in operational master. Native 30-minute acquisition and its
first end-to-end operational receipt remain pending. The UTC `Date` start-time
interpretation follows the accepted operator convention; provider boundary and
publication-delay semantics remain unverified. Equity collection, manual-only
broker submission and the operational authenticated session are preserved.
M3/M4 gates and overall M6 remain open.

**Single next executable task:** selectively promote this reviewed candidate
through the established operational release and maintenance path, then verify
the next naturally scheduled 30-minute ALSI/ALMI receipt through store, API and
chart without asking for another login, export or screenshot.
