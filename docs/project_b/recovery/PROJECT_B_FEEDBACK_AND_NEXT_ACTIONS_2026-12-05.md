> **Owner correction, 5 December 2026:** Any instruction below requiring separate written futures export/storage permission, a permission flag, or a permission reference is superseded by [the M3 export-gate correction](PROJECT_B_M3_EXPORT_GATE_CORRECTION_2026-12-05.md). Historical observations and original clocks remain evidence; use the corrected Monday plan for action.

# Project B — feedback and next actions

**Based on:** 5 December 2026 weekend validation, approximately 07:16 SAST. This is a handoff from recorded evidence, not a fresh market-session inspection.  
**Checkout:** `C:\Users\Deon\Documents\GitHub\JSE-Trading-Execution-Dash-dev`, branch `email-report-phase2`. Preserve its existing edits and the operational checkout.

## Feedback

The worksheet conflict is clearer. In the **collector-owned** signed-in ViewPoint window, the equity collector uses `COLLECTOR` / `Chart_14` and the dedicated futures worksheet uses `ALMI` / `Chart_15`. The ALMI chart displays five-minute `ALSIMN-DEC26.EDM` rows with OHLCV columns. The owner returned the window to `COLLECTOR`; `SHARES` was untouched. Older `Chart_48` and `Chart_67` IDs were observed in another browser layout and must not be used for this session.

The operational equity canary had already imported a historical GFI file through the one running collector. On Saturday the dashboard health endpoint returned HTTP 200, and the existing collector and monitor processes remained present. This confirms continuity at the recorded checks, not Monday live collection.

The isolated Project B path has a verified **historical** `ALSI-DEC26.EDM` CSV: 154 source rows, 153 eligible stored bars, with raw/API/visible-chart OHLCV agreement for the recorded 12:45 row. That contract is different from the visible `ALSIMN-DEC26.EDM` chart. No ALMI CSV was acquired, and no current futures export, live/delayed status or automatic futures ingestion was proved.

The development collector now checks futures data-use permission and an isolated SQLite destination **before** selecting the ALMI worksheet. It rejects a store path inside the operational equity collector folder. The running operational collector has not loaded this later safety change. An inactive review manifest records the current worksheet IDs with futures permission set to `false`; it was not installed operationally. **57 focused tests and 54 protected-artifact checks passed.**

The remaining external evidence is specific: account/platform permission for automated futures CSV export and local retention; an untouched CSV for the exact ALMI contract; its expiry, timestamp/volume semantics and quote delay; and an open-market alternating-export test. Chart visibility alone does not settle these points. These gaps do not block independent isolated Project B development or historical replay.

## Next actions, in dependency order

1. **Preserve the working session.** On Monday, 7 December, read the latest checkpoint, verify both worktrees and the single collector-owned Edge profile, then check dashboard health, collector heartbeat and monitor lease. Reconfirm `COLLECTOR/Chart_14` and `ALMI/Chart_15` before any automated selection; widget IDs may change with the layout. Keep `SHARES` untouched.
2. **Resolve futures source evidence.** Record the applicable account/platform export and retention permission reference. Recheck the ALMI contract, expiry and any live/delayed indicator. If permitted, obtain one untouched five-minute `ALSIMN-DEC26.EDM` CSV, preserve its bytes and SHA-256, and compare its OHLCV with the visible table. Record source, download, ingestion and display times separately. If permission cannot be confirmed, keep futures export disabled and continue the independent offline work.
3. **Review a controlled collector update.** Compare the current operational collector with the development safety change file by file. Preserve the operational timeout, heartbeat, partial-result, per-symbol and Top 40 fixes. Back up the exact operational source and manifest. A further operational source change or restart requires its own authorization; the previous canary authorization does not silently cover it. Verify equity and heartbeat first after any approved update, and restore the exact backups if either fails. Leave dashboard and monitor running.
4. **Prove one-owner collection.** With permission and a verified isolated store path, run bounded equity → futures → equity exports in one browser owner. Record request IDs, worksheet/widget/contract identities, raw hashes, durations, completed-bar times, source freshness, monitor continuity and failures. Do not use a second broker login or collector.
5. **Close the native Project B path.** Reconcile each permitted raw CSV through normalization, isolated SQLite, API, visible tooltip and eligible hypothesis input. Test duplicate, revised, incomplete, stale and failed-source cases. Keep unrelated equity and replay functionality available when one futures source fails.
6. **Complete open-market proof.** Observe three consecutive completed five-minute bars on a liquid eligible instrument, with raw, stored, API and chart values agreeing. A no-trade interval is an instrument-specific data condition, not automatically a collector failure. Keep actionable futures sizing and broker-ready order preparation disabled until account-specific contract terms and costs are verified.

## Copyable continuation instruction

> GO — continue Project B from `docs/project_b/recovery/PROJECT_B_FEEDBACK_AND_NEXT_ACTIONS_2026-12-05.md` in the isolated development checkout. Preserve both dirty worktrees, the running dashboard/monitor/collector and the single signed-in ViewPoint Edge profile. Verify the current `COLLECTOR/Chart_14` and `ALMI/Chart_15` targets, account-specific futures export/storage rights and the exact ALMI contract. Continue isolated offline repairs independently. After a separately authorized controlled collector update, prove equity → futures → equity exports and reconcile permitted native CSV data through isolated storage, API, chart and hypothesis. Record source, acquisition, ingestion and display clocks and verify three completed open-market bars. Do not submit orders, enable live execution, merge all of Project B or begin Project A.

## Evidence and rollback pointers

- [Detailed weekend validation](PROJECT_B_WEEKEND_NATIVE_VALIDATION_2026-12-05.md)
- [Canonical recovery checkpoint](PROJECT_B_RECOVERY_CHECKPOINT.md)
- [Operational canary result](PROJECT_B_CANARY_RESULTS_AND_NEXT_2026-12-05.md)
- [Canary backup and rollback preparation](PROJECT_B_SINGLE_OWNER_CANARY_PREP_2026-12-04.md)
- Isolated code: `application/strategy_radar/viewpoint_collector.py`, `application/strategy_radar/viewpoint_export_coord.py`, `project_b_viewpoint_replay.py`, `project_b_futures_store.py`.

**Disposition:** Equity canary and historical ALSI replay are verified at their recorded boundaries. ALMI table display is verified. Automatic native futures collection and open-market continuity remain unverified. M3 formal acceptance remains open; accepted P0/M0 preparation stays closed. No new milestone is introduced.

