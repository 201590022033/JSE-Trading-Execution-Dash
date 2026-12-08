# Project B — M3 results briefing and next actions

**Owner correction:** The separate written futures export/storage permission gate described in the earlier briefing was withdrawn. Use [the correction record](PROJECT_B_M3_EXPORT_GATE_CORRECTION_2026-12-05.md) and the refreshed Monday prompt for execution. Historical test and runtime evidence below remains valid at its stated time.

**Prepared:** 5 December 2026, 16:19 SAST. **Milestone:** M3 formal foundation acceptance remains open. P0.0–P0.3B and M0 remain accepted; no P0.4 or new preparation gate is introduced. Project A remains separate and untouched.

## Results brief

The isolated Project B terminal can read the retained native **`ALSI-DEC26.EDM` historical CSV** through normalization, isolated SQLite, API, chart tooltip and eligible hypothesis evaluation. The untouched file SHA-256 is `44865911b1bb130ec2de4bbd8b9e0b68e171f10bd573e5bb81634cbad08d5ec4`; it has 154 source rows and 153 eligible bars. The 4 December 12:45 SAST row matched across the checked boundaries: open **101522**, high **101552**, low **101488**, close **101501**, volume **48**. This proves historical replay, not current live or automatic futures collection.

The development collector has a one-owner equity/futures queue, cross-process export lock, exact worksheet routing and download attribution. Its former separate permission check was removed. **Opt-in** discovery of a changed chart ID accepts only one visible chart on the named worksheet; ambiguous charts fail closed. The futures store requires an explicit contract ID on reads, preventing a silent switch to another expiry. The rollover and three-clock tests use labelled `TEST_ONLY` contracts. They do not claim a real ALMI or rollover observation.

Verification after those changes: **109 relevant `unittest` tests passed**, **54 protected artifacts checked with zero failures**, Python compilation and `git diff --check` passed. Headless Edge fixture tests exercised changed and ambiguous widget IDs. The prior isolated Playwright chart journey verified the retained ALSI OHLCV and historical hypothesis path. Neither fixture test is authenticated ViewPoint proof.

The running operational collector has **not** loaded this latest candidate. Its source SHA-256 was still `f4d1bebedc266f91b33008d0d3872b1f3a970c1cb4b8fd832e9872d56583dbb9` at 16:19 SAST; operational master was at `7d1cbd046306e2bb1073a3841f96bb9ca120880e`. The last read-only closed-market check at about 16:09 SAST found a recent collector heartbeat and the five-minute monitor enabled, with a `CLOSED` check and no error. One earlier single-owner historical GFI equity export/import took **7.3 seconds**, retained 103 rows and was followed by a healthy monitor check. There is **no measured equity performance after futures integration** and no operational restart-recovery proof.

The [refreshed four-file patch packet](../../../runtime/project-b-audit/checkpoints/m3-export-gate-correction-20261205/manifest.json) is **review only, not installed**. It supersedes the older weekend packet. Its snapshots and hashes are reference evidence, not an instruction to overwrite newer operational edits. Both worktrees' existing modifications were preserved; no production merge, service restart, broker order or Project A change occurred in this briefing.

## M3 boundaries still open

| Area | Exact missing evidence | Current disposition |
| --- | --- | --- |
| ALMI source identity | Untouched native CSV, exact expiry and source semantics for the observed chart code. | Raw capture can proceed; normalized ALMI ingestion waits for source review. |
| ALMI contract | Untouched native `ALSIMN-DEC26.EDM` CSV, exact expiry, timestamp/price/volume semantics and contract identity match. | Table observation only; ALMI is not registered for ingestion. |
| Source status | Observed live/delayed indicator and fresh completed five-minute bars. | Retained ALSI is historical; current status unknown. |
| Authenticated routing | Real `COLLECTOR` and `ALMI` worksheet/chart discovery after a session change, without touching `SHARES` or creating a second browser owner. | Only isolated synthetic-DOM test passed. |
| Collector recovery | Controlled one-owner restart, restored ViewPoint context, subsequent equity receipt, heartbeat and monitor lease. | Isolated setup tests only. |
| Equity continuity | Comparable equity request durations, completed bars and monitor checks before and after a permitted futures request. | One 7.3-second historical baseline; no after-futures result. |
| Rollover and clocks | Real contract/expiry policy plus source time, independently observed browser acquisition/download completion, ingestion and display times on a permitted capture. | Contract isolation and clock separation tested with fixtures. Older Edge completion and provider publication clocks are unknown. |
| Actionable risk | Current account-specific multiplier, tick value, margin and complete costs. | Monetary sizing, broker-ready preparation and live execution remain disabled. |

