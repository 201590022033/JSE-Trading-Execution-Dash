> **Owner correction, 5 December 2026:** Any instruction below requiring separate written futures export/storage permission, a permission flag, or a permission reference is superseded by [the M3 export-gate correction](PROJECT_B_M3_EXPORT_GATE_CORRECTION_2026-12-05.md). Historical observations and original clocks remain evidence; use the corrected Monday plan for action.

# Project B — weekend native futures validation

**Checkpoint:** 5 December 2026, approximately 07:16 SAST. **Scope:** read-only ViewPoint inspection and isolated Project B verification. No futures export, operational restart, broker action, or Project B promotion occurred in this continuation.

## Verified Saturday evidence

| Boundary | Result | Limit |
| --- | --- | --- |
| Existing collector-owned ViewPoint | Owner selected `ALMI`; read-only accessibility inspection found its five-minute `Chart_15` displaying `ALSIMN-DEC26.EDM`. Owner then restored `COLLECTOR`; read-only inspection found the five-minute `GFI.JSE` chart in `Chart_14`. `SHARES` was untouched. | Earlier `Chart_67`/`Chart_48` observations belonged to another browser profile/layout. Widget IDs must be rechecked after a session/layout change. |
| Futures Table View | `Symbol: ALSIMN-DEC26.EDM`; additional columns displayed Date, Open, High, Low, Close, % Change, % Change vs Average, Volume. The 4 December 17:25 row showed 101800 / 101800 / 101599 / 101798, volume 13; the 18:50 row showed 102015 for all OHLC, volume 0. | Table observation only. No CSV, expiry, account entitlement, quote delay, automated export/storage right, or live collection was verified. Irregular and zero-volume rows require explicit completion/session checks. |
| Existing native ALSI historical capture | Untouched `ALSI-DEC26.EDM` CSV SHA-256 `44865911b1bb130ec2de4bbd8b9e0b68e171f10bd573e5bb81634cbad08d5ec4`: 154 source rows, 153 eligible stored bars. Prior raw/API/visible chart reconciliation matched the 12:45 SAST row 101522 / 101552 / 101488 / 101501, volume 48. A read-only API probe again returned the same capture hash and historical replay provenance. | This is a different contract code from `ALSIMN-DEC26.EDM`; its parsing and expiry cannot be assigned to ALMI. Historical replay is not automatic or current collection. |
| Operational continuity | Dashboard `/health` returned HTTP 200 at 07:15 SAST. Existing collector and monitor Python processes remained present (collector PIDs 24896/21672; monitor 12608/24444). Earlier read-only heartbeat and monitor checks reported healthy collector and Saturday `CLOSED` monitoring. | Saturday cannot prove fresh open-market bars or live alternating exports. No process was restarted. |

## Isolated safety repair and verification

Development `application/strategy_radar/viewpoint_collector.py` now rejects a futures request **before worksheet activation** unless the manifest has a permission evidence reference and an absolute isolated `.sqlite3` path. The store-path check also rejects a path inside the operational equity collector folder. It applies the same path check when writing a futures capture. The operational running collector has not loaded these development changes; do not send it a futures request.

An inactive review manifest at `runtime/project-b-audit/checkpoints/weekend-futures-20261205/viewpoint-chart-targets.review.json` records observed `COLLECTOR/Chart_14` and `ALMI/Chart_15`, with `automated_storage_permission: false`, an empty permission reference, and the existing isolated Project B store path. SHA-256: `39BFC81BD08FB6885A2C2A32C361F82862448E5DA89148AA6E57C9279C55C366`. It was **not** installed as the operational manifest. The operational manifest still has a stale `Chart_67` futures entry but keeps futures retention disabled.

A new regression test proves an incomplete latest candle stays out of both the chart and hypothesis input. The focused isolated suite ran **57 tests, all passed** after the final edit. Protected artifacts: **54 checked, zero failures**. Targeted `git diff --check` passed. An attempted `pytest` invocation could not run because the checkout-specific virtual environment does not include pytest; the repository's `unittest` suite completed instead. The development-to-operational collector difference is one file, **39 additions and 10 deletions** at this checkpoint, and requires file-level review before any controlled update.

## Permission and source boundary

The [JSE market-data policies](https://marketdataconnect.jse.co.za/pages/market-data-policies) describe licensing for market-data uses, but the public policy does not establish this account's permission for automated ViewPoint futures CSV export and local retention. Obtain the account/platform terms or written provider confirmation and record its reference before enabling the manifest. Chart visibility is evidence of displayed data only. `ALSIMN-DEC26.EDM` expiry and live/delayed status remain unknown; do not enable it in the parser's supported contract IDs without a native export and source semantics.

## Monday, 7 December: exact next action

1. Preserve both dirty worktrees and the one collector-owned signed-in Edge session. Verify current process ownership, dashboard health, heartbeat, monitor lease, and that `COLLECTOR/Chart_14` still contains five-minute equity data. Do not start a competing browser owner.
2. Resolve account-specific automated futures export/storage permission and retain its evidence reference. Recheck `ALMI/Chart_15`, displayed contract, expiry and data-status indicator. Acquire one authorized untouched native five-minute CSV only after permission is established; hash it and record source, acquisition and ingestion clocks separately.
3. Under a separately authorized controlled collector update, back up the exact current operational collector source and manifest, review the 39-addition/10-deletion safety delta, preserve timeout/heartbeat/partial-result/Top 40 behavior, and load one owner. Verify equity and heartbeat first. If either fails, restore the exact backups and restart only the original collector under that authorization. Do not restart the dashboard or monitor for this change.
4. With the permitted contract and isolated store, run bounded equity → futures → equity exports, verifying worksheet/widget and contract identity, raw hash, completed five-minute bars, data freshness, and no cross-chart interference. Reconcile raw CSV → normalized SQLite → API → visible chart tooltip → eligible hypothesis input. Test failed export, duplicate/revised/incomplete rows and local failure isolation. Observe three consecutive completed open-market bars on a liquid eligible instrument; do not treat a no-trade interval as a collector failure.
5. Keep action-ready monetary sizing and broker order preparation disabled until account-specific terms and costs are verified. No live or simulated broker order is authorized.

**Status:** Existing equity canary and historical ALSI file-to-chart path are verified at their recorded boundaries. ALMI table availability is verified in the collector-owned session. Futures permission, CSV acquisition, automatic collection, live/delayed status, full native data path and open-market continuity remain outstanding. M3 formal acceptance remains open; P0 and M0 stay accepted. Both checkout changes and running services were preserved.

