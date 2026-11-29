# Master-roadmap M1 — existing user-journey audit and repairs

Status: COMPLETE in the isolated `development` worktree, 29 November 2026.
M2 is not started or authorized.

This M1 is the master-roadmap milestone in `docs/m0/MASTER_ROADMAP.md`. It is
distinct from Strategy Radar M1 and the older research M-series. Work began
from the clean, owner-approved `3127ba9` master snapshot at `e51b562` on
`development`. The operational checkout and services were not changed.

## Audit findings and changes

- **Entry, stop and target:** The Radar plan is a calculation-only scenario
  using values the user enters. It does not infer trade levels, populate an
  order, verify OST/IRESS field mapping, or submit anything. Share-cash shorts
  remain unavailable; CFD calculations require explicit, still-unverified
  product and fee assumptions.
- **Trailing stops:** The planner accepts a price or percent distance but has
  no broker activation, ratchet, fill or open-position monitor. The plan now
  says so beside the selected trailing mode and flags broker support and units
  as unverified. In the independent daily research replay, stops update from
  completed bars for the next session; the cash-equity adapter rejects short
  positions even if a trail is configured. No live stop behavior was added.
- **Share selection:** Selecting an instrument outside the active Radar watch
  cleared the prior share's prices, quantity, stop, target and horizon without
  explaining the change. The planner now shows an accessible status message,
  clears stale share-specific inputs and Radar context, retains independent
  product/cost choices, and keeps standalone calculation available. It does
  not auto-enroll a watch.
- **Instrument identity:** `SASOL` is the canonical replay identity.
  Historical `SOL` saved runs remain separate legacy results. A new replay
  requires the canonical instrument and qualified retained bars; selection
  does not imply data or benchmark eligibility.
- **Locked H1:** Exact H1 remains the base daily hypothesis. H2, H6 and H7
  remain separate exploratory overlays. H3, H4 and H5 remain unavailable with
  their recorded missing-runner reasons. Exact daily cash-share replay rejects
  non-H1 families. Frozen definitions, checksums and research artifacts were
  not changed. The offline frozen-result check was repaired to model the
  current DOM handoff and now verifies exact identity, missing timeframe and
  wrong-product cases without network access.
- **Live data and database identity:** Current `GET /health` returned
  `AVAILABLE`, `RESEARCH`, `CONFIGURED_POSTGRES`, and
  `live_execution=false`. The running dashboard is PID 16676 on port 5000.
  A fresh connection with PostgreSQL default read-only enabled confirmed
  `127.0.0.1:55432/trading_local_20261015`. Port 5433 is a distinct
  `trading` database. No rows were written or compared. The daily IRESS and
  ShareData captures, retained price-only imports, SENS receipts and live
  dashboard source labels remain separate evidence with their own clocks.
- **Bounded reads:** The current-runtime inventory records SENS sync pages of
  up to 500 records and 12 pages per kind; Hermes review displays 100 receipts
  and calls for archive review beyond 2,000 per kind; Radar reads are bounded
  at 2,000 with 500-receipt archive slices; prepared context retains at most
  100 packets (6 choices, 150 bars per choice, 20 news items and 20 SENS
  items); saved-run listing is capped at the latest 1,000 files. These are
  explicit truncation/review boundaries, not proofs that older history is
  absent. M1 did not alter archive policy.

## 27 November protected-gate evidence

The request in the ChatGPT history names a planned 09:15 run, a 10:47
sign-off deadline and the scheduled 17:15 reload. The recovered local files
and Codex history provide these actual results (SAST):

- **05:59–07:37:** Native daily IRESS exports for Sasol, Datatec and Satrix 40
  were hash-matched to retained research evidence. The 26 November closes
  were corroborated against ShareData: Sasol R205.66, Datatec R60.55 and
  Satrix 40 R99.30. The Satrix check passed. The 27 November row in the
  morning exports was incomplete; these files were daily series, not a
  five-minute import.
- **08:11 and 08:13:** Two SENS recovery reports completed and matched their
  scheduler IDs and source-manifest hashes: the recovered 23 November slot
  and the 27 November morning slot.
- **09:29 and 09:35:** Two `NEWS_CAPTURE` packets were retained in
  `PREPARED` state. The contemporaneous handover verified a Sasol SENS to
  Backtest Lab handoff but did not verify a fresh five-minute ViewPoint
  import.
- **17:15–17:16:** The scheduled dashboard reload completed. Its receipt
  records healthy startup, read-only API checks with zero model calls, the
  IRESS Sasol close, and browser smoke; it ended `RELOAD_COMPLETE` at
  17:16:18.
- **20:55 and 20:59:** Additional ViewPoint exports for Sasol (608 rows) and
  Satrix 40 (609 rows) matched the dashboard's retained price-only imports.
  Chart-table volume was not imported. The 21:02 result is retrospective
  descriptive research, not the missing morning five-minute evidence.

The best-supported companion morning activity is SENS recovery and
news/event-window preparation. I found no signed receipt that proves this was
the unidentified manual research sign-off described in the planning chat.
That sign-off and the fresh morning five-minute ViewPoint import remain
**unverified** and continue to hold operational baseline promotion. They do
not invalidate this isolated M1 audit.

## Validation and isolation

- Focused planner, policy, component replay, exact replay, hypothesis,
  integration and instrument suites: **63 passed**.
- Full offline suite: **2,329 passed, 5 skipped**, exit 0.
- Protected artifacts: **54 checked, no failures**. Fifteen files used the
  checker's permitted CRLF-to-LF comparison normalization.
- Frozen-H1 browser check: **PASS**; exact H1 selection and mismatch cases,
  zero network requests.
- Isolated Edge dashboard smoke: **PASS**; 78 local GETs, zero page errors,
  three automatic refresh/action POSTs blocked before reaching the server.
  One close-time presence lease was received by the isolated process and is
  in-memory only. No operational writes or orders occurred.
- JavaScript syntax and `git diff --check`: **PASS**.
- Development used port 5001, a separate local SQLite database,
  `APP_MODE=DEVELOPMENT`, disabled workers, no broker credentials and no
  live execution. The development server was stopped after the smoke.

## Boundaries

Operational master, PostgreSQL data, protected hypotheses, credentials,
collectors and schedules remain unchanged. There was no operational restart,
migration, merge, push, deployment or broker action. M2 and Project B
implementation remain gated on separate authorization. The detailed
M1 acceptance report and browser evidence are in the 29 November Codex task
workspace under `outputs/M1_ACCEPTANCE_REPORT.md` and `work/m1/evidence/`.
