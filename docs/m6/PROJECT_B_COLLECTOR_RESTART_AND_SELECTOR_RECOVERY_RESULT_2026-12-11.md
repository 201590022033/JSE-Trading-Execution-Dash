# Project B collector restart and selector recovery - 11 December 2026

## Outcome

The dashboard restart was confirmed and the running ViewPoint collector
initially recovered its existing authenticated panel. A naturally scheduled
ALSI request then produced a native 30-minute retained receipt that matches
the read-only store and replay API. ALMI selection remained intermittent. A
later controlled maintenance restart exposed a stale lifecycle error and then
a page-navigation timeout; the collector is currently stopped with the panel
unverified. No further launch or sign-in was attempted after that failure.

Project B M6 remains open. The dashboard still runs in `SHADOW`, live execution
is false, and the operational database remains `localhost:5433/trading`.

## Fixes and controlled release

The isolated branch started from reviewed `origin/master` `d61d0c1` and
preserved the pre-existing development branch. The following changes were
reviewed and selectively cherry-picked into operational `master`:

| Development commit | Operational commit | Change |
| --- | --- | --- |
| `ce7002e` | `ed9bd7e` | Return a fixed Edge process classification token instead of parsing raw process metadata; keep profile/session checks fail-closed. |
| `841609f` | `0a075b0` | Extend only the futures selected-chart wait to 30 seconds; preserve the equity 15-second wait and exact symbol checks. |
| `b67f539` | `034e15d` | Wait for one unique exact futures search result and allow one repeat click only while it remains visible in the open search dialog. |
| `16b8007` | `bc7501f` | Clear handled restore timeouts after panel verification and accept only the matching clean maintenance release with that narrow timeout. |
| `63e87c7` | `5d227c7` | Wait for ViewPoint navigation to commit, then require the exact ViewPoint host before continuing. |

The rollback references remain available at
`rollback/pre-project-b-edge-probe-20261211` and
`rollback/pre-project-b-futures-reselection-20261211`. The candidate changes
do not alter database schema, operational database paths, portfolio snapshot
reading, order handling, or automatic retry limits.

The first guarded release returned `RESTARTED` at `0a075b0`; the next returned
`RESTARTED` at `034e15d`. After the remaining local browser requests drained,
the final `scripts/restart_dashboard.ps1 -WhatIf` passed and the supported
graceful restart returned `RESTARTED` at `95a6ac8` at about 13:21 SAST. The
post-restart `/health` reports `ok`, `SHADOW`, live execution false, and
`localhost:5433/trading`; exactly one port-5000 listener was present. The
morning-report task remained `Ready`, and the ViewPoint supervisor task
remained scheduled. Operational `master` has not been pushed.

## Collector and source evidence

The deterministic process probe allowed one audited failed-collector recovery
request after two earlier fail-closed `COLLECTOR_BROWSER_UNAVAILABLE` responses
caused by `JSONDecodeError`. Those rejected responses did not consume the daily
recovery count. The successful request was accepted once; the existing
collector reached `PANEL_VERIFIED` with a fresh heartbeat and counters at one
automatic attempt, one failed-recovery attempt, and zero planned maintenance
restarts.

At 12:26 SAST the naturally scheduled ALSI request retained native
30-minute CSV bytes with SHA-256
`c1f8ef89236a424f2e8c71b1a126b8f50c92d8a506dfd28d9703965eff657ac5` (1,319
bytes, 14 source rows and 12 eligible rows). A 12:30 SAST acquisition retained
the same hash as already stored and advanced the latest completed bar to
10:00 UTC (12:00 SAST). The corresponding stored latest bar spans 09:30-10:00
UTC with OHLC 100708/101150/100650/101123 and source volume 1565. Read-only
storage validation confirmed hash, byte count, capture identity and normalized
rows. `/api/project-b/replay?instrument=ALSI-DEC26.EDM&timeframe=30m` returned
the same hash and bar; the source is `STALE`, `RESEARCH_DATA`,
`execution_ready=false`, and trade workflow is disabled. `/project-b` returned
HTTP 200. A visual chart inspection was not performed. Publication time and
live-versus-delayed status remain unknown.

ALMI failed three times within the existing bounded slot: first while clearing
security search, then twice at exact selected-chart verification. No ALMI
receipt was produced in this slot. The configured three-attempt per-slot cap
stopped further requests.

The same audited maintenance request (`0495c46e127e19b0e1a1e3ca05231f96`)
released the verified owner cleanly. A stale handled `TimeoutError` blocked
the first supervisor release check. The narrowly corrected supervisor later
relaunched that matching request once, without changing automatic-start or
failed-recovery counters. The new process exited at 13:05 SAST with
`VIEWPOINT_PANEL_NOT_VERIFIED`; its sanitized diagnostic records
`NAVIGATION_OR_CHART_TIMEOUT`, page host `OTHER`, no visible authentication
form and no visible worksheet. The dedicated-profile process and heartbeat are
now absent. The 13:15, 13:20 and 13:25 supervisor ticks returned
`VIEWPOINT_PANEL_NOT_VERIFIED` with task result 2; none relaunched. At 13:25
the supervisor task remained `Ready`, with its next check scheduled for 13:30.

Current daily counters are automatic attempts **1**, failed recoveries **1**,
and planned maintenance restarts **1**. Pending requests are zero. No login,
CSV request, additional browser session, order, email, portfolio read, database
migration, or historical database write was performed.

## Verification

- Focused collector, supervisor and recovery tests: **85 passed**.
- Safe full offline suite: **2,583 passed, 5 skipped**.
- Protected-artifact check: **54 checked, 0 failures**; 15 line-ending
  normalizations reported by the checker.
- `git diff --check`: passed.
- Dashboard health after the final restart: `ok`, `SHADOW`, live execution
  false, one port-5000 listener, PostgreSQL `localhost:5433/trading`; loaded
  revision `95a6ac8`.
- The existing morning report task remained `Ready`; its 08:00 run returned
  0. No email was sent.

## Acceptance status and next step

Stable ALSI and ALMI collection, current equity continuity, native PB01,
formal M3 acceptance, empirical M4 acceptance, and overall M6 acceptance
remain open. Historical ALSI data is not represented as live, and broker
submission remains manual-only.

**Single next executable task:** at the first normal supervisor check on the
next SAST day, inspect the existing dedicated profile's startup receipt. If it
reaches `PANEL_VERIFIED` with a fresh heartbeat, let one natural 30-minute
futures slot complete and validate the receipt through raw bytes, read-only
storage, replay API, and visible chart. Do not request another login or manual
capture.

See [ADR 0109](../adr/0109-viewpoint-recovery-after-handled-timeout.md), the
[M6 acceptance review](M6_ACCEPTANCE.md), and the
[canonical recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md).