**Do not close M3** on a single futures export, historical replay, simulated chart, healthy heartbeat or passing tests alone. A source failure must remain local to its instrument; equity collection and the five-minute monitor must continue.

## Next actions, in order

1. **Preserve and recheck.** Read [the canonical checkpoint](PROJECT_B_RECOVERY_CHECKPOINT.md) and [additional M3 acceptance record](PROJECT_B_M3_ADDITIONAL_ACCEPTANCE_2026-12-05.md). Recheck both dirty worktrees, the operational collector source hash, one browser owner, dashboard response, collector heartbeat and monitor lease. Do not reset, stash, merge or start another broker login.
2. **Establish source identity.** In the existing authenticated collector-owned ViewPoint session, identify `COLLECTOR` and `ALMI` worksheet/chart identities and the displayed futures contract, expiry and quote delay. Leave `SHARES` alone. Use normal accessible export functionality for an ALMI raw capture; require exact contract and expiry evidence before normalized ingestion.
3. **Review the controlled candidate.** Compare the refreshed [packet manifest](../../../runtime/project-b-audit/checkpoints/m3-export-gate-correction-20261205/manifest.json) against the then-current operational files. Retain the operational timeout, heartbeat, partial-result, per-symbol and Top 40 repairs. Before any separately authorized operational update/restart, take fresh exact backups of the four affected files and target manifest, and define a rollback to those backups.
4. **Run a single-owner market-session canary when authorized.** Confirm restart recovery and the real dynamic locator. Measure at least five comparable equity requests before and after a permitted futures request; capture durations, success/failure, raw hashes, latest completed bar, heartbeat gaps, monitor checks/leases/errors and any missed completed bars. Run `equity → verified futures → equity` without a competing collector. Stop and restore the exact backups if identity, attribution or continuity fails.
5. **Close the native evidence path.** For each permitted futures export, retain untouched bytes and SHA-256 outside operational import folders. Reconcile exact contract/expiry and OHLCV from CSV → normalized completed bars → isolated SQLite → API → visible tooltip → eligible hypothesis. Record **source**, **browser acquisition**, **SQLite ingestion** and **display** clocks separately. Verify duplicate, revised, incomplete and stale rows, and real contract rollover isolation. Keep delayed, historical and live labels distinct.
6. **Update existing M3 evidence.** Report equity, ALSI, ALMI, collector recovery, monitor continuity, source status and chart/hypothesis results separately. Keep unresolved technical capabilities disabled and leave M3 open until each applicable acceptance item has direct evidence. Do not begin Project A or promote all of Project B as part of this canary.

## Copyable continuation instruction

> GO — continue Project B M3 from `docs/project_b/recovery/PROJECT_B_M3_EXPORT_GATE_CORRECTION_2026-12-05.md` and the Monday prompt in the isolated development checkout. Preserve both dirty worktrees, the operational dashboard, one ViewPoint browser owner, equity collector, five-minute monitor, databases and broker sessions. Use normally accessible ViewPoint exports without a separate written futures permission gate. Review the corrected four-file patch packet against current operational files and obtain the required authorization before an operational update or collector restart. At an open-market session, prove real worksheet/chart discovery and one-owner restart recovery; compare at least five same-instrument equity requests before and after a futures request while monitoring heartbeats and five-minute checks. Capture ALMI raw evidence, then verify expiry and source semantics before normalized ingestion. Reconcile each verified futures file through raw bytes, isolated SQLite, API, tooltip and hypothesis with separate source/acquisition/ingestion/display clocks. Keep M3 open for unresolved source freshness, identity or operational continuity. No broker order, live execution, full Project B merge or Project A work.

## Recovery pointers

- [Canonical checkpoint](PROJECT_B_RECOVERY_CHECKPOINT.md)
- [Additional M3 acceptance and test results](PROJECT_B_M3_ADDITIONAL_ACCEPTANCE_2026-12-05.md)
- [Weekend historical ALSI and browser evidence](PROJECT_B_M3_WEEKEND_COMPLETION_2026-12-05.md)
- [Detailed Monday procedure](PROJECT_B_MONDAY_2026-12-07_PROMPT.md)
- [Current collector review packet](../../../runtime/project-b-audit/checkpoints/m3-export-gate-correction-20261205/manifest.json)

