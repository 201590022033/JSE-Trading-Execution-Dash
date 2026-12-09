# Project B M6 controlled operational activation result

- **Date:** 9 December 2026
- **Operational branch:** `master`
- **Rollback baseline:** `a242c24ed34e2691d238e09270cacf2ac0e763a9`
- **Activated Project B payload:** `15155c95cd2ab5983c00aa72da67e104805b48ec`
- **Initial operational activation HEAD:** `c6057e01b1ab0ba300d7d357433836a425664e71`
- **Current operational code HEAD:** `f966eb801edcbcbf4b5b793902ce90b9dcab8af6`
- **Initial activation push:** none; the later runtime recovery commit was pushed normally.

## Outcome and status

The owner-authorized controlled transition completed. The operational
dashboard now runs the accepted selective Project B payload and its
documentation-only follow-up. The code payload is the exact 51-file
inventory in the [M6 release-candidate result](PROJECT_B_M6_RELEASE_CANDIDATE_RESULT_2026-12-09.md);
the development branch was not merged. The operational worktree was clean
before activation. No unrelated code, schedule, broker session or account
change was made.

| Area | Verified status |
|---|---|
| Engineering implementation | Complete for the accepted selective payload. The complete file inventory is linked above. |
| Integrated synthetic verification | Complete before activation: 2,483 tests passed, five skipped; 54 protected artifacts passed; the consolidated isolated headless Edge journey passed. |
| Operational activation | Complete at `c6057e01b1ab0ba300d7d357433836a425664e71`. The dashboard is healthy in `SHADOW` mode with live execution disabled. |
| Operational dashboard verification | Swing dashboard and Project B navigation, historical chart, controls, empty manual ledger, and the 12-row frozen matrix were read-only verified using headless Edge. No synthetic trade or position was created. |
| Native futures verification | Not complete. Retained ALSI/ALMI history renders with its historical source labels; no current five-minute collection or live status was established. |
| Native portfolio verification | Not complete. No validated operational PB01 snapshot was present. The Project B snapshot-read flag remains disabled; the endpoint correctly returns 403. |
| Actual-account sizing | Not ready. Account-specific margin, commissions, fees, taxes and complete costs remain unverified. |
| Empirical strategy performance | Not validated. The retained evaluation is diagnostic, not prospective or point-in-time performance evidence. |
| Formal M3/M4 acceptance | Open. The original formal acceptance requirements were not recovered; no replacement gates were invented. |
| Broker execution | Manual-only. No broker ticket, order, protective level or account was changed. |

## Backups and rollback reference

Fresh backups were created and verified before the transition in
`C:\Users\Deon\AppData\Local\JSE-M6-activation\20261209T065432SAST`:

- Rollback Git bundle for `a242c24ed34e2691d238e09270cacf2ac0e763a9`:
  SHA-256 `6534302e33054f6be0524d153d3f1f08dfa3b9c9e196412f87ce0ca54fae02d6`.
- PostgreSQL `pg_dump`: SHA-256
  `3990d66668106efb0e08efd9ea7ebc0f9681163c9f63e072b8c0bdeb15393da6`;
  restore catalog contained 111 objects.
- Nine SQLite databases were backed up with SQLite's online backup API;
  integrity checks passed. Receipt SHA-256:
  `d1af9140079f9c27e6ad507da7851ac985f30c1b2fdb5e64325110a6613ce152`.
- Fifteen scheduled-task definitions were exported and retained.

The current rollback target is the immutable baseline commit and verified
bundle above. The activated `c6057e01...` HEAD includes the payload plus a
documentation-only follow-up; this activation record adds only a further
documentation-only handoff. Therefore the procedure's original
`HEAD == 15155c95...` shortcut no longer applies. If rollback is needed,
gracefully stop only the dashboard, confirm that HEAD is the recorded
activation HEAD or its clean, documented documentation-only descendant and
that no code changes followed the payload. Then create an audited normal
revert of the Project B payload. Preserve the activation records when
resolving any documentation conflicts. Verify application files against the
baseline, retain all runtime data, and restart the dashboard once through its
existing launcher. If HEAD, tree state or intervening changes differ, stop
and use the repository's approved recovery process. Never reset the branch
or restore older database files over newer runtime data.

## Runtime transition and health

The prior dashboard processes had exited before the accepted transition. The
dashboard was started once using `scripts/start_local_postgres.ps1` at
07:03:50 SAST; startup recorded `COMMIT_SHA=c6057e0`. Port 5000 returned
`/health` status 200 with database state `AVAILABLE`, mode `SHADOW`, and
`live_execution=false`. PostgreSQL services 17 and 18 remained running.
The existing monitor retained a lease and reported `CLOSED`; no collector,
monitor, scheduler, PostgreSQL service or Edge profile was restarted.

