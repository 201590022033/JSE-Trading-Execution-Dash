# Project B interval and cadence correction — 10 December 2026

## Finding

The owner's observation that ALSI/ALMI candles appear on a 30-minute
ViewPoint cycle is now the configured futures default. It is not presented as
independent proof of provider publication time or as proof that five-minute
historical exports are unsupported.

The retained source audit found 199 raw ALSI/ALMI CSV receipts, each matching
its recorded SHA-256 and byte count. All 199 carry native five-minute rows
(ALSI 98, ALMI 101); no receipt establishes a native 30-minute capture. In the
8 December sample, acquisitions were spaced about five minutes apart and
multiple adjacent files had identical payloads. These are acquisition clocks
and repeated captures, not provider publication clocks. Receipt records mark
publication delay `UNVERIFIED`.

The operational futures database also contains five-minute captures only
(ALSI 91 capture versions; ALMI 46) and no native 30-minute rows. It was read
only. Latest historical records remain historical, not live.

## Keep the clocks distinct

| Property | Current evidence or implementation |
| --- | --- |
| Native candle resolution | Five-minute ALSI/ALMI CSV rows are verified historical evidence. A native 30-minute CSV is not yet verified. |
| Publication frequency | Owner-observed at about 30 minutes; not independently verified from source publication clocks. |
| Market-data delay | Unknown. The gap between a bar timestamp and a later acquisition is not a provider delay measurement. |
| Chart periodicity | Collector defaults to a 30-minute futures chart request. A captured five-minute source can still be displayed natively at 5m or aggregated to 15m/30m. |
| Acquisition cadence | Configured at 30 minutes per futures contract, independently of native source interval. ALSI is scheduled before ALMI through the existing collector. |
| Dashboard refresh | The page reads the retained store each minute. This read does not request a ViewPoint CSV. |
| Strategy evaluation | Frozen Project B hypotheses continue to evaluate on native five-minute bars. Native 30-minute bars have no approved compatible frozen rules and return an explicit unavailable state. |
| Export timing | New receipts measure export-action start to download event, then event to file completion. No new operational export was available to measure in this package. |

## Collection pressure and failures

The previous operational scheduler retried an unchanged 30-minute slot after
30 seconds. It recorded three attempts per contract roughly 46 seconds apart.
ALSI failed at `verify selected security`; ALMI failed at
`clear security search`. Both failures occurred before the CSV download
event. This pressure wasted collector work and duplicated attempts, but it did
not cause the selector failures.

The corrected scheduler uses one pending futures request at a time, runs ALSI
before ALMI, suppresses duplicate pending contract/interval requests, waits at
least five minutes between a bounded retry, and stops retrying a slot after a
successful or already-retained result. Acquisition advances on the configured
30-minute cycle. Equity remains on its existing five-minute path.

## Timeframe and strategy behavior

- Native five-minute bars remain five-minute bars; complete windows may be
  aggregated for display and incomplete windows remain identified.
- Native 30-minute bars remain 30-minute bars and cannot be expanded into
  fabricated 5m/15m candles.
- The terminal defaults to 30m for ALSI/ALMI. When its retained source is
  native five-minute data, 5m/15m/30m displays remain selectable. If the
  retained source is native 30m, smaller options are disabled.
- A 30m display aggregated from native 5m still reports that frozen rules are
  evaluated on 5m inputs. Native 30m data displays with the 5m-only frozen
  hypotheses explicitly unavailable. No lookback, opening-range, VWAP, impulse,
  confirmation, session-prefix, stop, or sizing parameter was rewritten.

## Collector and operational state

The candidate committed as `d61d0c1b239ed7413df304f1d847666bbad3096d` was
pushed to `codex/project-b-native-30m-20261210`, fast-forwarded to operational
`master`, and pushed. The guarded restart preflight passed. The dashboard was
gracefully stopped through its authenticated loopback control, its listener
reached zero, then the existing startup task was started once. It returned
`RESTARTED`; current `/health` reports loaded revision
`d61d0c1b239ed7413df304f1d847666bbad3096d`, `SHADOW`, live execution false,
one port-5000 listener, and PostgreSQL `localhost:5433/trading`.

Read-only operational replay GETs now show the new semantics: ALSI has 304
retained native five-minute bars and 48 displayed 30-minute aggregates; ALMI
has 493 native five-minute bars and 13 displayed 30-minute aggregates. Both
are `STALE`, both identify `AGGREGATED_FROM_NATIVE_5M`, and both keep frozen
five-minute hypothesis evaluation. Neither has a native 30-minute receipt.
The operational store remains SHA-256
`926477da5cbbfdf931c01e65866f94e23fe1a5dc146cab2472d1f04a71ca8435`.

