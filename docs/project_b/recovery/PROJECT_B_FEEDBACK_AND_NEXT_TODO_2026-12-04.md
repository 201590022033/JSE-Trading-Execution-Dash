> **Owner correction, 5 December 2026:** Any instruction below requiring separate written futures export/storage permission, a permission flag, or a permission reference is superseded by [the M3 export-gate correction](PROJECT_B_M3_EXPORT_GATE_CORRECTION_2026-12-05.md). Historical observations and original clocks remain evidence; use the corrected Monday plan for action.

# Project B — feedback and next to do

**As of:** 4 December 2026, 19:30 SAST  
**Checkout:** `C:\Users\Deon\Documents\GitHub\JSE-Trading-Execution-Dash-dev`, branch `email-report-phase2`, reference HEAD `40c3dc2ec2572f079cc1d8b6e69d11ce1c52a966`. This is a reference, not a reset instruction.  
**Scope:** Isolated ViewPoint export coordination and native futures integration. Operational promotion and broker orders are outside this handoff.

## Feedback

The collector conflict is now understood more precisely. The prior assumption that `SHARES` was the equity collector target was wrong. Owner-assisted read-only inspection of the existing signed-in ViewPoint window established these distinct targets:

| Worksheet | Chart widget | Observed content | Use |
| --- | --- | --- | --- |
| `COLLECTOR` | `Chart_48` | Five-minute `GFI.JSE` | Existing equity collection target. |
| `SHARES` | `Chart_46` | Thirty-minute `IMP.JSE` with RSI | Separate analysis chart; leave it alone. |
| `ALMI` | `Chart_67` | Five-minute `ALSIMN-DEC26.EDM` | Dedicated futures target; verify contract and export before enabling ingestion. |

The owner returned ViewPoint to `COLLECTOR`; the visible `Chart_48` five-minute chart was verified after that action. This limits interference with the running collector. The observed `ALSIMN-DEC26.EDM` code is **different** from the retained `ALSI-DEC26.EDM` historical CSV and cannot inherit that file's verified parsing or expiry assumptions. Windows computer-use clicks still failed with `GetCursorPos failed: Access is denied (0x80070005)`; the read-only accessibility route and owner-assisted tab selection worked. This is an input limitation, not evidence that futures data is absent.

The development coordinator addresses the engineering conflict: one browser-owner queue, a cross-process file lock, chart identity checks, bounded retries, and download attribution that tolerates opaque GUID filenames only when the initiating action and CSV evidence agree. These changes are **isolated code and offline tests**. The running operational collector has not loaded them, so simultaneous live collection is not yet proven. Request fairness is at request boundaries; an equity roster request can still occupy the browser until it ends or times out.

The retained native `ALSI-DEC26.EDM` file has SHA-256 `44865911b1bb130ec2de4bbd8b9e0b68e171f10bd573e5bb81634cbad08d5ec4`. Its 12:45 SAST row matched the isolated raw → API → visible historical chart: open `101522`, high `101552`, low `101488`, close `101501`, volume `48`. This verifies historical ingestion and display, **not** current live or automatic futures collection. Futures values remain in source index points; the equity cents-to-rand conversion must not be applied.

After the final target and locator edits, **36 focused tests passed**. The broader offline run passed **2,390**, with **five skipped**, but started before those last narrow edits; the focused rerun covered them. Protected artifacts: **54 checked, zero failures**. Python compilation and `git diff --check` passed. These results do not establish authenticated Playwright export, account-specific data-use rights, quote delay, or live market continuity.

### 19:38 SAST continuation

The isolated pinned-chart resolver had one recoverability defect: it required a currently visible Table View **before** switching to the named worksheet. From a portfolio or other non-chart worksheet, that could return no chart even when the pinned `ALMI` or `COLLECTOR` widget existed. The development resolver now identifies the unique ViewPoint page by URL, selects the configured worksheet, and then checks the exact widget and its scoped Table View. Multiple ViewPoint pages fail closed as ambiguous. A headless Edge Playwright test exercised this against a locally intercepted, synthetic portfolio-to-ALMI page; it did **not** inspect or export from the authenticated ViewPoint DOM. The focused collector/coordination/ALSI suite now passes **38 tests**. Python compilation and `git diff --check` pass; the protected-artifact check still reports **54 checked, zero failures**.

The running operational Edge was launched by its Playwright owner using a private `--remote-debugging-pipe`, with no exposed CDP port observed. The operational source still lacks the development coordinator, and its queue cannot invoke the development locator. Therefore a separate Playwright process cannot safely attach to that owner to prove the new locator or alternating exports. Owner-assisted accessibility inspection remains useful for read-only target evidence, but live coordinator proof requires a **separately authorized, controlled single-owner collector switchover or selective promotion**. The earlier instruction to obtain live proof *before any* production change is circular under the present process ownership. A canary and full promotion must be treated separately. No switchover occurred; at 19:37 SAST the operational heartbeat was updating, its collector source hash remained `CC357112D30E4B140E61EE32316A63C05A439FE143598449136C03A6F7C0D6AC`, and 23 Edge processes were present.

