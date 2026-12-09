# Project B M6 acceptance review

**Current owner directive (5 December 2026):** [Issue #1](https://github.com/201590022033/JSE-Trading-Execution-Dash/issues/1) supersedes any historical dependency below that blocks implementation on another owner login, CSV, or separate written export gate. The retained native futures data is accepted for development. Live operation and broker terms still need truthful runtime status; no order submission is authorized.

## Current preservation and activation status — 9 December 2026, 14:16 SAST

The operational release remains at `e2adb0cd0ac40afecca89890a9de6bab704ea69c`.
GitHub preservation is separate: the operational `master` fast-forward and
annotated checkpoint tag are published, as are the existing `development`
branch (`9252b444b72e3feb424ab49dc91e20c8f8b5ea10`) and the M6 release
candidate (`c6057e01b1ab0ba300d7d357433836a425664e71`). Targeted supervisor
recovery code and documentation are published on
`project-b-m6-targeted-recovery-20261209` at
`1419d85251d361fe3e5e0114be441ac98a480b3d`.

The port 5000 listener uses the operational source checkout, but its runtime
is not verified as operational: it reports `APP_MODE=RESEARCH` and uses
`127.0.0.1:55432/trading_local_20261015`; the documented operational launcher
uses `APP_MODE=SHADOW` and `localhost:5433/trading`. No live service/task owner
or graceful stop procedure was identified, so the process was left untouched.
The installed supervisor task remains Ready but has not run. Native futures
collection, successful equity collection and a native PB01 snapshot remain
unverified; the Project B portfolio reader remains disabled. No orders,
account changes or additional email sends occurred.

See the
[targeted supervisor recovery result](https://github.com/201590022033/JSE-Trading-Execution-Dash/blob/project-b-m6-targeted-recovery-20261209/docs/m6/PROJECT_B_M6_TARGETED_SUPERVISOR_RECOVERY_RESULT_2026-12-09.md)
and [canonical recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md).

**Single next executable task:** establish the authorized process owner and
graceful-stop/restart command for port 5000, then transition to the documented
operational launcher/configuration before activating the prepared supervisor
correction.

## Targeted recovery release preparation — 9 December 2026, 09:54 SAST

This is the preparation-time snapshot; the later operational activation and
current next action are recorded below.

The operational baseline remains `f37b4e859d44bb31734227c805c3793554ce956a`.
The tested candidate is locally committed as
`e2adb0cd0ac40afecca89890a9de6bab704ea69c`; it is not operationally
activated. The operational futures manifest was backed up and corrected to
the operational audit store. Its backup hash is
`445658A31632D0058DD64974B77BB6E7ACCB54CD13FD73A11E6B6FE3B25D9082`.

The candidate adds bounded automatic startup/supervision through the
existing collector owner and fixes the final completed derivatives candle's
20-second scheduling grace. Targeted results: 53 tests passed, 54 protected
artifacts verified, Python compilation, PowerShell installer parsing and
diff checks passed. The accepted full
regression evidence (2,483 passed, five skipped) was retained without rerun.

At the latest operational check, the dashboard and Edge remained active;
the collector heartbeat and supervisor scheduled task were absent. The
candidate was not copied into operation and the installer was not run because
that would cross the safe session transition boundary. No fresh futures,
automatic refresh or native PB01 snapshot is verified. The morning report
remains sent; no additional email or broker action occurred. See the
[targeted recovery result](PROJECT_B_M6_OPERATIONAL_RECOVERY_RESULT_2026-12-09.md)
and [canonical recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md).

**Historical next action at 09:54 SAST:** activate the candidate and install
its supervisor after a safe transition. That activation was completed at
10:28 SAST; the current next action is recorded in the update below.

## Recovery candidate activation — 9 December 2026, 10:28 SAST

The exact authorized recovery commit
`e2adb0cd0ac40afecca89890a9de6bab704ea69c` is active on operational
`master`; its worktree is clean. Verified rollback references are the
pre-activation Git bundle and consistent SQLite backup recorded in the
[operational recovery result](PROJECT_B_M6_OPERATIONAL_RECOVERY_RESULT_2026-12-09.md).
The corrected futures manifest still targets the operational audit store.

The operational dashboard and existing monitor are healthy after the
controlled dashboard restart. The `JSE ViewPoint Collector Supervisor` task
is registered and Ready for 07:50 SAST, repeating every five minutes. It has
not run; no collector heartbeat or native collection was produced. The
prepared installer failed because its daily trigger has no nested repetition
object; the equivalent task was registered using a Task Scheduler CIM
repetition pattern. The source installer remains defective, and its
supervisor still blocks on any Edge process. A visible Personal-profile
Online Trading window remains an unverified competing-session dependency;
no collector was started and the unrelated DeRoux Edge window was left open.

No native ALSI/ALMI cycle, automatic refresh or native PB01 snapshot is
verified. The Project B portfolio reader remains disabled. The 9 December
08:00 report receipt remains `SENT` and was not resent. The existing equity
task remains Ready, but its 07:30 run returned exit code `2` before this
activation, so current equity collection is not confirmed. Accepted evidence
remains 53 focused tests, 54 protected artifacts and the earlier full suite
of 2,483 passed/five skipped; no unchanged suite was repeated. Manual-only
broker execution remains in force.

**Single next executable task:** inspect the first scheduled supervisor
receipt on 10 December at 07:50 SAST. If it safely launches after the
specific Personal broker session is relinquished, verify one bounded native
cycle; if blocked, record that one reason without retrying or closing
unrelated Edge windows. Keep Project B portfolio reading disabled until a
validated snapshot exists.

## Initial M6 operational recovery status — 9 December 2026, 08:54 SAST

The owner-authorized release payload
`15155c95cd2ab5983c00aa72da67e104805b48ec` remains active at operational
HEAD `f37b4e859d44bb31734227c805c3793554ce956a`. Engineering implementation,
integrated synthetic verification and operational activation remain complete;
this recovery package changes development code and documentation only.

At 08:54 SAST the operational monitor was enabled at 300 seconds, had a valid
lease and no recorded error, but reported `CLOSED` under its 09:00-17:00 cash
session. The ViewPoint collector owner and queue heartbeat were absent. Its
documented startup is manual, with no scheduled relaunch; the last log records
UI timeouts but no explicit exit reason. The currently online Edge ViewPoint
page is in the separate `Personal` profile, not the dedicated collector
profile, so no competing browser owner was started. The operational futures
target manifest points its isolated store path into the development checkout;
the existing operational code would accept that cross-checkout target. No
futures write occurred because the owner was absent.

The tested development patch now schedules only within the reviewed
08:30-17:30 derivatives session and fails closed with an explicit diagnostic
when the configured futures store belongs to another Git checkout. It also
caches immutable observation versions/provenance and bar record IDs. The
operational manifest and code were not changed or promoted. The operational
store remains unchanged; no fresh ALSI/ALMI cycle or automatic refresh was
verified. The last retained statuses remain historical ALSI and
capture-review-required ALMI. The native PB01 snapshot and portfolio auto
receipt are absent, and the Project B snapshot reader remains disabled.

A read-only inspection confirmed the 9 December 08:00 email receipt is
`SENT`; no report was resent. The existing operational PB01 and email
architecture were not changed. The 8 December retained ALMI captures omit
the 08:40 SAST interval between 08:35 and 08:45; this is a real retained-data
gap, but the available capture evidence cannot distinguish no source row from
an export omission. No candle was fabricated and the legitimate contiguous
session-prefix requirement was retained.

On one consistent copy of operational SQLite, the cold evaluation took
20.937 seconds after the targeted cache optimization, compared with the
previously observed cold request exceeding 90 seconds. Its deterministic
result digest was unchanged by the optimization; the source copy was not
modified. A separate local threaded-server check returned a chart GET in
21 ms and a manual-position GET in 3 ms while the cold matrix GET completed
in 21.312 seconds. The broader accepted regression remains 2,483 passed,
five skipped, with 54 protected checks passed; it was not repeated. The
targeted recovery suite passed 51 tests. Details and limitations are in the
[operational recovery result](PROJECT_B_M6_OPERATIONAL_RECOVERY_RESULT_2026-12-09.md)
and the prior [native operational verification report](PROJECT_B_M6_NATIVE_OPERATIONAL_VERIFICATION_RESULT_2026-12-09.md).

Native futures and PB01 verification remain incomplete. Actual-account sizing
is not ready; empirical strategy performance is not validated; formal M3/M4
acceptance remains open. Manual-only broker execution remains enforced.

The 08:54 next action to correct the operational manifest was completed at
09:40 SAST. The current next action is recorded in the targeted recovery
update at the top of this document.

## M6 candidate-preparation baseline — 9 December 2026

The following candidate-preparation snapshot is retained as historical
context; its activation status and next action have been superseded by the
current status above.

The selective integrated candidate is implemented and synthetically verified
in an isolated staging worktree based on operational baseline
`a242c24ed34e2691d238e09270cacf2ac0e763a9`. Its selective release payload is
committed locally as `15155c95cd2ab5983c00aa72da67e104805b48ec` on branch
`project-b-m6-release-candidate-20261209`. This is not formal M6 acceptance,
native verification or operational activation at candidate-preparation
close. The owner later authorized and completed activation; a separate
documentation-only handoff records the final release identifier.

| Area | Evidence | Status and remaining work |
|---|---|---|
| Integrated application | The actual `app.py` dashboard renders the market overview and Strategy Radar, opens the dedicated Project B terminal through its direct navigation link, preserves the legacy paper-fills link, and returns to both workspaces without losing the journal. Project B's PB01 snapshot read now requires the explicit read-only configuration flag, which defaults off. | Integrated synthetic journey passed. This does not establish native account or collector connectivity. |
| Full regression | `scripts/run_tests.py`: **2,483 passed, five skipped**, 185.652 seconds, Python 3.12. The 54-artifact verifier reported **54 checked, zero failures**. The first run exposed one stale template-text assertion; it was corrected to the current label and the final full run passed. | Final offline verification passed; failure-injection log messages are expected test evidence, not test failures. |
| Browser/network behavior | Fresh headless Edge, isolated SQLite and snapshot, browser requests blocked from non-loopback hosts. Zero page errors, unexpected console errors, unexpected HTTP errors, unexpected request failures or external requests. Five expected synthetic 404s and two explicit `UNAVAILABLE` 503 responses from the intentionally empty isolated swing-report summary were recorded. Fifteen `ERR_ABORTED` local requests happened only during explicit full-page navigation/refresh. | Passed with all expected fixture, unavailable-state and navigation-cancellation events classified and retained. |
| Retained data | Candidate SQLite backup passed `PRAGMA integrity_check`; ordered columns/rows match the source across 2,545 retained bars and 130 capture receipts. Candidate file SHA-256 is `49aa73f0a31680aab8383e1fbda7c002c0fd7845aa5fa7ee4698badba4dc2371`; source SHA-256 remains `63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`. Browser journey left candidate hash unchanged. The ignored runtime database is not part of the Git commit. | Data parity verified; prepare/restore runtime data separately under the release procedure. |
| Native broker | No native ViewPoint/OST account or operational snapshot was read. The PB01 release record still reports native portfolio collection unverified and the operational collector not portfolio-enabled/authenticated for this capability. | Pending; do not start a competing session or collector. Keep the Project B snapshot flag off until an already authorized provider yields a validated snapshot. |
| Operational activation | Candidate branch is isolated and based on operational master at the recorded baseline. Operational master remains clean at that commit; no service, scheduler, profile, database, email or broker state was changed. | Not performed; no push, merge, or promotion. |
| M3 foundation | Formal acceptance criteria and IT01–IT14 allocation were not recovered. | Open; no substitute criteria have been invented. Current source/entitlement, account terms and runtime verification remain distinct. |
| M4 research | Retained-data replay, frozen evaluation and summary matrix are implemented and integrated. No adequate prospective or out-of-sample performance evidence exists. | Engineering evidence does not establish research acceptance, point-in-time accuracy, profitability or a trading edge. |
| M5 assisted manual workflow | Informational worksheet, owner-entered fills, reconciliation, monitoring, manual closing, journal, local alerts and dated public references are implemented and synthetically exercised. | Authorized engineering scope complete; native broker verification and operational activation remain separate. |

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

### Native runtime checks still required for eventual operational review

These checks remain incomplete. The current GO authorizes only the targeted
recovery candidate after a safe transition; it does not authorize a competing
session, order action, account mutation or additional email send:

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
   order or protective stop. Operational activation is complete; these native
   checks and the existing governance requirements remain separate.

**Historical next action at candidate-preparation close:** controlled
operational activation was subsequently completed. See the [operational
activation result](../../../JSE-Trading-Execution-Dash/docs/m6/PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md)
and the current [native operational verification report](PROJECT_B_M6_NATIVE_OPERATIONAL_VERIFICATION_RESULT_2026-12-09.md).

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