The collector remains `EXITED` at `restore ViewPoint session`, broker
authentication `UNVERIFIED`, heartbeat missing, and no dedicated-profile Edge
process running. Its old maintenance marker remains
`AUTHENTICATION_REQUIRED` / `VIEWPOINT_PANEL_NOT_VERIFIED`; no startup
diagnostic exists because the corrected collector has not yet started. Today’s
counters remain automatic attempts 2, failed recovery 1, maintenance restart
1. The scheduled supervisor is Ready with its next run at 11 December 2026
07:50:50 SAST; no further collector restart or login was attempted.

Current equity freshness is unverified because the shared collector is
stopped. The PB01 portfolio-reconciliation GET returned 403 with the explicit
reader flag unset. The morning-report and supervisor tasks remain Ready; no
email or broker action occurred. This package did not write or merge the
historical research database on port 55432.

The isolated candidate now reuses an existing OST or ViewPoint tab instead of navigating
away, including an existing ViewPoint authentication page. It inspects only a
visible normal broker password form before declaring
authentication required, and records safe stage/host/failure diagnostics. A
chart restore failure stays distinct from authentication. Consecutive
completed-bar counts follow each contract's native source interval. The next eligible
supervised launch must provide the first post-correction runtime evidence.

The collector code does not change equity selection or its 5m interval, but
the central collector is currently exited, so fresh equity continuity is not
verified. PB01 native data remains unavailable and its explicit reader remains
disabled. The scheduled morning-report task remains enabled/Ready; no email
was sent. The historical research database on port 55432 was not written or
merged. Broker submission remains manual-only; no order was placed.

## Changed files

- `application/strategy_radar/viewpoint_collector.py`
- `application/strategy_radar/viewpoint_export_coord.py`
- `application/strategy_radar/viewpoint_supervisor.py`
- `project_b_viewpoint_replay.py`
- `project_b_revision_timeline.py`
- `static/js/project-b-terminal.js`
- `scripts/check_project_b_frozen_terminal.py`
- `test_viewpoint_collector.py`
- `test_viewpoint_recovery.py`
- `test_project_b_viewpoint_replay.py`
- `docs/adr/0108-futures-source-interval-and-acquisition-cadence.md`
- `docs/m6/PROJECT_B_INTERVAL_CADENCE_RESULT_2026-12-10.md`
- `docs/m6/PROJECT_B_NATIVE_30M_INTERVAL_RESULT_2026-12-10.md`
- `docs/m6/M6_ACCEPTANCE.md`
- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`

## Verification

- Targeted collector, supervisor/recovery, replay, hypothesis, and paper
  workflow suite: **113 passed**.
- `scripts/check_project_b_frozen_terminal.py`: passed using a fresh isolated
  headless Edge context. It verified native five-minute ALSI selection, 5m
  candle display, 30m aggregation, 5m evaluation lineage, and unchanged
  read-only source-store SHA-256
  `63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.
  The ALMI 8 December as-of selection was correctly unavailable because its
  retained record was later; no interval capability was inferred from it.
- Python compilation, `node --check static/js/project-b-terminal.js`, and
  `git diff --check`: passed. The broader 2,559-test suite was not repeated;
  it passed before these narrow interval/cadence refinements.
- Post-release operational read-only API checks returned stale five-minute
  ALSI/ALMI sources aggregated to 30m with five-minute evaluation; the
  collector remains stopped and no native 30m receipt exists.
- No new native 30m receipt, fresh equity receipt, native PB01 read, or
  post-correction operational collector start was verified.

## Status and next action

Project B's 30m default and separated 5m/30m source semantics are implemented
and loaded in operational `master`. M3 formal acceptance, M4 empirical acceptance,
PB01 native verification, dependable current collection, and overall M6
remain open. Historical research, `SHADOW`, PostgreSQL 5433, and manual-only
submission remain distinct and unchanged.

**Single next executable task:** at the next scheduled supervisor run on
11 December 2026 at 07:50:50 SAST, inspect the corrected startup diagnostic and
allow one automatic ALSI native-30m request only if the collector reaches
`PANEL_VERIFIED`; validate that receipt through raw provenance, storage, API,
and chart, then proceed to ALMI only after ALSI completes.