**19:44 SAST preparation update:** The isolated futures export now requires an explicit absolute SQLite store path in the target manifest before download, and keeps raw captures beside that isolated store. A missing path fails locally as `ISOLATED_FUTURES_STORE_REQUIRED`; it cannot fall back to a checkout-relative store. Startup also reuses one restored ViewPoint tab with worksheet tabs rather than navigating it to OST. The focused suite now passes **39 tests**. A read-only compatibility probe using the operational interpreter and modules reconciled the retained ALSI file to **154 source rows / 153 eligible rows** in a temporary database. The [single-owner canary packet](PROJECT_B_SINGLE_OWNER_CANARY_PREP_2026-12-04.md) records the candidate file hashes, dependencies, preflight and rollback. No canary ran.

## Next to do — dependency order

- [ ] **1. Preserve the current state.** Read `AGENTS.md`, `docs/email_report/CONTEXT.md`, `docs/email_report/PLAN.md`, the canonical recovery checkpoint and coordinator report. Record both worktrees' current branches, HEADs and diffs. Preserve existing dirty files, production dashboard/collector/monitor, browser session and stores. Do not reset or merge.
- [ ] **2. Confirm permission before automated futures retention.** Obtain account/platform evidence for automated futures CSV export and local storage; record its reference. Only then create the untracked isolated `viewpoint-chart-targets.json` with observed selectors, chart IDs and the permission reference. The manifest is intentionally absent and the futures path currently fails closed with `CHART_IDENTITY_REQUIRED`. Do not infer permission from a chart being visible.
- [x] **3. Prepare a single-owner canary packet.** The [candidate file set, source hashes, dependency probe and rollback](PROJECT_B_SINGLE_OWNER_CANARY_PREP_2026-12-04.md) are recorded. The existing private Playwright pipe does not support an external live locator test. A final preflight of current operational files and account-specific data-use rights remains necessary immediately before any canary. Obtain explicit owner authorization before any operational code change or collector restart. A temporary canary is not full Project B promotion.
- [ ] **4. After an approved canary, validate the real browser targets and alternate exports during an authorized market session.** Pin `COLLECTOR` / `Chart_48` for equity and `ALMI` / `Chart_67` for futures using the observed worksheet and widget identities, not focus or screen coordinates. Verify the locator against the authenticated DOM, then export one equity symbol, a verified ALSI contract, and equity again. Keep `SHARES` / `Chart_46` untouched. Capture request IDs, source and acquisition times, duration, raw-file hashes, success/failure, monitor heartbeat and whether each chart retained its own instrument. Measure how long a multi-symbol equity request holds the browser. No second broker login or competing collector.
- [ ] **5. Establish ALMI source semantics.** Obtain an untouched five-minute `ALSIMN-DEC26.EDM` CSV; confirm exact expiry, interval, timestamp convention, timezone, price units, volume meaning, completed-bar rule and live/delayed status. Keep the ID disabled until these checks pass. Do not treat chart availability as trading entitlement.
- [ ] **6. Close the isolated data path.** For each permitted export, reconcile raw CSV → normalized completed bars → isolated SQLite → Project B API → visible tooltip → eligible hypothesis input. Record source, acquisition, ingestion and display clocks separately. Test duplicate/revised/incomplete rows and independent ALMI/ALSI failures; stale or missing data must not disable unrelated equity collection or replay.
- [ ] **7. Prepare selective production promotion only after live proof.** Compare operational and development collector changes file by file; retain production timeout, heartbeat, partial-result and Top 40 repairs. Choose one browser/profile owner and an isolated Project B store. Run focused and protected regressions, document rollback, and request separate authorization before any production merge, restart or deployment. No broker order or live-execution activation.

## Immediate next action

At the next authorized open-market session, recheck the [canary preflight](PROJECT_B_SINGLE_OWNER_CANARY_PREP_2026-12-04.md). After separate owner approval for a controlled single-owner switchover, verify the Playwright worksheet/widget locator and a `COLLECTOR` equity export without disturbing `ALMI`. A live alternating-export claim also requires the subsequent futures export and monitor evidence.

## Sources and recovery pointers

- [Canonical recovery checkpoint](PROJECT_B_RECOVERY_CHECKPOINT.md)
- [Coordinator implementation, tests and target manifest schema](PROJECT_B_EXPORT_COORDINATOR_2026-12-04.md)
- [Sanitized worksheet observation](VIEWPOINT_TARGET_OBSERVATION_2026-12-04.md)
- [Detailed continuation instruction](PROJECT_B_COORDINATOR_CONTINUATION.md)
- [Single-owner canary preparation and rollback](PROJECT_B_SINGLE_OWNER_CANARY_PREP_2026-12-04.md)
- [Historical futures evidence](PROJECT_B_FUTURES_DATA_EVIDENCE.md)
- Core implementation: `application/strategy_radar/viewpoint_collector.py`, `application/strategy_radar/viewpoint_export_coord.py`, `project_b_viewpoint_replay.py`, `project_b_futures_store.py`.
- Untouched historical ALSI export: `runtime/project-b-audit/evidence/native-futures/2026-12-04/530d62e6-259e-4abf-a101-7bdaf61f2b3a`.

**Status:** Existing isolated coordinator implemented and tested offline; native historical ALSI file-to-chart verified; live automatic futures collection, ALMI CSV, data-use permission, account-specific trading terms, and operational promotion remain unverified. M3 formal acceptance remains open. No new P0 milestone or preparation gate is introduced.

