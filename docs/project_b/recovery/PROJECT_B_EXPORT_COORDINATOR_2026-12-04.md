> **Owner correction, 5 December 2026:** Any instruction below requiring separate written futures export/storage permission, a permission flag, or a permission reference is superseded by [the M3 export-gate correction](PROJECT_B_M3_EXPORT_GATE_CORRECTION_2026-12-05.md). Historical observations and original clocks remain evidence; use the corrected Monday plan for action.

# Project B ViewPoint export coordinator — 4 December 2026

## Result and limits

Implemented in the isolated `email-report-phase2` checkout. The existing collector now accepts equity and explicitly identified futures requests through one queue and one browser owner. Requests alternate by kind when both are waiting. The existing OS profile lock and a bounded per-export OS lock exclude other participating Python processes using the same runtime folder. Tests proved exclusion and release across two processes. The **running operational collector has not loaded this code** and its queue is in a different worktree, so production equity and Project B futures are **not yet coordinated in the live session**.

Fairness is at **request boundaries**. An existing multi-symbol equity request still holds the browser until it finishes or reaches its bounded timeout; an open-market alternating run must measure whether the current 150-second client budget is sufficient before claiming that neither side can wait too long.

The development collector inherited the operational timeout, partial-receipt, heartbeat, per-symbol failure and monitor-continuity repairs before coordinator changes. Top 40 selection remains in both checkouts. No operational source, process, account, scheduler, database or broker session was changed.

## Implemented path

1. `ViewPointCollector.collect_futures` enqueues a five-minute request for the verified `ALSI-DEC26.EDM` ID. Unknown ALMI IDs fail locally. No new browser or broker login is opened.
2. `next_request` selects equity and futures work fairly. The existing collector process owns the browser; `export_lock` serializes chart action across processes using the same lock file.
3. `viewpoint-chart-targets.json` under the collector runtime folder must contain observed labels and widget IDs for the `COLLECTOR` worksheet/widget and `ALMI` worksheet/widget. The resolver uses the observed `worksheetTabs` tab role and exact `Chart_N` ID by default, checks uniqueness, visibility and the scoped Table View control, and accepts an explicit selector only when independently verified. Chart controls stay widget-scoped; ViewPoint modal dialogs may be portaled to the page only when exactly one matching dialog exists. The signed-in accessibility inspection identified `COLLECTOR` / `Chart_48` and `ALMI` / `Chart_67`; no manifest was created because live locator behavior and automated-storage permission are still unverified. Futures fail closed as `CHART_IDENTITY_REQUIRED` until it exists. Equity retains its legacy route until its target is configured.
4. A futures export verifies the exact chart and table symbol through the existing ViewPoint controls. The pending browser download event is captured; a meaningful suggested filename for another instrument is rejected, while a GUID name is allowed. The raw bytes must have the expected eight columns, strictly ascending five-minute UTC timestamps and a valid byte count. The raw SHA-256, request ID, acquisition clock, source times and widget identity are receipted outside any import inbox.
5. The existing futures parser and isolated SQLite store retain distinct raw captures and revisions. It keeps index points, excludes a still-open latest bar from eligible historical bars, and exposes only historical/replay status. The existing API, chart and hypothesis path reads the latest verified store capture. No live or delayed status is inferred from the CSV.
6. Automated storage requires `automated_storage_permission: true` **and** a nonempty `permission_evidence_ref` in the local target manifest. Neither is set in this checkout. Account terms, futures sizing and broker-ready instructions remain unavailable.

## Target manifest to complete after read-only UI inspection

The runtime file must be created only after confirming data-use permission and verifying that the role/ID locators work in the collector-owned browser. These observed IDs are a candidate schema, **not an activated configuration**:

```json
{
  "equity": {"worksheet_name": "COLLECTOR", "widget_id": "Chart_48"},
  "futures": {"worksheet_name": "ALMI", "widget_id": "Chart_67", "automated_storage_permission": false, "permission_evidence_ref": "", "isolated_store_path": "<reviewed absolute path to a separate Project B .sqlite3 file>"}
}
```

The original inspection timed out. A later read-only Windows accessibility inspection of the same signed-in Edge window, with owner-assisted worksheet selection, identified all three widgets. `SHARES` / `Chart_46` was an IMP.JSE thirty-minute analysis chart, so the earlier proposed `SHARES` collector route was incorrect. The five-minute equity chart was on `COLLECTOR` / `Chart_48`; the separate futures chart was on `ALMI` / `Chart_67`, showing `ALSIMN-DEC26.EDM`. See [sanitized target observation](VIEWPOINT_TARGET_OBSERVATION_2026-12-04.md). Native computer input still failed with Windows access denied. Neither a current futures CSV nor source status was read.

