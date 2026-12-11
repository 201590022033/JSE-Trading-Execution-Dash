# Project B M6 acceptance review

## 11 December 2026, Portfolio and morning report follow-up

The [same-day test record](../email_report/PB01_PORTFOLIO_REPAIR_AND_TEST_2026-12-11.md)
documents the delivered report's missing portfolio section, the toolbar fix
and its isolated collector-to-dashboard and email test. The operational
dashboard loaded `e22fbde`. Retained native ALSI and ALMI replay matched the
raw bytes and stored bars. PB01 still requires a verified native portfolio
observation. Overall M6 remains open.

## 11 December 2026, 13:25 SAST - controlled restart and recovery outcome

The final guarded dashboard restart returned `RESTARTED` at loaded revision
`95a6ac8`. `/health` reports `ok`, `SHADOW`, live execution false, exactly one
listener on port 5000, and `localhost:5433/trading`. The operational code and
documentation are selectively promoted on local `master`; no forced restart
was used and no push was made.

The existing collector recovered once to a verified ViewPoint panel with a
fresh heartbeat. Its naturally scheduled ALSI request retained a native
30-minute CSV, SHA-256 `c1f8ef89236a424f2e8c71b1a126b8f50c92d8a506dfd28d9703965eff657ac5`.
The read-only store and replay API agree on the bytes and the latest completed
10:00 UTC bar. The API labels the source `STALE`/`RESEARCH_DATA`, with
`execution_ready=false`; a visual chart inspection was not performed.

ALMI timed out at selection in all three bounded attempts for the same slot.
The one approved maintenance request then exposed a stale handled restore
timeout; the matching request was relaunched once through the supervisor, but
its new process timed out before navigation reached the ViewPoint host. The
current lifecycle is `EXITED` / `VIEWPOINT_PANEL_NOT_VERIFIED`, authentication
unverified and heartbeat missing. The 13:15, 13:20 and 13:25 supervisor ticks
did not relaunch; the task remained `Ready` for its scheduled 13:30 check.
Daily counters remain one automatic attempt, one failed recovery and one
planned maintenance restart. No further start or login was attempted.

The final isolated branch passed **85 focused tests**, **2,583 full offline
tests with five skipped**, and protected-artifact validation **54 checked,
zero failures**. Current code, runtime evidence and limits are in the
[11 December collector restart and selector result](PROJECT_B_COLLECTOR_RESTART_AND_SELECTOR_RECOVERY_RESULT_2026-12-11.md)
and [ADR 0109](../adr/0109-viewpoint-recovery-after-handled-timeout.md).

M6 remains open: stable ALSI/ALMI collection, current equity continuity, native
PB01, formal M3 acceptance and empirical M4 acceptance are unverified.
Manual-only broker submission remains in force.

**Single next executable task:** at the first normal supervisor check on the
next SAST day, inspect startup of the existing dedicated profile. If it reaches
`PANEL_VERIFIED` with a fresh heartbeat, observe one natural 30-minute futures
slot and validate it through raw bytes, read-only storage, replay API and the
visible chart. Do not request another login or manual capture.

## 11 December 2026 - native 30-minute receipt and selector follow-up

At the natural 09:10 SAST futures slot, the ALSI request failed at `verify
selected security` after the existing 15-second chart-identity wait. The
serialized request then captured ALSIMN (ALMI) from the native 30-minute chart
at 09:16:42 SAST. Its raw CSV hash matches the retained 1,113 bytes and the
read-only operational SQLite receipt: 12 source rows, 10 eligible rows, and
one newly completed interval ending at 09:00 SAST. The 09:00-09:30 interval
was incomplete at acquisition. Publication time remains unavailable, delay
is `UNVERIFIED`, live versus delayed status is unknown, and `execution_ready`
is false.

Read-only `/api/project-b/replay` returns HTTP 200 with native 30-minute
source data marked `STALE`; `/project-b` returns HTTP 200. This records the
API source used by the terminal, not a visual chart review. No ALSI receipt,
fresh equity continuity, native PB01 snapshot, M3 formal acceptance, or M4
empirical acceptance was established. Overall M6 remains open.