The existing morning report and SENS scheduled tasks remained `Ready`, with
their normal 08:00 and 08:10 SAST schedules unchanged. No email was sent.

The retained futures store was installed at
`runtime/project-b-audit/project_b_futures.sqlite3` through SQLite's online
backup API. Its SHA-256 is
`49aa73f0a31680aab8383e1fbda7c002c0fd7845aa5fa7ee4698badba4dc2371`.
Integrity, foreign-key checks and exact ordered-row parity passed for 2,545
bars and 130 capture receipts. This is retained historical evidence, not
proof of current collection. The Project B owner ledger remains absent; no
position or trade was inserted.

## Operational dashboard checks

A fresh headless Microsoft Edge context accessed only the loopback dashboard.
It verified swing-to-Project-B navigation and return, ALSI/ALMI historical
chart rendering, instrument/hypothesis controls, chart controls, and empty
manual-position/journal states. The matrix rendered 12 summary rows with
source-store SHA-256
`49aa73f0a31680aab8383e1fbda7c002c0fd7845aa5fa7ee4698badba4dc2371`.
Its response explicitly states that no performance or point-in-time claim is
made.

The first cold matrix request exceeded the initial browser/HTTP wait, then
completed successfully on the server. This is consistent with the accepted
SQLite backup having different file bytes from its source despite exact
ordered-row parity, causing the frozen-evidence path to recompute. A
subsequent headless UI request used the populated result and rendered all 12
rows. This cold-start delay is recorded as a performance limitation, not
hidden as a pass or treated as data corruption.

There were no non-loopback requests, page exceptions or unexpected request
failures. The observed HTTP/console errors were expected: two 403 responses
because the explicitly disabled portfolio read remains gated, and one 404
for an unsaved position detail. No operational ledger or broker route was
mutated.

## PB01 and morning-report compatibility

No validated native portfolio snapshot was available. The Project B
read-only flag remains off, and the guarded endpoint returned 403 as
designed. The existing PB01 dashboard/report source architecture was not
changed.

A no-send morning-report preview was generated at
`runtime/daily-report/2026-12-08-20261209T051107119633`. It rendered with
portfolio status **unavailable** and did not invent account value, cash,
positions or working orders. The delivery-state hash and last-delivery
record remained unchanged; the existing scheduled task remains intact.
This confirms report rendering with a missing portfolio section, not native
portfolio connectivity.

## Changed files and verification

The activated code payload is the exact 51-file inventory in the
[candidate result](PROJECT_B_M6_RELEASE_CANDIDATE_RESULT_2026-12-09.md).
This activation record and the status updates are documentation-only. No
code regression suite was rerun during activation because the accepted code
payload was unchanged; the final accepted evidence remains **2,483 passed,
five skipped**, and **54 protected artifacts passed**. Operational browser
checks were run separately as recorded above.

This report is linked from the [canonical recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md),
[M6 acceptance record](M6_ACCEPTANCE.md), [milestone disposition](../project_b/recovery/PROJECT_B_MILESTONE_DISPOSITION.md),
and [release procedure](PROJECT_B_M6_INTEGRATED_RELEASE_PROCEDURE_2026-12-09.md).

## Operational runtime reconciliation follow-up — 9 December 2026

The later authorized transition corrected the active dashboard launcher and
registered supervisor behavior without merging or restoring either PostgreSQL
database. The comparison connections were read-only; no database migration or
direct write was performed by this recovery.
The existing `Trading System Local PC Startup` task now invokes
`scripts/start_dashboard.ps1 -Background -JoinLocalMacroEvents`; its logon
trigger and interactive limited-user principal remain unchanged. The prior
dashboard had zero established clients. Its identified console contained only
the dashboard parent/child and a temporary control helper, so one graceful
`CTRL_BREAK_EVENT` stopped only that dashboard. No Edge process was signalled.
The existing task was started once after preserving its XML.

At 15:51 SAST, `/health` returned 200 with `SHADOW`,
`localhost:5433/trading`, revision
`f966eb801edcbcbf4b5b793902ce90b9dcab8af6`, and `live_execution=false`.
The post-change task XML backup is
`%LOCALAPPDATA%\JSE-M6-activation\20261209-1530SAST\dashboard-startup-operational-launcher.xml`,
SHA-256 `54D7525297AE4C009535DF1D98BE84B3E0590DECCF3EDEC40F601646B6BD0B5E`.
The installed collector supervisor remains one daily task at 07:50 SAST,
repeating `PT5M` for `PT10H`, under the interactive limited-user context.
It uses `StartWhenAvailable`, `IgnoreNew`, a `PT2M` execution limit, and the
existing operational `.venv` and dedicated Edge profile. Reinstall was
idempotent: two runs left task XML SHA-256
`2C3B03EC596D92F654C5E111B45136EA8F69FB303F42DC684B3F8517607D85B8`.

