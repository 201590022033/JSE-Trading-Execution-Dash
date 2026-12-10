# Project B M6 acceptance review

**Current owner directive (5 December 2026):** [Issue #1](https://github.com/201590022033/JSE-Trading-Execution-Dash/issues/1) supersedes any historical dependency below that blocks implementation on another owner login, CSV, or separate written export gate. The retained native futures data is accepted for development. Live operation and broker terms still need truthful runtime status; no order submission is authorized.

## 10 December 2026, 11:41 SAST — retry blocked by daily startup limit

The existing supervisor observed the legacy owner free and launched one normal
collector startup. The new process exited at `OST launch` with
`TargetClosedError` while authentication was `UNVERIFIED`; its startup log
displayed a sign-in prompt. No credentials were entered. The original owner
also exited with `COLLECTOR_ERROR` / `TargetClosedError`, not the required
graceful legacy-exit receipt. The maintenance command was therefore not run.
At the 11:40:40 scheduled invocation, the supervisor recorded
`DAILY_ATTEMPT_LIMIT` and did not launch another process. The collector and
heartbeat remain absent, the UUID queue is empty, and authentication remains
unverified. No authenticated collector is verified.

| Requirement | Status |
|---|---|
| Selective release on operational master | Complete and published at `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`. |
| Corrected collector runtime | Incomplete; scheduled startup ended with `TargetClosedError` before authentication. |
| Native ALSI/ALMI and equity | Incomplete; last futures receipts failed; no fresh successful observations. |
| Native PB01 | Incomplete; `UNAVAILABLE` / `VIEWPOINT_WORKSHEET_STATE_UNKNOWN`. |
| Research inputs | Unavailable after `OST_EXPORTS_EXPIRED`; retained 30 October data is historical. |
| Overall M6 acceptance | Open. |

**Single next executable action:** restore normal authentication once in the
existing dedicated OST/ViewPoint browser profile, without creating a competing
session; then let one existing scheduled supervisor run verify authenticated
startup. Do not run maintenance against the failed lifecycle or change the
schedule.

## 10 December 2026, 11:26 SAST — runtime activation blocked at legacy exit

Operational master is published at
`9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`, but PID 6472 is still running
the pre-promotion `20a7390` code. The latest bounded check found a fresh
heartbeat and one pending UUID request; therefore the collector was not idle
and no transition was attempted. The scheduled supervisor reports the
existing owner running; stored authentication evidence is startup-only.

The installed maintenance route can gracefully drain only a marker-aware
collector. This legacy process cannot observe that marker, and the launcher
has no service stop API. Computer Use access to its dedicated console is
blocked by built-in policy. Sending Ctrl+C through a process-control API
would circumvent that policy; forced termination is prohibited.

| Requirement | Status |
|---|---|
| Selective release on disk and GitHub | Complete at `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`. |
| Collector runtime activation | Pending the owner-controlled console Ctrl+C and existing maintenance command. |
| Native ALSI/ALMI | Incomplete; latest receipts failed at `verify five minute symbol` / `TimeoutError`. |
| Native PB01 | Incomplete; `UNAVAILABLE` / `VIEWPOINT_WORKSHEET_STATE_UNKNOWN`; no account values. |
| Equity, charts and hypothesis consumption | Not verified. |
| Current research inputs | Unavailable after `OST_EXPORTS_EXPIRED`; 30 October remains historical. |
| Overall M6 acceptance | Open. |

**Single next executable action:** after confirming the UUID queue is empty,
the owner must press **Ctrl+C once** in the dedicated PowerShell console for
PID 14968, verify graceful exit and lock/heartbeat release, then run once:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\maintain_viewpoint_collector.ps1
```

## 10 December 2026, 11:03 SAST — native cycle remains blocked by old process

The release is published on operational master at
`9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`; the recovery checkpoint is
published at `0efbcbfdf583ac35c57326621be945cd4576d2a1`. The live collector
was not restarted and is still PID 6472 with pre-promotion `20a7390` code in
memory. At 11:00 the scheduled supervisor reported `OWNER_RUNNING`; at
11:03:40 the heartbeat was fresh and the unresolved UUID queue was empty.

| Requirement | Status |
|---|---|
| Reviewed collector implementation and isolated tests | Complete; 45 focused tests and 54/54 protected artifacts accepted. |
| Selective release on operational disk and GitHub | Complete at `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`. |
| Collector runtime activation | Pending the owner-controlled graceful exit and existing maintenance command. |
| Native futures | Incomplete; both ALSI/ALMI auto receipts failed at `verify five minute symbol` with `TimeoutError`; no completed bars. |
| Native portfolio | Incomplete; latest attempt `UNAVAILABLE` / `VIEWPOINT_WORKSHEET_STATE_UNKNOWN`, with no validated account fields. |
| Research inputs | Unavailable after `OST_EXPORTS_EXPIRED`; 30 October data remains historical. |
| Overall M6 acceptance | Open; runtime activation and native evidence remain outstanding. |

The approved Computer Use path blocks the dedicated PowerShell console. No
input or process control was sent. See the [recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md)
and [collector recovery result](PROJECT_B_M6_COLLECTOR_RECOVERY_RESULT_2026-12-10.md).

**Single next executable action:** at a fresh idle boundary, the owner should
press **Ctrl+C once** in the dedicated PowerShell console for PID 14968,
after confirming no unresolved UUID request. Verify the graceful legacy
exit, absent collector PID/heartbeat, and free owner lock, then run once:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\maintain_viewpoint_collector.ps1
```

## 10 December 2026, 10:58 SAST — release on disk; runtime activation pending

The selective collector payload is promoted to operational `master` at
`9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`; the exact prior `20a7390`
revision is preserved in a verified private Git bundle (SHA-256
`79A60A53020652A56CBF1380C9959DEA09367480ABAD5B61D029DFBBAD9246E8`).
The current collector PID 6472 was not restarted and still has the old
`20a7390` code in memory. Its process chain and idle state were rechecked:
supervisor `OWNER_RUNNING`, fresh heartbeat, owner lock held by the existing
collector, and zero unresolved UUID requests. Authentication remains
verified-at-startup only.

| Requirement | Status |
|---|---|
| Reviewed collector implementation and isolated tests | Complete; 45 focused tests and 54/54 protected artifacts accepted. |
| Selective release on operational disk | Complete at `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`. |
| Collector runtime activation | Pending one graceful legacy exit and the existing maintenance command; no forced termination. |
| Native ALSI/ALMI, equity, chart/hypothesis refresh, PB01 | Incomplete; no fresh verified native observations or validated account snapshot. |
| Current research inputs | Unavailable after `OST_EXPORTS_EXPIRED`; 30 October data remains historical. |
| Overall M6 acceptance | Open; runtime activation and native evidence remain outstanding. |

The approved Computer Use path rejected the PowerShell console under its
built-in safety policy. No process, browser, schedule, database, or broker
action was taken. See the [recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md)
and [collector recovery result](PROJECT_B_M6_COLLECTOR_RECOVERY_RESULT_2026-12-10.md).

**Single next executable action:** the owner should focus the dedicated
PowerShell console for PID 14968 (`setup_viewpoint_collector.ps1`) and press
**Ctrl+C once** at the confirmed idle boundary. After verifying the
`SETUP_INCOMPLETE` legacy-exit lifecycle, absent collector PID and heartbeat,
free lock, and empty unresolved UUID queue, run once from operational master:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\maintain_viewpoint_collector.ps1
```

## 10 December 2026, 10:40 SAST — legacy restart bootstrap

The selective release now includes a tested bootstrap for a collector process
that predates marker-aware maintenance. The supervisor only resumes after a
graceful exit is positively evidenced by the prior authenticated lifecycle,
serving stage, absent process, missing heartbeat and empty unresolved-request
queue; cooldown and daily-start limits still apply. The test suite also
confirms that an unconfirmed exit remains blocked. Final recovery commit
`2f7ee1818c65de3a663a591b04e1c78e57154b25` and candidate commit
`dc311c520ad9166852fd564453e30742b6dec442` passed **45 focused tests** and
**54/54 protected artifacts**.

At 10:40 SAST the live collector was still PID 6472, `PANEL_VERIFIED`, with
fresh heartbeat and zero unresolved requests. Its authentication state was
verified at startup, not re-read during this check. No operational activation
or restart occurred. Fresh native futures/equity observations, chart refresh,
hypothesis consumption, and validated PB01 fields remain unverified. The
retained delayed/unknown ALSIMN capture is not live evidence. Current research
remains missing after `OST_EXPORTS_EXPIRED`. The dedicated collector console
was not available through the approved computer-use path, so no console input
or process control was sent. The operational checkout is still clean at
`20a7390`; the maintenance script is not installed there. **M6 remains open.**

| Requirement | Status |
|---|---|
| Navigation and isolated synthetic browser | Implemented and focused-tested; native UI behavior not yet verified. |
| Legacy owner release and supervised restart | Bootstrap implemented and tested; one graceful legacy-owner exit is still required. |
| Operational activation | Pending; operational revision remains `20a7390`. |
| Native ALSI/ALMI, equity, chart/hypothesis refresh, PB01 | Incomplete; no fresh native data or validated account snapshot. |
| Current research inputs | Unavailable; retained 30 October data remains historical. |
| Overall M6 acceptance | Open; operational and native evidence remain outstanding. |

**Single next executable action:** execute the selective activation
procedure by promoting candidate
`9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`, gracefully releasing the legacy
collector from its dedicated console at an idle boundary, then running the
maintenance script once and verifying its bounded startup result.

## 10 December 2026 — navigation and maintenance correction tested

The isolated recovery candidate now handles the observed search-input
clearing timeout using verified keyboard clearing, confirms the exact
selected symbol before five-minute chart verification, and restores the
identified original worksheet after portfolio navigation. Worksheet
identification falls back to the unique visible configured chart when the
worksheet tabs expose no selected-state metadata. The maintenance handshake
closes request admission, drains requests accepted before maintenance, and
uses the existing supervisor for one restart; it never force-terminates the
collector or signs into OST. **43 focused collector, supervisor and synthetic
browser tests passed.**

At 10:27 SAST the operational owner was still process 6472 with a fresh
heartbeat and `PANEL_VERIFIED`; the 10:24:41 portfolio auto-attempt remained
`UNAVAILABLE` / `VIEWPOINT_WORKSHEET_STATE_UNKNOWN`. Operational code remains
`20a7390`; the new candidate is not yet activated. Native ALSI/ALMI,
equity continuity, a validated portfolio snapshot, chart refresh and
hypothesis consumption remain unverified. Current research remains
unavailable; 30 October retained research is historical only. **M6 remains
open.**

| Requirement | Status |
|---|---|
| Search, contract confirmation and five-minute interval corrections | Implemented and focused-tested in recovery. |
| Worksheet identification, portfolio navigation and restoration | Implemented and synthetic-tested; native verification pending. |
| Graceful collector maintenance and request admission/drain | Implemented and tested; operational activation pending. |
| Native futures/equity and PB01 | Incomplete; no fresh verified native observations or labelled snapshot. |
| Current research inputs | Unavailable; scheduled source returned `OST_EXPORTS_EXPIRED`. |
| Overall M6 acceptance | Open; operational activation and native evidence remain outstanding. |

**Single next executable action:** selectively activate the reviewed payload
on the `20a7390` baseline through the new maintenance command, then inspect one
bounded native futures/portfolio cycle.

## 10 December 2026 — native collector recovery status

The existing collector is still the single live owner: supervisor `OWNER_RUNNING`,
heartbeat `FRESH`, lifecycle `PANEL_VERIFIED`. The latest request receipt reports
both ALSI and ALSIMN unavailable. One ALSIMN five-minute capture was persisted
today, but its source interval ended 14m46s before acquisition and its receipt
labels live-versus-delayed status unknown and `execution_ready=false`. There is
no current-day ALSI capture or equity cache row; subsequent futures requests
failed. The shared PB01 snapshot is `UNAVAILABLE` because worksheet selection
is unknown. No native account fields are validated.

A targeted futures correction now selects five-minute periodicity before
verification when the requested chart is not visible; the collector test module
passes 19/19. It is not deployed because the supervisor correctly refuses to
start over the current owner and provides no stop/reload action. Current research
remains unavailable: the daily producer returned `OST_EXPORTS_EXPIRED`, while
the 30 October retained dataset remains historical.

| Requirement | Status |
|---|---|
| Daily local research handoff | Implemented and previously activated; no fresh eligible input has reached it. |
| Futures interval correction | Implemented and 19 focused tests pass on the recovery branch; operational activation pending owner-lock release. |
| Current ALSI/ALMI collection | Incomplete; one delayed/unknown-status ALSIMN research capture only; current ALSI and subsequent collections absent. |
| Equity collection continuity | Incomplete; no current-day rows in the local intraday cache. |
| Dashboard chart refresh / hypothesis consumption | Not verified from current persisted observations. |
| Native PB01 / actual account sizing | Incomplete; shared snapshot unavailable due unknown worksheet state. |
| Current research inputs | Unavailable; 30 October history remains explicitly historical. |
| Overall M6 acceptance | Open; native operation and formal existing acceptance requirements remain incomplete. |

**Single next executable action:** once the current dedicated collector owner lock clears without interrupting its session, selectively deploy the tested recovery revision and use the existing supervisor once, then verify one bounded request cycle.

## 10 December 2026 — local research handoff status

The 07:30 local data producer is now wired, via an opt-in bounded loopback
handoff, to the existing authenticated operational ingestion endpoint. The
producer correction is deployed at operational commit
`20a7390400f1abb7a364fbfc366d3ef45aa81b6c`; the dashboard was restarted
through its existing guarded helper and verified healthy in `SHADOW` on
`5433/trading`. The 47 focused tests passed. The protected frozen-terminal
check exited successfully, with the frozen source-store hash unchanged and
its temporary synthetic state removed.

This does not establish fresh data: the 10 December 07:30:30 task returned
`OST_EXPORTS_EXPIRED` before the new route was activated, and operational
research remains `MISSING`. Retained 55432 research is still historical,
not current. The 07:50:50 supervisor task returned `0`, but collector
authentication remains unverified and heartbeat missing. No current
ALSI/ALMI, equity, hypothesis-consumption, native PB01, or actual-account
fields are verified. The 08:00 report was sent at its normal schedule with
no shared portfolio snapshot; no extra email was sent. The report remains
compatible with the missing-snapshot state.
The 07:58 priority is internal to the collector and was not verified as
executed. Dashboard and report share `PortfolioSnapshotStore`; its absence
was handled as unavailable without blocking the scheduled report.

| Requirement | Status |
|---|---|
| Handoff implementation and operational activation | Complete; operational commit `20a7390`. |
| Synthetic and protected verification | Complete; 47 focused tests passed; protected check exited 0 with unchanged source-store hash. |
| Current research inputs | Unavailable; no post-activation eligible dataset has been accepted. |
| Native futures and equity collection | Incomplete; collector authentication and heartbeat are unverified/missing. |
| Native PB01 portfolio and actual-account sizing | Incomplete; no validated shared snapshot or broker-labelled fields. |
| Dashboard and morning-report compatibility | Dashboard healthy; scheduled report delivered with portfolio unavailable; no duplicate email. |
| Overall M6 acceptance | Open; existing native verification and formal M3/M4 acceptance remain outstanding. |

The detailed [10 December handoff result](../changes/2026-12-10-local-research-handoff.md)
and [canonical recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md)
record the runtime evidence and limitations.

**Single next executable action:** inspect one receipt after the next natural
07:30 producer run and confirm whether fresh validated data reached the
operational research projection; do not manually rerun it.

## 9 December 2026, 19:20 SAST — scheduled-flow pre-run status

The 10 December 07:30:30 refresh, 07:50:50 supervisor and 08:00 report
receipts are not yet available. All three scheduled tasks remain `Ready`.
The 9 December report completed (`SENT`, task result `0`). The PB01 snapshot
is absent at the time of this check, and the existing report source returns an
unavailable portfolio section when no snapshot is present; the delivery
receipt does not verify native portfolio fields. No additional report or
preview was produced.

Current runtime checks show the deployed dashboard healthy at
`9dcc6afcd7eeb470fc0de8684d6b71bf23ef7d63`, `SHADOW`, and `5433/trading`.
The collector is `EXITED` with authentication `UNVERIFIED` and heartbeat
`MISSING`; the shared portfolio snapshot does not exist. The implemented
07:58 portfolio priority is internal to the serialized collector and is not
a separate Task Scheduler entry. Its operational execution remains
unverified.

The legacy 07:30 task remains installed in `trading-system-complete`, but its
9 December result `2` means `OST_EXPORTS_EXPIRED`. Its installer deliberately
removes the remote `--upload` option, whose configured endpoint is Railway.
The task is a local-only producer, not an established operational-dashboard
feed; its only saved OST dataset was observed 30 October. Operational
`5433/trading` reports no current swing dataset, while the retained 55432
projection's latest dataset remains observed 30 October and labelled
historical, not current. Do not re-enable the external upload,
redirect the task, or write to the read-only history. No data-flow code was
changed because no fresh eligible dataset or configured local handoff was
available to verify.

| Area | Status at 19:20 SAST |
|---|---|
| Implementation / operational dashboard | The accepted code remains deployed at `9dcc6af`; dashboard health, SHADOW mode and operational database identity are verified. No new code was changed. |
| Scheduled morning report | 9 December delivery receipt is `SENT`; the 10 December receipt is future. No duplicate email or extra preview was created. |
| Daily research refresh | The task remains scheduled, but its latest run returned `OST_EXPORTS_EXPIRED`; no current research input is available. |
| Native collector / market data | Collector exited, authentication unverified, heartbeat missing. No fresh ALSI/ALMI, equity, chart refresh or hypothesis consumption is claimed. |
| PB01 | Snapshot absent; no native account, balance, position, order or P&L values verified. |
| Overall M6 acceptance | Open; native verification and formal M3/M4 acceptance remain incomplete. |

**Single next executable action:** after the 10 December scheduled runs,
inspect one bounded set of receipts; if normal authentication and a validated
snapshot are present, verify native futures/equity persistence and the shared
dashboard/report read path without restarting the collector or sending email.

## 9 December 2026, 18:30 SAST — current targeted-release status

The accepted OST launcher fallback, the read-only reader for
`55432/trading_local_20261015`, and the dashboard restart control are deployed
on operational `master` at `9dcc6afcd7eeb470fc0de8684d6b71bf23ef7d63`.
The running dashboard reports that loaded revision, `SHADOW`, live execution
disabled, and operational database `localhost:5433/trading`. The existing
startup task restarted the dashboard once; its task result is `0`. Its future
restart preflight is verified with `-WhatIf`; the authenticated graceful
shutdown path is covered by five focused tests, including a real local
Werkzeug-server shutdown test.

The deployed learning projection reads the retained database successfully
with explicit read-only provenance. Its newest retained dataset is observed
`2026-10-30T05:30:03Z` and is labelled `HISTORICAL_NOT_CURRENT`; current
research inputs remain `UNAVAILABLE`. The existing daily local refresh task
last ran on 9 December at 07:30:30 and returned result `2`
(`OST_EXPORTS_EXPIRED`). Its scheduled action does not include `--upload`, and
the stale-OST path deliberately does not upload. The 55432 reader has no
refresh/write path; neither database was changed.

| Area | Current status |
|---|---|
| Implementation and operational deployment | Complete for the accepted collector fallback, retained-research reader, and dashboard-only restart control at `9dcc6af`. |
| Synthetic verification | Prior M6 browser journey remains accepted. Five focused restart-control tests passed; the live `-WhatIf` preflight left the listener unchanged. This does not verify native broker connectivity. |
| Historical research access | Available from the intended read-only 55432 source, but historical only; observed 30 October and not current. |
| Daily research refresh | Existing 07:30 task is preserved; last result was `OST_EXPORTS_EXPIRED`. No current observations are claimed. |
| Native futures/equity | Not verified. No current broker authentication, collector heartbeat, or fresh ALSI/ALMI/equity persistence was established; no collector restart was attempted. |
| Native PB01 | Not verified. No validated snapshot/read was established in this task; keep the explicit snapshot-read gate disabled. |
| Schedules and execution boundary | Supervisor remains scheduled for 07:50:50 and the report for 08:00 on 10 December. No email or broker action occurred; submission remains manual-only. |
| Overall M6 acceptance | Open pending native evidence and the existing formal M3/M4 acceptance; this release does not establish profitability or live operation. |

The 54 protected-artifact result and earlier 41 focused tests remain accepted
evidence and were not repeated. The detailed restart procedure and rollback
reference are in the [integrated release procedure](PROJECT_B_M6_INTEGRATED_RELEASE_PROCEDURE_2026-12-09.md)
and [operational activation result](PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md).

**Single next executable action:** after the 10 December scheduled 07:30
research refresh and 07:50:50 supervisor invocation, inspect one bounded set
of receipts; if normal authentication succeeds, verify fresh ALSI/ALMI and
equity persistence, and inspect PB01 only if a validated shared snapshot
already exists. Do not manually rerun tasks or request another login.

## 9 December 2026, 18:00 SAST — targeted recovery follow-up

The recovery branch now contains the tested OST startup fallback and the
separate, forced-read-only reader for retained swing research on
`55432/trading_local_20261015`. Operational `DATABASE_URL` remains on
`5433/trading`; the two stores are not merged and no cross-database writes or
migrations are introduced. A live read-only projection retrieved the retained
dataset as `LOCAL_DATA_RECEIVED` / `HISTORICAL_NOT_CURRENT`, observed
30 October 2026. Its current-input state remains `UNAVAILABLE` because the
saved receipts are stale, and the latest run has no completed valid samples.
Historical availability is not live collection or forecasting evidence.

The six focused modules passed **41/41**; Python compilation and
`git diff --check` passed; protected artifacts passed **54/54**. Code commit
`dedd01db7974ccbaa1d9b35f90115f4b8178fd43` is pushed to the existing
recovery branch. Operational code deployment is **not complete**: the
dashboard is healthy in `SHADOW` on 5433, but an Edge client was connected
during the release window and Windows rejected both targeted graceful
console-group signals. No operational files, processes, databases or task
definitions were changed. The `JSE ViewPoint Collector Supervisor` remains
scheduled for 07:50 SAST and `JSE Dash Morning Report` for 08:00 SAST.

Native futures/equity collection, current broker authentication and PB01
retrieval remain unverified. M6 acceptance remains open pending native
verification and formal M3/M4 evidence. See the [targeted recovery
result](PROJECT_B_M6_TARGETED_SUPERVISOR_RECOVERY_RESULT_2026-12-09.md) and
[canonical recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md).

## M6 status snapshot before 18:30 SAST (superseded)

The selective integrated candidate is implemented and synthetically verified
in an isolated staging worktree based on operational baseline
`a242c24ed34e2691d238e09270cacf2ac0e763a9`. Its selective release payload is
committed locally as `15155c95cd2ab5983c00aa72da67e104805b48ec` on branch
`project-b-m6-release-candidate-20261209`. The owner-authorized controlled
activation completed on operational `master` at
`c6057e01b1ab0ba300d7d357433836a425664e71`, the payload plus its
documentation-only follow-up. No push was made. Operational activation is
complete; overall M6 acceptance remains open pending native verification and
the existing formal acceptance evidence. See the
[activation result](PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md).

### Runtime ownership follow-up — 9 December 2026

Read-only tracing found the active port-5000 dashboard running from the
operational source checkout but configured for `RESEARCH` and PostgreSQL port
55432; the documented operational launcher uses `SHADOW` and port 5433.
These clusters have distinct data lineages and remain untouched. The isolated
M6 recovery branch adds loopback-only sanitized runtime diagnostics and
fail-closed local-launcher identity checks; **this follow-up has not been
operationally activated**. It is preserved by commit
`4d15d3bc37f1f4d9ec8391b374e82c7e2fd1050f` on the existing
`project-b-m6-targeted-recovery-20261209` development branch. Focused
health/launcher regressions passed 22/22,
and Python compilation plus `git diff --check` passed. The protected frozen
terminal check could not run because its accepted read-only futures store is
absent from the isolated checkout; earlier 54/54 protected evidence remains
historical. Native futures and PB01 collection remain unverified. See the
[targeted recovery result](PROJECT_B_M6_TARGETED_SUPERVISOR_RECOVERY_RESULT_2026-12-09.md).

| Area | Evidence | Status and remaining work |
|---|---|---|
| Integrated application | The actual `app.py` dashboard renders the market overview and Strategy Radar, opens the dedicated Project B terminal through its direct navigation link, preserves the legacy paper-fills link, and returns to both workspaces without losing the journal. Project B's PB01 snapshot read now requires the explicit read-only configuration flag, which defaults off. | Integrated synthetic journey passed. This does not establish native account or collector connectivity. |
| Full regression | `scripts/run_tests.py`: **2,483 passed, five skipped**, 185.652 seconds, Python 3.12. The 54-artifact verifier reported **54 checked, zero failures**. The first run exposed one stale template-text assertion; it was corrected to the current label and the final full run passed. | Final offline verification passed; failure-injection log messages are expected test evidence, not test failures. |
| Browser/network behavior | The accepted isolated journey passed as recorded below. A fresh operational headless Edge context also verified swing/Project B navigation, historical chart and controls, empty manual states, and the 12-row matrix. Non-loopback requests were absent; there were no page exceptions or unexpected request failures. Two expected 403s came from the disabled portfolio reader and one expected 404 from an unsaved position detail. | Synthetic and read-only operational checks passed. The first cold matrix computation exceeded the initial wait, then completed; a subsequent request rendered the cached 12 rows. This delay is disclosed in the [activation result](PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md). |
| Retained data | The operational SQLite backup passed integrity/foreign-key checks and exact ordered-row parity for 2,545 bars and 130 capture receipts. Its SHA-256 remains `49aa73f0a31680aab8383e1fbda7c002c0fd7845aa5fa7ee4698badba4dc2371`; the source byte hash differs although logical rows match. | Historical data is available and remains labelled historical; current/live collection is not verified. |
| Native futures | The dashboard rendered retained ALSI/ALMI observations with retained-source labels. No current five-minute collection, acquisition clock or live/delayed status was verified through the existing collector. | Pending; do not start or restart the collector or request another login. |
| Native portfolio | No validated operational PB01 snapshot was present. The explicit Project B read-only flag remains disabled and the endpoint returns 403. The no-send morning preview rendered an unavailable portfolio section without account values. | Pending; use only a validated snapshot already produced by the existing authorized provider. |
| Morning report | The existing report rendered in a no-send preview with portfolio unavailable. Its delivery state and existing 08:00 schedule were unchanged; no email was sent. | Compatible with the missing-snapshot state; native portfolio fields remain unverified. |
| Operational activation | The selective payload was activated on operational `master` at `c6057e01b1ab0ba300d7d357433836a425664e71` after verified backups and a controlled dashboard transition. Health returned 200 with PostgreSQL `AVAILABLE`, `SHADOW` mode and live execution disabled. PostgreSQL services remained running; the monitor lease and scheduled tasks remained present. | Complete. No push, broker action, email send, collector restart, profile change or operational promotion outside the authorized activation occurred. Rollback reference and receipts are in the [activation result](PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md). |
| M3 foundation | Formal acceptance criteria and IT01–IT14 allocation were not recovered. | Open; no substitute criteria have been invented. Current source/entitlement, account terms and runtime verification remain distinct. |
| M4 research | Retained-data replay, frozen evaluation and summary matrix are implemented and integrated. No adequate prospective or out-of-sample performance evidence exists. | Engineering evidence does not establish research acceptance, point-in-time accuracy, profitability or a trading edge. |
| M5 assisted manual workflow | Informational worksheet, owner-entered fills, reconciliation, monitoring, manual closing, journal, local alerts and dated public references are implemented and synthetically exercised. | Authorized engineering scope complete; native broker verification remains pending, while operational activation is complete. |

### Functional acceptance journey to retain for M6

Use the existing Project B terminal and isolated fixtures. Verify the already
authorized workflow end to end:

1. Select retained ALSI/ALMI observations, frozen hypothesis and replay mode;
   preserve signal/unavailable distinctions and source/capture clocks.
2. Display rationale, entry conditions, research sizing and the informational
   worksheet with its assumptions and missing-term warnings; confirm it does
   not populate or submit a broker ticket.
3. Record an owner-entered fill and verify duplicate protection, persistence,
   partial/full manual closes, remaining quantity and final journal.
4. Compare against fresh, stale, unavailable, partial and confirmed-empty
   synthetic portfolio/order snapshots. Verify exact identity matching,
   discrepancies, protective-order state, source timestamp/freshness, and no
   silent overwrite or inferred closure.
5. Verify local alert deduplication and no claim that a level crossing
   executed a stop/target; verify persistence after browser refresh and a fresh
   isolated application instance.
6. Run focused regression and protected-artifact checks. Keep the retained
   store hash unchanged and verify that no broker mutation or external
   notification path is used.

The consolidated integrated journey and release results are in the
[M6 candidate result](PROJECT_B_M6_RELEASE_CANDIDATE_RESULT_2026-12-09.md);
the M5 work package remains recorded in the
[M5 completion report](../project_b/recovery/PROJECT_B_M5_MANUAL_ASSISTANCE_COMPLETION_RESULT_2026-12-08.md).

### Native runtime checks still required for native verification

These are not claimed complete and do not authorize a new login, competing
session, collector restart, order action, email send or operational promotion:

1. Through the existing authorized serialized collector and controlled
   read-only interface, verify the selected account identity and labelled
   balance/cash, positions, working orders/protective levels, source and
   retrieval timestamps. Preserve explicit unavailable, partial and stale
   states.
2. Confirm one collector-produced snapshot is consumed by the Project B
   reconciliation and existing portfolio/report readers without creating a
   second source/database; verify collection failure does not block the
   existing morning report, using a no-send preview only.
3. Compare exact account, contract, direction, stable position/fill identity,
   quantities, entry price, broker-reported price/P&L and working orders.
   Record mismatches without importing or overwriting owner-entered values.
4. Verify current contract tick/multiplier/expiry and account-specific margin,
   fees, applicable taxes and costs against authoritative dated terms. Keep
   actual-account sizing unavailable wherever a required term remains unknown.
5. Confirm the manual-only boundary, source freshness and discrepancy display
   in the authorized runtime. Do not send, prepare, amend, cancel or change an
   order or protective stop. Operational activation is complete; it does not
   enable native snapshot reading or establish native connectivity.

**Single next executable task:** when the existing authorized collector and
normal market session permit, perform one bounded read-only verification of
fresh ALSI/ALMI five-minute collection and, only if already available, the
validated shared PB01 snapshot. Keep Project B snapshot reading disabled until
the snapshot is validated. Do not request another login or start/restart a
collector. See the [operational activation result](PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md).

Earlier 30 November test totals and the 8 December manual-workflow evidence
below remain historical work-package records, not the current integrated
release-candidate verification.

## Functional recovery continuation — 3 December 2026

M6 remains active for local integration review; overall Project B acceptance
remains pending. In the isolated development worktree a distinct
/project-b synthetic-replay terminal was added and visually exercised in
Edge. The tested journey covers fixture selection, 5m/15m/30m candles,
indicators, crosshair and drawings, existing causal hypothesis evaluation,
exact-time ALSI confirmation, fail-closed contract sizing, a synthetic
trailing-stop/target lifecycle, local simulated reporting, and return to the
swing workspace. This is UI and synthetic-fixture evidence only; it is not
live or historical ALMI/ALSI data, a futures data integration, empirical
backtesting, broker execution or M3 acceptance.

The focused Project B suite passed 22 tests; the full offline suite passed
2,351 tests with five skips; protected artifacts passed 54/54. The reproducible
journey and screenshots are recorded under runtime/project-b-audit/; the
canonical functional recovery checkpoint is
docs/project_b/PROJECT_B_FUNCTIONAL_RECOVERY.md.

The development-only changes are uncommitted and were not promoted. M3 formal
foundation acceptance and current account/data/contract/cost evidence remain
open; M4 empirical research remains gated; M5 remains partial pending genuine
manual fill reconciliation. No order was sent.