On a new branch based on `origin/master` `d61d0c1`, the development candidate
extends only the futures selected-security visibility wait from 15 to 30
seconds. Equity remains at 15 seconds; exact search-result selection and the
later exact table-symbol check still gate any export. The focused collector /
Project B suite passed **162 tests**; the full offline suite passed **2,574
tests with five skipped**. No code was promoted, and no operational service,
collector, broker session, or database was restarted or changed.

See the [11 December selector result](PROJECT_B_SELECTOR_WAIT_RESULT_2026-12-11.md).

**Single next executable task:** review this bounded futures wait candidate;
after any controlled release, verify the next naturally scheduled ALSI
request through raw provenance, storage, API, and chart. Do not send another
manual request, ask for another login, or treat the ALMI historical receipt as
live data.

## 10 December 2026 — source interval and acquisition cadence follow-up

This entry supersedes the earlier interval-only description below. The owner
observes ALSI/ALMI candles on an apparent 30-minute ViewPoint publication
cycle. Retained native CSV evidence is five-minute only; publication time,
native 30-minute support, and provider delay are still unverified. The
candidate now defaults to native 30-minute futures requests and a 30-minute
acquisition cycle per instrument while retaining selectable native five-minute
requests. It does not infer publication frequency from repeated acquisitions.

The terminal preserves native five-minute data and allows 5m/15m/30m displays
from that source. Five-minute and aggregated displays keep the existing frozen
five-minute evaluation basis. Native 30-minute captures display as 30m, while
the five-minute frozen rules are marked unavailable on that input. Smaller
timeframes are disabled only when a verified native 30m source is loaded. No
strategy setting changed.

The legacy scheduler issued three same-slot attempts about 46 seconds apart.
The corrected centralized collector serializes ALSI then ALMI, suppresses
duplicate pending requests, uses 30-minute acquisition slots, and limits
same-slot failure retry spacing to five minutes. The prior requests failed in
security selection/search before any CSV download: the extra work did not cause
the selector failures. Click-to-download and download-to-file durations are
now recorded separately from source publication delay.

The current focused suite passed **113 tests**; the isolated integrated
headless Edge journey passed with the retained source-store hash unchanged.
Python compilation, JavaScript syntax, and `git diff --check` passed. The
current operational collector remains exited at session restoration with
authentication unverified and no heartbeat; no new native 30m receipt was
collected. Current equity continuity and PB01 native retrieval remain
unverified. `SHADOW`, PostgreSQL 5433, historical research separation, and
manual-only broker submission remain in force. Overall M6 remains open.

See the [interval/cadence result](PROJECT_B_INTERVAL_CADENCE_RESULT_2026-12-10.md),
[canonical recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md),
and [ADR 0108](../adr/0108-futures-source-interval-and-acquisition-cadence.md).