## Verification

- Retained ALSI raw file SHA-256: `44865911b1bb130ec2de4bbd8b9e0b68e171f10bd573e5bb81634cbad08d5ec4`; historical sample identity and 12:45 SAST OHLCV were verified in the earlier checkpoint. This turn rehashed the raw file.
- Focused offline coordinator, collector and persisted ALSI API tests: **36 passed** after the observed-target correction, role/ID fallback and scoped-modal handling. They cover two-process lock contention and recovery, queue fairness, wrong attribution, opaque names, consent gate, unknown ALMI, target pinning, ambiguous modal rejection, duplicate/revised ALSI captures, incomplete candle exclusion, raw-to-store/API and hypothesis compatibility. See `test_viewpoint_export_coord.py`, `test_viewpoint_collector.py`, `test_project_b_viewpoint_replay.py`.
- Broad offline regression: **2,390 tests passed, five skipped** in 180.714 seconds. This run began before the last narrow incomplete-bar, permission and observed-target edits; the focused suite was rerun afterward and **36 passed**. Protected artifacts: **54 checked, zero failures**. The existing Edge ViewPoint window was read through Windows accessibility with owner-assisted tab selection, establishing worksheet labels, widget IDs and chart symbols. No live automatic export, quote freshness, source rights, live Playwright locator proof or market-open continuity is claimed.

## Selective promotion comparison and rollback

| File or dependency | Development disposition | Operational disposition |
| --- | --- | --- |
| `application/strategy_radar/viewpoint_collector.py` | Reconciled production timeout/partial-result/heartbeat/per-symbol fixes, then added the request kind, target routing and futures export path | Existing owner repairs remain running from the operational checkout; no replacement or restart in this task |
| `application/strategy_radar/viewpoint_export_coord.py` | New small shared queue/lock/attribution helper | Absent until separately approved selective promotion |
| `project_b_viewpoint_replay.py`, `project_b_futures_store.py` | Accept new receipted ALSI hashes, preserve revisions and exclude in-progress bars | Project B store/parser are not operationally promoted |
| `test_viewpoint_export_coord.py` | New offline regression coverage | Test only; never needed in the running collector |
| `instrument_universe.py`, Top 40 manifest | Already identical in both checkouts | Preserve current operational universe and its effective-date record |
| Runtime manifest and SQLite | No target manifest; Project B SQLite remains isolated | Promotion must choose one shared queue/profile owner and an explicit isolated Project B store path; do not point futures at the swing cache or change PostgreSQL routes |

Before any promotion, capture exact current hashes and diff of the affected operational files and back them up. Apply only reviewed file hunks, not a whole-worktree copy. Stop/restart the operational collector only under separate authorization, then verify equity continuity first. Roll back from the pre-promotion file backup and restore the previous collector version under the same authorized maintenance window; do not reset either dirty worktree or delete stored data. M3 foundation acceptance and M4–M6 native/integration evidence remain open under their existing definitions. No new milestone is created.

## Next executable action

During an authorized open JSE session, verify the role/ID locators for `COLLECTOR` / `Chart_48` and `ALMI` / `Chart_67` in the collector-owned browser. Leave `SHARES` / `Chart_46` untouched. Confirm the account's automated export/storage permission and record its source. Add the observed target manifest **to the isolated runtime only**, then test alternating equity and ALSI requests in one collector-owned session. The `ALMI` chart currently shows `ALSIMN-DEC26.EDM`; verify its exact expiry and CSV semantics before enabling its ID in the parser and request allow-list. Record source, acquisition, ingestion, API and visible tooltip clocks separately. Selective operational promotion and a collector restart remain separate authorized actions.

**19:44 SAST correction to the sequence above:** The running production collector owns Edge through a private Playwright pipe, with no exposed CDP port observed. It cannot execute development queue requests, so the real locator and alternating exports cannot be proved by an external Playwright attachment before a controlled collector switchover. The [single-owner canary packet](PROJECT_B_SINGLE_OWNER_CANARY_PREP_2026-12-04.md) now supplies the minimal candidate file set, explicit isolated futures-store requirement, operational-interpreter compatibility probe, preflight and rollback. A canary operational code change/restart requires separate owner authorization; full Project B promotion remains later. The latest focused suite passed 39 tests after the portfolio-view and storage-path fixes. No manifest, restart, export or production change was made in this follow-up.