The one manual task invocation at 15:53 SAST returned task result `0x00000000`
and recorded `START_REQUIRED`, collector lock `FREE`, unrelated Edge present,
heartbeat missing, and authentication `UNVERIFIED`. The setup process launched
once. The collector exited with code 1 in stage `OST launch` with
`TimeoutError`; it did not verify authentication or the ViewPoint panel.
No collector, dedicated-profile Edge process, or heartbeat remains. The
supervisor's cooldown is 30 minutes and its daily start limit is two; no
manual retry or owner login was attempted.

The 07:30 equity task's exit code 2 remains explained by expired OST exports:
last acquisition 30 October and last bars 29 October were rejected by the
four-day freshness guard. It was not rerun or modified.

### PostgreSQL comparison and authority

The bounded read-only comparison found the same 27 public tables and six
migration checksums on both clusters, but separate cluster identifiers and
materially different data. Both contain 10 accounts and 19 source policies.
`5433/trading` contains 5,237 paper records, 112 narratives, 14 audit rows,
and no strategy definitions or worker rows. `55432/trading_local_20261015`
contains 19,061 paper records, 174 narratives, 19 audit rows, four strategy
definitions, 64 strategy references, 10 worker jobs, 12 worker-status rows,
and one reliability source/outcome.

Stored `paper_records.available_at` spans
`2026-10-19T08:11:00.122025Z`–`2026-12-09T10:06:56.526748Z` on 5433 and
`2026-10-05T09:07:06.330504Z`–`2026-12-09T10:06:26.883809Z` on 55432.
`market_narratives.generated_at` spans
`2026-09-18T13:04:15.272248Z`–`2026-12-09T10:37:39.674070Z` on 5433 and
`2026-10-15T12:30:01.750465Z`–`2026-12-03T14:51:32.201457Z` on 55432.
No `observations`, `shadow_decisions`, backtest,
signal, or dedicated position/journal rows exist in these PostgreSQL stores;
there is no PostgreSQL market-data date range to report. Four account IDs
and 4,912 paper-record keys overlap; 325 paper keys are unique to 5433 and
14,149 to 55432; two shared paper records differ in content. Narrative rows
are disjoint, and all 19 shared source-policy IDs differ in content.

The historical dashboard and local RESEARCH/radar lane used 55432; the
calendar/SENS-bridge SHADOW lane uses 5433. The current dashboard now uses
5433 SHADOW. The evidence supports per-lane authority, not replacing or
merging either database. Keep 55432 as the local RESEARCH/radar history and
5433 as the SHADOW/calendar/SENS-bridge store. Neither database was modified.
The separate PostgreSQL 17 endpoint on 5432 remains unclassified after its
configured role was rejected; no further credential attempt was made.

PB01's dashboard and email continue to read the same `PortfolioSnapshotStore`
file. No validated snapshot is present; the existing no-send preview rendered
an unavailable portfolio section, the morning-report task remains Ready, and
no additional/test email was sent. Native futures and PB01 verification remain incomplete.
The database backups, rollback bundle, and task XML exports remain in the
existing local activation directory; the post-change dashboard task XML hash
is recorded above.

Code preservation was verified by normal pushes: operational `master`
`f966eb801edcbcbf4b5b793902ce90b9dcab8af6` and recovery branch
`aae16ff0504e7f0534ac666e0b26ba74d3042280`. Focused supervisor/runtime
checks passed 36 tests, Project B replay/report-store checks passed 13, and
the protected-artifact verifier passed 54/54. The accepted full offline suite
remains 2,483 passed/five skipped; it was not rerun for the narrow installer
idempotence correction. Two actual installer runs produced identical task
XML. No credentials, runtime data, account values, logs, or raw exports were
committed.

## Single next executable task

Inspect the next naturally scheduled supervisor receipt once after its
30-minute cooldown. If the ViewPoint panel is verified, perform one bounded
read-only check of fresh ALSI/ALMI collection and, only if a validated snapshot
already exists, confirm the shared PB01 dashboard/report read. Do not trigger
another manual start, request a login, enable snapshot reading before
validation, send email, or perform broker actions.
