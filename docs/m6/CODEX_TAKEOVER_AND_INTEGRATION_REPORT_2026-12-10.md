# Codex takeover and integration report — 10 December 2026

## Outcome

This report reconciles the preserved Copilot work, current master, relevant
worktrees, the post-restart Windows runtime, and the M6 recovery candidate. The
owner accepted retained native ALSI/ALMI evidence for implementation in
[GitHub Issue #1](https://github.com/201590022033/JSE-Trading-Execution-Dash/issues/1).
The 10 December GO authorizes the selective operational promotion in this
takeover. Manual-only broker submission remains in force.

The engineering candidate adds a safe one-shot recovery control, better
supervisor status, sanitized browser-close diagnostics, and a bounded normal
OST authentication window. The final regression suite passed 2,553 tests with
five skips. The integrated headless Edge journey passed across the swing and
Project B workspaces. Operational promotion and native recovery results are
recorded in the final section below.

## Historical recovery and branch reconciliation

The supplied Copilot transcript resolved to the conversation attachment
`Pasted text.txt`: 31,227 lines, 2,106,844 bytes, with its final collector
handoff present. The chronological index is
[COPILOT_TRANSCRIPT_RECOVERY_INDEX_2026-12-10.md](COPILOT_TRANSCRIPT_RECOVERY_INDEX_2026-12-10.md).
The named `PROJECT_B_COORDINATOR_CONTINUATION.md` was absent from current
master and was read from preserved branch `email-report-phase2`; its older
separate-permission and login instructions are superseded by Issue #1 and the
current GO.

| Branch or worktree | Verified state | Integration decision |
|---|---|---|
| Operational `master` | Clean at `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7` before this release; matches `origin/master`. | Used as the only operational base. A rollback tag was retained before promotion. |
| `codex/project-b-takeover-20261210` | Isolated development worktree, based on `origin/master`; four reviewed package commits preceded this report. | Selected supervisor, dashboard, and browser-lifecycle recovery work; tests and reports are committed and pushed before promotion. |
| `project-b-m6-targeted-recovery-20261209` | `12cee09`, 28 commits ahead and 20 behind current master; clean worktree. | Reviewed its exact tree delta. Ported two safe local handoff tests and stricter browser timeout classification. Excluded the stale launcher edit that removed 5433/SHADOW and duplicate-listener gates, and the store change that removed empty/partial-schema fail-closed tests. Preserved the branch and its detailed recovery documents. |
| `project-b-m6-collector-release-20261210` | `bd3dd34`, one documentation-only commit ahead of current master. | Collector release code is already in master. Kept the handoff clarification in its branch and recorded its activation status here. |
| `project-b-m6-release-candidate-20261209` and `pb01-operational-release-2026-12-08` | Historical candidates at `c6057e0` and `a242c24`; no commits ahead of current master. | Preserved without merging the older trees. Current master contains their accepted code and later safeguards. |
| `email-report-phase2` and `dev-project-b-m6-release-candidate-start` | WIP refs at `d9d90e2` and `68c9f0a`, respectively; 27 commits behind current master. | Preserved. Daily report and PB01 implementation modules match current master; its older `app.py`/documentation differences are not used. The WIP ref is not an operational base. |
| `codex/p03b-mtn-recovery` | Dirty at `7d1cbd0`, 26 commits behind master; six modified files remain untouched. | No required compatible code was missing from master. The candle API/renderer, partial receipts, 150-second window, blank-chart recovery, monitor cadence, and native-bar test are already present. Excluded its trade-plan eligibility removal. |
| Retained Radar, selector, P0, Project A B01–B04/W01–W08, follow-up, and wiring refs | Clean and with no commits ahead of current master. | Left intact; no whole-branch merges. Approved Project A records remain available for later work. |
| Temporary news, P0, and selector worktree registrations | Git marks three temporary registrations prunable because their gitdir pointers are absent. | No prune or deletion was run. Retirement remains a later reviewed action. |

The original WIP and dirty P03B worktrees remain recoverable. No branch was
force-pushed, reset, or pruned. The operational integration diff contains no
credentials, browser profile, private snapshot, raw broker export, database,
or runtime log.

## Post-restart runtime and causal debugging

### Windows ownership and scheduled tasks

- Interactive session: the current Windows user is `MR-MATTHEWJACKS\Deon`,
  session 4. The supervisor, dashboard startup, swing producer, and morning
  report tasks resolve to that same Windows SID and use the interactive logon
  type.
- The dashboard has one listener on `127.0.0.1:5000`. Its process tree is the
  operational `JSE-Trading-Execution-Dash` checkout. `/health` reports
  `SHADOW`, live execution false, and revision
  `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7` before this release.
- The collector's dedicated profile directory exists. No current Edge process
  uses it. The active Edge tree is a separate interactive browser; the
  collector browser probe classifies it as unrelated. The collector owner
  probe reports `FREE`, heartbeat `MISSING`, and zero pending UUID requests.
- The existing supervisor remains a five-minute `pythonw.exe` scheduled task.
  The existing 07:30 data task, one-shot dashboard startup, and 08:00 morning
  report schedules remain in place.

### PowerShell windows

The old supervisor called `powershell.exe -File setup_viewpoint_collector.ps1`
with `CREATE_NEW_CONSOLE`. The setup script runs the collector synchronously,
so each failed collector attempt closed its own visible console. The persisted
history showed two automatic launches, followed by `DAILY_ATTEMPT_LIMIT`; later
supervisor checks did not launch another setup process. This accounts for the
repeated flash windows and reconciles them with the task's old result `0`:
the old exit-code mapping incorrectly returned success for the limit state.

The candidate launches the already-redirected setup helper with
`CREATE_NO_WINDOW` and returns a non-zero scheduler result for blocked/failure
states, including `DAILY_ATTEMPT_LIMIT`. It does not remove the supervisor's
retry limit.

### Edge/OST closure

The lifecycle record ended at stage `OST launch` with `TargetClosedError` and
exit code 1. That exception does not establish expired authentication. Earlier
runs had no sanitized page-close, page-crash, or context-close events, and the
current ordinary Edge process is not the dedicated collector profile. The
actor that closed the earlier Edge window therefore remains unknown.

Code inspection found a second close risk: normal OST startup waited for
`DOMContentLoaded` using the default navigation timeout, then closed the whole
context on timeout. A valid broker page could be closed before the owner had a
reasonable authentication window. The candidate now waits for navigation
commit, retains an open HTTP(S) page after a navigation timeout, writes
`AUTHENTICATION_REQUIRED` or `AUTHENTICATION_PENDING`, and uses the existing
bounded 30-minute owner window. It does not enter credentials. Sanitized
`PAGE_CLOSED`, `PAGE_CRASHED`, and `CONTEXT_CLOSED` events are recorded on a
future run. The exact earlier close actor remains unresolved until such a run
provides evidence.

## 7:30 swing research and PB01 gates

`Trading System Local Swing Daily Data` ran at 07:30:30 and returned `2`.
The task action is `collect_swing_data.py` without `--upload`. Its deliberate
`OST_EXPORTS_EXPIRED` path prevents stale OST data from being uploaded.

- `runtime/local-swing-data/incoming` has 15 retained files; the newest is
  dated 30 October 2026. `ost-primary.json` was last modified on 30 October,
  was observed on that date, and its five OST charts end with the 29 October
  session. No current daily OST export is available.
- The remote-free local producer continues independent Zebra/EODHD/ShareData
  and radar source lanes before checking the OST dataset. Their receipts have
  10 December timestamps; the 07:30 scheduler result only describes the final
  stale OST outcome. No stale chart was relabelled or uploaded.
- The operational learning endpoint reports the retained reader as
  `localhost:55432/trading_local_20261015`, read-only, and
  `HISTORICAL_NOT_CURRENT`, observed 30 October. Its reader verifies
  `SHOW transaction_read_only`; current research inputs are unavailable.
- PB01's shared snapshot remains `UNAVAILABLE` with reason
  `VIEWPOINT_WORKSHEET_STATE_UNKNOWN` and no successful retrieval time. The
  Project B snapshot consumer remains disabled. No account values were read.
  The 08:00 report task returned `0` on its normal schedule; no email was sent.

## Functional acceptance and verification

- Project B's existing headless Edge journey passed with a fresh
  non-persistent context: five retained replay modes, nine isolated synthetic
  lifecycle steps, manual position/journal flow, and return navigation between
  swing and Project B. Page errors, console errors, request failures,
  unexpected HTTP errors, and external requests were all zero. The retained
  futures-store hash was unchanged and the temporary synthetic store was
  removed.
- Final offline suite: **2,553 tests passed, five skipped**, using the project
  Python environment. One initial full-suite error exposed a fixture that
  inherited the runner's `PYTHON_DOTENV_DISABLED=1`; the test now clears that
  flag only for the normal dotenv mapping case. The separate safety-flag test
  remains. The final full suite passed.
- Focused collector/supervisor/dashboard/research/replay group: **113 passed**.
  The new navigation-timeout tests verify that a committed broker login page
  remains available and a closed or placeholder page is rejected.
- The recovery UI is covered by route/CSRF/host tests and template rendering.
  Headless UI checks cover the established swing and Project B journeys. The
  computer-use browser host was unavailable for a visible visual comparison;
  no ViewPoint visual session was opened.
- No order, email, broker mutation, manual CSV import, database migration, or
  database write was performed during verification.

## Milestone disposition

| Milestone | Status |
|---|---|
| M3 — foundation | Formal acceptance and IT01–IT14 allocation remain open. One authenticated collector startup, heartbeat, and one native historical capture are verified; sustained continuity and source publication-delay/entitlement evidence remain unestablished. |
| M4 — research | Retained replay and frozen comparisons are implemented. Empirical, point-in-time, adequately powered out-of-sample acceptance remains open. No profitability claim is made. |
| M5 — assisted manual workflow | Implementation and synthetic workflow are verified. Native broker/account verification remains unavailable. Order submission remains manual-only. |
| M6 — regression/integration | Engineering, synthetic browser journey, and operational deployment are verified. One native ALMI capture was integrity-checked and ingested as historical, but three following automatic slots exhausted all selector retries for both contracts; source delay remains unverified. M6 remains open pending dependable current equity/futures data, current PB01 snapshot verification, and the existing formal M3/M4 acceptance gates. |
| Project A M7 | Not started. It remains the next major programme after Project B reaches its existing acceptance gates; no preparation milestone is added. |

## Operational activation and continuation

### Controlled promotion

- The operational checkout was clean at `9b4e3dff6dbceabb64d4aca0eae4206c9282f9f7`
  and matched `origin/master`. The candidate was an exact fast-forward to
  `ca12be520e68e5b8ba7eef4e0e009cba52db5181`, pushed normally to development
  and `master`. The remote rollback tag
  `codex/pre-takeover-master-20261210` points to the old base. No force push,
  database migration, or runtime-data edit occurred.
- `scripts/restart_dashboard.ps1 -WhatIf` completed its full preflight against
  the current services. Windows PowerShell's default `Restricted` policy
  blocked direct invocation; the controller then ran in a child process with a
  process-only execution-policy setting, leaving persistent policy scopes
  unchanged.
- The supported graceful restart returned `RESTARTED`. Post-restart `/health`
  reports `ok`, revision
  `ca12be520e68e5b8ba7eef4e0e009cba52db5181`, `SHADOW`, live execution false,
  checkout `JSE-Trading-Execution-Dash`, and `localhost:5433/trading`. Exactly
  one listener remained on port 5000.
- The supervisor, dashboard startup, swing-data, and morning-report tasks use
  the current interactive user's SID and interactive logon. At 14:10:10 SAST,
  the supervisor task result was `0`, its state was ready, and its next run was
  14:15:15. Dashboard startup returned `0`. The 07:30 swing task remains `2`
  for the documented stale OST export refusal. The morning report remains on
  its normal schedule; no email was sent.

### Single failed-collector recovery

- Before the request, the dashboard's CSRF-protected local control showed
  `EXITED` / `COLLECTOR_ERROR`, two automatic starts, zero operator recoveries,
  missing heartbeat, zero queued requests, and no recovery marker. Exactly one
  same-origin recovery request was accepted with HTTP `202`; no automatic
  counter was reset.
- At the 14:05:05 SAST supervisor run, the event recorded
  `FAILED_RECOVERY_LAUNCHED`. It used the existing dedicated profile after
  checking owner, heartbeat, Edge, and queue gates. The automatic attempt
  count remained 2; the operator recovery count became 1.
- The launched Python collector process was verified. Its lifecycle advanced
  from `AUTHENTICATION_REQUIRED` to `PANEL_VERIFIED`, stage `serve chart
  requests`, with `VIEWPOINT_PANEL_VERIFIED_AT_STARTUP` and a fresh heartbeat.
  The 14:10:10 scheduled supervisor check reported `OWNER_RUNNING`, with zero
  pending requests and no second launch. No credentials were entered during
  the collector. The owner later confirmed completing normal sign-in in the
  dedicated window; no credentials were shared in chat.
- At 14:17:12 SAST the existing automatic lane ingested one native
  `ALSIMN-DEC26.EDM` five-minute capture as `INGESTED_HISTORICAL`. The CSV and
  provenance hashes both matched
  `9a6b611947a7c5abda5d930a4e2528a6f7637073c12079d7da2a4bade345693b`; the
  read-only Project B SQLite query confirmed 503 rows, 490 eligible, 13
  outside-session, expiry 17 December 2026, and `query_only=1`. The latest
  source interval started at 14:00 SAST and was acquired at 14:17:12 SAST.
  The stored classification is historical research data, raw index points,
  `execution_ready=false`, and live-versus-delayed status unknown. The provider
  publication clock is unavailable; this is not claimed as live data.
- The following three automatic slots (`bar:2026-12-10T12:15:00Z`,
  `bar:2026-12-10T12:20:00Z`, and `bar:2026-12-10T12:25:00Z`) each exhausted
  all three bounded attempts for both registered contracts. `ALSI-DEC26.EDM`
  repeatedly ended at `verify selected security`; `ALSIMN-DEC26.EDM` repeatedly
  ended at `clear security search`. All report `TimeoutError`; source-delay
  classification remains unverified. No manual request or additional
  collector restart was made.
- The scheduled portfolio refresh returned `UNAVAILABLE` with
  `PORTFOLIO_CONTROL_UNAVAILABLE`; the shared snapshot has no last success,
  remains unavailable, and its consumer remains disabled. No account values
  were read in this audit. At 14:20:20 the supervisor remained ready with
  result `0`; the same collector had a fresh heartbeat and zero pending
  requests. The 14:30:30 supervisor result was `0`. Automatic starts remain
  2, and operator recoveries remain 1.
- No orders, email, broker mutations, database migrations, or operational
  PostgreSQL writes occurred.

**Single next executable task:** diagnose and repair the pinned-chart search
and selection timeouts offline, using the sanitized failure stages and the
integrity-verified native capture as evidence. Preserve the automatic
three-attempt slot limit and the captured source lineage; then run the focused
and full offline suites before observing the next naturally scheduled slot.
Do not request another login, CSV, screenshot, or manual recapture.