**Current owner directive (5 December 2026):** [Issue #1](https://github.com/201590022033/JSE-Trading-Execution-Dash/issues/1) supersedes any historical dependency below that blocks implementation on another owner login, CSV, or separate written export gate. The retained native futures data is accepted for development. Live operation and broker terms still need truthful runtime status; no order submission is authorized.

## 10 December 2026 — native ALSI/ALMI interval correction

The owner clarified that ALSI and ALMI are published in ViewPoint at 30-minute
intervals. The former five-minute selector and parser were implementation
assumptions. An isolated candidate now requests and verifies native `30 Min`
futures exports, carries the interval through raw validation, storage and
revision-aware replay, and locks the native futures terminal to 30 minutes.
Accepted legacy five-minute captures remain unchanged and are labelled as
five-minute source data when used for a historical 30-minute display. Equity
collection remains on its existing five-minute path.

The operational SQLite store currently has only five-minute captures for
ALSI/ALMI and no native 30-minute rows. Focused tests passed **89**; the full
offline suite passed **2,557 with five skips**; an isolated headless Edge
journey checked the ALSI/ALMI 30-minute controls and preserved the source-store
hash. Operational `/health` remains `SHADOW`, live execution disabled, and the
running collector remains panel-verified with a fresh heartbeat. This was the pre-maintenance snapshot; the final runtime check appears below. Source publication delay and exact
provider timestamp boundaries remain unverified; no live-data claim is made.
M3/M4 acceptance and overall M6 remain open.

See the [native interval result](PROJECT_B_NATIVE_30M_INTERVAL_RESULT_2026-12-10.md),
[ADR 0106](../adr/0106-native-viewpoint-futures-interval.md), and the
[canonical recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md).

The first controlled maintenance invocation returned `DAILY_ATTEMPT_LIMIT`
before touching the running collector. The healthy owner, fresh heartbeat and
operational dashboard were read-only verified afterward. This exposed that the
automatic two-start budget also gated a deliberate maintenance restart. The
isolated follow-up adds a separate one-per-day planned-maintenance allowance,
preserving the automatic attempt counter, process identity checks, graceful
drain, profile checks and one-launch limit; see [ADR 0107](../adr/0107-bounded-operator-maintenance-restart.md).
The follow-up also covers the observed clean-exit/`RELEASE_TIMEOUT` handoff.
It requires the exact request ID, original collector PID, authenticated panel
state, serve stage, clean exit, empty queue and normal profile checks before
the already-authorized restart can proceed. **91 focused recovery/data-path tests** and **2,559 full offline tests (five
skipped)** pass. The final operational review below records dashboard activation
and the remaining collector authentication blocker.

## 10 December 2026 - final operational review (16:17 SAST)

The interval and maintenance corrections are pushed on the development branch
and fast-forwarded to operational `master` at `7630fadca073c267a3ebed05fa4baaa2b0cb73c1`.
The guarded dashboard restart returned `RESTARTED`; health is `SHADOW`,
`live_execution=false`, port 5000, `localhost:5433/trading`.

The one authorized supervisor launch reused the exact maintenance request but
stopped at `MAINTENANCE_AUTHENTICATION_REQUIRED` while restoring ViewPoint. The
collector is exited with a missing heartbeat; automatic starts remain 2 and
maintenance restarts remain 1. The read-only 30-minute replay API currently
labels ALSI and ALMI as five-minute source data aggregated for a 30-minute
display (14 and 11 eligible five-minute bars, zero native 30-minute bars).
The store hash is unchanged. No native 30-minute receipt is available yet, and
no further sign-in was requested. M3/M4 acceptance and overall M6 remain open.

The 16:20 scheduled supervisor tick returned exit code 2 without another
collector launch; the authentication-required state remains in place.

**Single next executable task:** repair reuse of the existing signed-in
ViewPoint session without asking for another login, then verify one native
30-minute receipt through storage, API and chart.

## 10 December 2026 — controlled takeover release

The owner-authorized recovery candidate passed **2,553 offline tests with five
skips**, a 113-test focused integration group, and an isolated headless Edge
journey covering retained replay and synthetic workflow. The journey had zero
page/console/request/unexpected HTTP/external-network errors, and its retained
futures-store hash did not change. The candidate improves supervisor result
reporting, adds a one-shot recovery control and sanitized lifecycle diagnostics,
and preserves a committed OST authentication page after a navigation timeout.
The exact cause of the earlier `TargetClosedError` remains unproven. The
reviewed candidate is active on operational `master` at
`ca12be520e68e5b8ba7eef4e0e009cba52db5181`, with `SHADOW`, live execution
disabled, `localhost:5433/trading`, and one port-5000 listener. The old master
is retained at the pushed rollback tag
`codex/pre-takeover-master-20261210`.

One CSRF-protected failed-collector recovery was accepted. The owner completed
normal sign-in in the dedicated window. The existing supervisor launched the
collector, which reached `PANEL_VERIFIED` / `serve chart requests` with a fresh
heartbeat. Later checks reported `OWNER_RUNNING`, with no second launch.
Automatic starts remain 2 and operator recoveries are 1.

The existing automatic lane then ingested one `ALSIMN-DEC26.EDM` five-minute
capture as historical research data: 503 rows, 490 eligible, and 13 outside
session. The CSV hash matched its provenance receipt and isolated store record.
The latest source interval started at 14:00 SAST and acquisition was at
14:17:12 SAST. Its source publication delay is unknown and execution readiness
is false; it is not live evidence. All three bounded attempts in each of the
next three automatic slots failed for both registered contracts:
`ALSI-DEC26.EDM` timed out at `verify selected security`, and
`ALSIMN-DEC26.EDM` at `clear security search`.

The scheduled portfolio refresh is `UNAVAILABLE` with no successful snapshot;
PB01 remains unavailable and its consumer stays disabled. No account values
were read in this audit. The same collector remained running with a fresh
heartbeat and no pending requests at the 14:30 supervisor check. The repeated
selector failures mean this does not satisfy current native data acceptance.

The separate takeover report records runtime and branch evidence:
[CODEX_TAKEOVER_AND_INTEGRATION_REPORT_2026-12-10.md](CODEX_TAKEOVER_AND_INTEGRATION_REPORT_2026-12-10.md).
The canonical recovery checkpoint is
[PROJECT_B_RECOVERY_CHECKPOINT.md](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md).

M3 formal foundation acceptance and IT01–IT14 allocation remain open. M4
empirical point-in-time validation remains open. M5's synthetic manual workflow
is verified, but native account/fill validation is unavailable and order
submission stays manual-only. M6 engineering, synthetic browser evidence,
operational deployment, and one authenticated collector cycle are verified;
overall M6 remains open pending dependable current ALSI/ALMI collection, PB01
evidence, and formal M3/M4 gates. No live-data or profitability claim is made.

**Single next executable task:** diagnose and repair the pinned-chart search
and selection timeouts offline using the sanitized failure stages and
integrity-verified native capture. Preserve the automatic retry limit and
source lineage, run focused and full offline suites, then observe a naturally
scheduled slot. Do not request another login, CSV, screenshot, or manual
recapture.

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

## M6 status snapshot before 18:30 SAST (superseded)

The selective integrated candidate is implemented and synthetically verified
in an isolated staging worktree based on operational baseline
`a242c24ed34e2691d238e09270cacf2ac0e763a9`. Its selective release payload is
committed locally as `15155c95cd2ab5983c00aa72da67e104805b48ec` on branch
`project-b-m6-release-candidate-20261209`. The owner-authorized controlled
activation completed on operational `master` at
`c6057e01b1ab0ba300d7d357433836a425664e71`, the payload plus its
documentation-only follow-up. A later owner-authorized runtime reconciliation
is active at `f966eb801edcbcbf4b5b793902ce90b9dcab8af6`; operational master
and the M6 recovery branch were pushed normally. Dashboard activation is
complete, but the single supervisor invocation timed out on the OST
ViewPoint-launcher click after the OST page opened, before authentication or
the ViewPoint panel was verified. The exact failing operation was a
two-second Playwright click on the visible OST ViewPoint
launcher link; a development-only fix now applies the existing keyboard
fallback, with 15 focused recovery tests passing. The fix is not activated.
Overall M6 acceptance remains open pending native verification and the
existing formal acceptance evidence. See the
[activation result](PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md)
and [canonical recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md).

| Area | Evidence | Status and remaining work |
|---|---|---|
| Integrated application | The actual `app.py` dashboard renders the market overview and Strategy Radar, opens the dedicated Project B terminal through its direct navigation link, preserves the legacy paper-fills link, and returns to both workspaces without losing the journal. Project B's PB01 snapshot read now requires the explicit read-only configuration flag, which defaults off. | Integrated synthetic journey passed. This does not establish native account or collector connectivity. |
| Full regression | `scripts/run_tests.py`: **2,483 passed, five skipped**, 185.652 seconds, Python 3.12. The 54-artifact verifier reported **54 checked, zero failures**. The first run exposed one stale template-text assertion; it was corrected to the current label and the final full run passed. | Final offline verification passed; failure-injection log messages are expected test evidence, not test failures. |
| Browser/network behavior | The accepted isolated journey passed as recorded below. A fresh operational headless Edge context also verified swing/Project B navigation, historical chart and controls, empty manual states, and the 12-row matrix. Non-loopback requests were absent; there were no page exceptions or unexpected request failures. Two expected 403s came from the disabled portfolio reader and one expected 404 from an unsaved position detail. | Synthetic and read-only operational checks passed. The first cold matrix computation exceeded the initial wait, then completed; a subsequent request rendered the cached 12 rows. This delay is disclosed in the [activation result](PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md). |
| Retained data | The operational SQLite backup passed integrity/foreign-key checks and exact ordered-row parity for 2,545 bars and 130 capture receipts. Its SHA-256 remains `49aa73f0a31680aab8383e1fbda7c002c0fd7845aa5fa7ee4698badba4dc2371`; the source byte hash differs although logical rows match. | Historical data is available and remains labelled historical; current/live collection is not verified. |
| Native futures | The dashboard rendered retained ALSI/ALMI observations with retained-source labels. The one authorized supervisor invocation correctly ignored unrelated Edge usage and launched the dedicated collector, then timed out clicking the visible OST ViewPoint link (2,000 ms) before authentication or panel verification. A development-only keyboard-fallback correction passed 15 focused tests; it is not operationally activated. No heartbeat or fresh ALSI/ALMI observation is present. | Pending; no manual retry or login. The task is next scheduled for 07:50:50 SAST on 10 December. |
| Native portfolio | No validated operational PB01 snapshot was present. The explicit Project B read-only flag remains disabled and the endpoint returns 403. The no-send morning preview rendered an unavailable portfolio section without account values. | Pending; use only a validated snapshot already produced by the existing authorized provider. |
| Morning report | The existing report rendered in a no-send preview with portfolio unavailable. Its delivery state and existing 08:00 schedule were unchanged; no email was sent. | Compatible with the missing-snapshot state; native portfolio fields remain unverified. |
| Operational activation | The selective payload was activated at `c6057e01b1ab0ba300d7d357433836a425664e71`; the dashboard launcher and supervisor installer follow-up is active at `f966eb801edcbcbf4b5b793902ce90b9dcab8af6`. The existing login task now starts the operational SHADOW launcher. `/health` is 200 with `localhost:5433/trading` and live execution disabled. | Dashboard activation complete. Supervisor task is installed and was invoked once; collector startup ended in an OST `TimeoutError`. No database migration, merge, or direct write was performed; no broker action or additional/test email occurred, and manual-only execution remains. |
| Database/runtime identity | Read-only comparison found the same 27 tables and six migration checksums but materially different records in `5433/trading` and `55432/trading_local_20261015`. The active owner-facing dashboard previously used 55432; calendar/SENS bridge uses 5433. The 16:41 read check found the local learning projection follows 5433 and reports missing research inputs; no dashboard reader to 55432 was found. | Preserve both per-lane stores; 5433 is SHADOW/calendar/SENS-bridge authority and 55432 is local RESEARCH/radar authority. The old 55432 history remains retained but is not exposed by the current local learning projection. Document a narrow read-only research reader; do not merge or write across databases. Full comparison is in the [canonical checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md). |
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
session, collector restart, order action, email send or further operational
promotion:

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

**Single next executable task:** inspect the next naturally scheduled
supervisor receipt once at/after 07:50:50 SAST on 10 December. If the panel is
normally authenticated and verified, perform one bounded read-only check of
fresh ALSI/ALMI observations and, only if a validated snapshot already exists,
verify its shared dashboard/report read. Keep Project B snapshot reading
disabled until validation; do not manually retry or request a login. See the
[operational activation result](PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md).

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
