# Project B M6 final native operational verification

- **Observed:** 9 December 2026, 07:30-07:55 SAST
- **Operational HEAD:** `f37b4e859d44bb31734227c805c3793554ce956a`
- **Activated code payload:** `15155c95cd2ab5983c00aa72da67e104805b48ec`
- **Activation code/documentation HEAD:** `c6057e01b1ab0ba300d7d357433836a425664e71`
- **Development checkout:** `email-report-phase2`, HEAD `68c9f0aa6b5e2ee56642e86b625a457b08a4dd67`
- **Push/promotion:** none

## Disposition

Engineering implementation, integrated synthetic acceptance and controlled
operational activation are complete. Native futures collection and native
portfolio verification are not complete. Actual-account sizing is not ready;
empirical strategy performance is not validated. Formal M3/M4 acceptance
remains open under its original unresolved requirements.

The operational checkout remained clean at the recorded HEAD. No code,
service, scheduler, broker profile, account, database or operational record
was changed by this verification. Development changes already present in the
development worktree were preserved; only the documentation listed below was
updated.

## Runtime and collector

At 07:55 SAST the operational `/health` endpoint returned HTTP 200,
PostgreSQL `AVAILABLE`, mode `SHADOW`, and `live_execution=false`.

The existing monitor reported `worker_running=true`, enabled, a 300-second
interval and `last_status=CLOSED`; its lease was present through 07:58:45 SAST.
Two existing Python monitor processes were observed as parent/child and were
left running. This lease does not establish an authenticated ViewPoint
collector. The collector request queue had no heartbeat; its retained status
file was last written on 8 December and records ALSI as historical and ALMI
as requiring capture review. The latest collection receipt is still
`START_OST_SETUP` from 8 December at 14:56 UTC with zero instrument results.
No authenticated collector/browser heartbeat or fresh collection cycle was
available. No collector, monitor, broker session or Edge profile was started,
stopped or restarted.

The normal futures collection window is configured for 09:00-17:00 SAST;
this observation was before that window. No current ALSI/ALMI observation or
subsequent automatic refresh was verified. Retained futures-store SHA-256
remained
`49aa73f0a31680aab8383e1fbda7c002c0fd7845aa5fa7ee4698badba4dc2371`.

## Operational dashboard journey

A fresh headless Microsoft Edge context used a separate browser profile,
loopback-only traffic and a GET-only guard. It navigated from the operational
swing page into Project B and back. The Project B page opened successfully.
The read-only historical replay returned HTTP 200 for both exact retained
contracts and rendered valid five-minute chart bars:

| Contract | Retained bars | Retained capture clock | Hypothesis result |
|---|---:|---|---|
| `ALSI-DEC26.EDM` | 304 | 8 Dec, 12:16:04 SAST | Evaluation available; no signal and no recommendation |
| `ALSIMN-DEC26.EDM` | 81 | 8 Dec, 12:11:49 SAST | Unavailable: `SESSION_PREFIX_HAS_GAP` |

Both charts were explicitly labelled historical/research-only; provider
publication time is unknown. The ALMI gap remained instrument-local: ALSI
evaluation still worked. RSI, zoom and drawing controls worked. The
hypothesis rationale and entry-condition details rendered. Risk inputs were
left untouched; the page states that account/broker terms are not connected.
The worksheet retained its no-order boundary. The owner-entered and
broker-only position lists and replay alert/journal lists were empty; no
position or trade was created. Portfolio reconciliation notices remained
unavailable because their GET endpoint was guarded.

The current warm frozen-matrix request returned HTTP 200 with 12 rows in
206 ms. The earlier cold request had exceeded 90 seconds before it completed;
this run measured the warm result and did not repeat or force a cold
calculation.

The reconciliation GET was blocked in the browser because its handler can
persist in-app alerts. The displayed panel therefore reports the guarded
request as unavailable; it is not a native reconciliation result. The
operational PB01 snapshot file is absent, and Project B native snapshot
reading remains disabled.

The guard recorded no external requests. It blocked non-GET traffic,
unrelated swing-page API reads and the reconciliation GET. In the complete
navigation run, the blocked requests produced expected `ERR_FAILED` console
messages and two `Failed to fetch` page exceptions; a direct Project B page
run had zero uncaught page exceptions. One HTTP 404 was the expected lookup
for an unsaved replay position. No unexpected HTTP 5xx response occurred.
These guard-generated errors are not evidence of an unblocked operational
network or server failure.

## PB01, email and equity status

`runtime/portfolio/snapshot.json` is absent. Project B snapshot reading stays
disabled. The Accounts dashboard and daily report use the same
`PortfolioSnapshotStore`; without a validated snapshot, account values,
positions, working orders, freshness and native reconciliation cannot be
verified. No new email preview or email send was initiated. At 07:55 SAST,
the existing daily report was `IDLE` and scheduled, with the last delivery
recorded as `SENT` on 8 December at 08:00 SAST. The 9 December scheduled
delivery had not yet run at that observation.

The separate `Trading System Local Swing Daily Data` task last ran at
07:30:30 SAST with result code 2. A read-only parse found zero fresh charts
in its existing OST primary dataset; the task's explicit result is
`OST_EXPORTS_EXPIRED` with Yahoo fallback disabled. The independent public
source refresh also produced same-day receipts at 07:31-07:34 SAST, but this
does not establish a fresh OST collection or make the failed task a complete
pass. No collection task was rerun and no new global data gate was added.

## Retained verification and changed files

The previously accepted full regression evidence remains **2,483 passed,
five skipped**, with **54 protected artifacts passed**. It was not rerun
because this package changed documentation only and the operational code
payload is unchanged. The operational futures-store hash matched the accepted
value above.

Documentation-only changes:

- `docs/m6/PROJECT_B_M6_NATIVE_OPERATIONAL_VERIFICATION_RESULT_2026-12-09.md`
- `docs/m6/M6_ACCEPTANCE.md`
- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`

Activation backup receipts and rollback instructions remain in the
[operational activation result](../../../JSE-Trading-Execution-Dash/docs/m6/PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md)
and [release procedure](PROJECT_B_M6_INTEGRATED_RELEASE_PROCEDURE_2026-12-09.md).

## Single next executable task

At the next normal market session when the existing authorized collector is
already authenticated, perform one bounded read-only verification of fresh
ALSI/ALMI five-minute collection and automatic refresh. If a validated PB01
snapshot has already been produced, verify its labelled account, positions,
working orders and freshness through the existing shared snapshot. Do not
start/restart a collector, request another login, enable Project B snapshot
reads prematurely, or perform broker actions.
