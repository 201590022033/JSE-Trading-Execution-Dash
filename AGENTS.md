## Single operational checkout — 11 December 2026

Use `C:\Users\Deon\Documents\GitHub\JSE-Trading-Execution-Dash` on
`master` as the single checkout for Project B implementation and operation.
Do not create a linked development or release worktree without a new owner
instruction. References to separate checkouts in older handoffs are historical.
Keep test stores and generated evidence isolated from operational runtime data.

## Project B operational ownership and release workflow — 10 December 2026

The 10 December owner GO authorizes this takeover's selective integration and
controlled promotion into the operational `master`. It does not change the
manual-only broker submission boundary. The 5 December [Project B owner
directive](https://github.com/201590022033/JSE-Trading-Execution-Dash/issues/1)
continues to accept retained native ALSI/ALMI evidence for implementation and
ends repeated login, CSV, recapture, and historical acceptance requests.

- Operational authority: `C:\Users\Deon\Documents\GitHub\JSE-Trading-Execution-Dash`,
  branch `master`, loopback port 5000, `SHADOW`, PostgreSQL `localhost:5433/trading`.
- Review the current `origin/master` tip and the local worktree before
  beginning implementation. Preserve existing work and record the rollback
  revision before applying a release.
- Review exact file and commit differences for every candidate. Do not merge
  historical branches wholesale. Keep credentials, profiles, runtime databases,
  broker exports, private snapshots, and logs out of commits.
- For an operational application release, verify the clean operational base,
  retain a rollback reference, review the code and runtime-path diff, then use
  `scripts/restart_dashboard.ps1 -WhatIf` followed by the supported graceful
  restart. Confirm the loaded code revision, one port-5000 listener, SHADOW
  mode, database identity, collector ownership, and scheduled-task state.
- The retained research database at `localhost:55432/trading_local_20261015`
  is historical and read-only. Keep its transactions explicitly read-only and
  separate from operational writes on port 5433. Do not migrate or reconcile
  either database as part of an application release.
- Keep ViewPoint under the existing serialized collector and its dedicated
  profile. Preserve normal authentication, the equity worksheet, and the
  scheduled morning report. Use the audited one-shot recovery control for a
  failed collector, and leave the automatic attempt limit intact.
- M3 formal acceptance, M4 empirical research, current native data, native
  PB01, and overall M6 acceptance retain their recorded evidence status.
  Project A M7 follows the accepted Project B gates; do not create another
  preparation milestone.

These controls document the current takeover. Later operational promotions
follow the then-current owner authorization and release procedure.

## Current Project B and email handoff — 30 November 2026

Read `docs/email_report/CONTEXT.md` and `docs/email_report/PLAN.md` before
repeating Project B or email-report discovery. The owner authorized M1–M6 work
in the isolated development worktree; the older M2 authorization note below is
historical. M3 formal foundation acceptance and operational promotion remain
open. Protect existing broker sessions, data and research gates.

## Owner-authorized master roadmap — M1 — 29 November 2026

M0 preparation is complete. The owner authorized M1, the existing user-journey
audit and repairs, after reviewing the M0 handoff. M1 is complete in the
isolated `development` worktree; its checkpoint is `docs/m1/M1_EXECUTION.md`.
It is separate from the repository's Strategy Radar and research milestone
numbering. M2 is not authorized. Preserve operational master, frozen research
gates, manual-only broker submission and the existing runtime.

## M0 preparation in the development worktree — 29 November 2026

For M0 preparation only, read `docs/m0/M0_PREPARATION.md`,
`docs/m0/CURRENT_MILESTONE.md` and `docs/m0/COMPATIBILITY_MATRIX.md` alongside
the governing architecture and research documents below. The attached M0 GO
pack limited that preparation to the isolated `development` worktree. It did
not authorize operational promotion. Existing project and research gates
retain their status.

## AI series handoff — 17 November 2026

The owner requested the separate AI series for integrated local AI research.
Read `docs/ai/README.md`, `docs/ai/CONTEXT.md`, `docs/ai/EXECUTION.md` and the
active prompt under `docs/ai/milestones/`. `docs/ai/START.md` is the complete
implementation-task handoff. AI1 is ready for the owner's selected Terra Light
implementation task. Execute each milestone end to end and continue sequentially
without repeated user prods. Preserve Xebra/Zebra, the five-minute ticker,
ViewPoint/OST/IRESS settings and sessions, all running processes, existing local
data from every source, and the nine frozen modules listed in CONTEXT.md.
An issue accessing a new source cannot pause existing collection or create a
new permission dependency for retained data. Earlier research and Strategy Radar
series keep their recorded status. Planning and real runtime evidence are
tracked separately in `docs/ai/STATUS.md`.

## Strategy Radar planning handoff — 6 November 2026

For the new radar/dashboard/ingestion/manual-alert work, read `docs/strategy-radar/README.md` and `docs/strategy-radar/HIERARCHY.md`, then the active Strategy Radar milestone brief. This is a separate named M-series from the existing research redesign. Strategy Radar M1 is planned, not active until the user says go; prior research and R12/P1 statuses remain below. Preserve existing uncommitted changes.

## Source-reviewed outcomes and price context — 28 October 2026

The Israeli vote ended before the original watch; its individual item now has
an attributed retrospective source review. A Fed-watch descriptive plan uses
newly retained 27 October IRESS Sasol and Satrix 40 closes, saved before the
pending decision. Public STX40 close differs; no numerical model forecast or
later paired result exists. The local source-specific reviewer and dashboard
preserve raw hashes, actual clocks, missing pairs and revisions. R12 remains
ACTIVE/PARTIAL and P1 open. See `docs/changes/2026-10-28-event-outcome-price-context.md`
and ADR0089. Next: review actual Fed and US election outcomes, capture later
source-specific prices, and prepare a real prospective P1 numerical candidate.

## Individual event watches — 28 October 2026

The radar now splits recognizable multi-event headlines into separate, source-cited
watches and keeps dated split or single events active through their own dates.
The Israeli vote is a retrospective expired item; the US election remains active
through 3 November. Original watches, source clocks, model attempts and prior
expiry records remain intact. Later dates and conflicts retain their actual
review times; no Qwen call, model fit or human outcome was made. R12 remains
ACTIVE/PARTIAL; P1 remains open. Next: collect actual event outcomes and, if
pursuing price learning, freeze a prospective numerical hypothesis and comparator.
See `docs/changes/2026-10-28-individual-event-watches.md` and ADR0088.

## First prospective source review — 28 October 2026

The owner requested reviewing follow-ups and evaluating event-text learning.
Four assistant source reviews now cover the three watches; five source captures
retain publication and acquisition clocks. The Fed decision is still pending;
the Israeli vote ended before the combined watch and the US vote outlives its
expiry. The Sasol question is not a specific event in the retained headline.
On four previously seen headlines Qwen matches two assistant assessments; this
is diagnostic, not independent accuracy. No price prediction or later price
outcome exists to score P1, and no model call or fit was made. R12 remains
ACTIVE/PARTIAL; P1 remains open. See
`docs/changes/2026-10-28-prospective-radar-review.md`.

## Cited event reading and prospective watches — 28 October 2026

The radar now runs a separate four-call daily source-cited event-reading lane
and tracks later related sources and expiry. It accepts unlinked and
headline-only sources, preserves partial dates and model errors, and labels a
literal forward-wording fallback separately. Eight retained diagnostic cases
matched six assistant assessments; the false commentary selection and missed
Fed-rate headline remain visible. The first daily event parent used four calls;
three conditional watches include a flagged commentary item and the source
fallback. The first normal screening parent also completed four pairs and four
individual rechecks. R12 remains ACTIVE/PARTIAL; P1 remains open. See ADR0086
and `docs/changes/2026-10-28-cited-event-reading.md`.

## Individual radar rechecks and IRESS event alignment — 27 October 2026

Four current source misses all matched on exact individual rechecks; the original
pairs reproduced the misses. One separate wrong-event control still failed alone.
New daily parents preserve four pair calls and may add at most four idle-only
single rechecks for source-supported disagreements, retaining both responses.
The current review displays its four rechecks; the first new daily parent remains
pending. Source cards expose retained headlines, issuer/sector links, source and
unconfirmed mentioned dates. Nineteen diagnostic calls were separately registered;
no model forecast or training improvement is claimed. The separate research
workspace aligned 45 Sasol disclosures and 12 CPI releases to 600 IRESS sessions.
R12 stays ACTIVE/PARTIAL; P1 remains open. See ADR0085 and
`docs/changes/2026-10-27-source-rechecks-and-event-cards.md`.

## Boolean-only source screening — 27 October 2026

At the owner's request, the known errors were addressed without waiting for a
new day. The revised per-source protocol asks only true/false and derives source
type from retained host metadata. On the same development packet it matched the
frozen assistant assessment 7/8 versus 5/8 before; a different held-out packet
matched 6/8. One false positive and two false negatives remain. These small
assistant assessments are not independent accuracy or forecasting evidence.
A separate current-packet review returned 4/8 model matches; the four false
answers conflict with host-supported source links and remain visible as such.
The new version is selected for experimental annotations only, with the same
four-call daily budget and no source suppression. The old broad hold and today's
spent slot remain. R12 remains ACTIVE/PARTIAL and P1 is open. See
`docs/changes/2026-10-27-boolean-source-screening.md`, ADR0084 and
`docs/research/SOURCE_SPECIFIC_RADAR.md`.

## Source-specific batch radar — 27 October 2026

The new worker freezes up to eight source items and uses at most four two-item
calls under one daily parent. Model errors affect individual annotations only;
retained news and confirmed calendar leads remain visible. Two disjoint packets
produced 5/8 development and 6/8 held-out matches against preregistered
assistant assessments, with three false positives and two misses in total.
The path is enabled as an experimental source annotation, not a qualified
relevance model, forecast, watch generator or trading signal. The old broad
request hold and today's spent slot remain. The first real daily batch is
pending its next eligible idle date. 1,557 offline / 99 focused / 54 protected
checks passed; R12 remains ACTIVE/PARTIAL and P1 remains open. See
`docs/changes/2026-10-27-source-specific-batch-radar.md`, ADR0083 and
`docs/research/SOURCE_SPECIFIC_RADAR.md`.

## Request and packet-width comparison — 27 October 2026

The four approved local Qwen calls are complete. The existing broad request
selected both candidates in the two-item packet but 0/8 in the full packet;
the explicit Sasol AGM request selected the correct item at both widths. This
is one retained packet with assistant assessments, not independent accuracy
or forecasting evidence. The broad two-item case had no negative controls.
Earlier responses, the spent daily slot and the exact-request hold remain.
The separately documented next fix plans source-specific tasks in two-item batches,
per-item failure handling and a complete merged eight-item validation. No future
model calls were authorized by the completed comparison. R12 remains the sole
ACTIVE/PARTIAL milestone; P1 remains open. See
`docs/changes/2026-10-27-request-width-comparison.md`, ADR0082 and
`docs/research/REAL_SCREEN_BATCH_FIX_PLAN.md`.

## First real screening reviewed — 27 October 2026

The owner-approved one-call real packet returned 0/8 matches despite the 8/8
narrow event checks. A source assessment frozen before generation disagrees;
it is explicitly assistant review, not human ground truth or training labels.
The exact broad request/model is held pending correction; source collection,
calendar clocks and source leads continue. Source intake now excludes stale
headlines from current watches without deleting research history, reuses known
calendar references without duplicate watches, and checks each news item separately.
1,533 offline / 74 focused / 5 private spender tests and 54 protected checks pass.
The one extra call and all earlier budgets/receipts are preserved. A historical
Sasol calendar date discrepancy is flagged without rewriting frozen evidence.
R12 stays sole ACTIVE/PARTIAL; P1 open. Next: the proposed four-call request/width
comparison; no further inference is queued. See
`docs/changes/2026-10-27-first-real-screen-review.md` and ADR0081.

## Qwen relevance correction verified — 27 October 2026

The explicit boolean protocol passes all eight frozen native source-relevance
checks, including unrelated issuer, wrong event, unsupported facts and reversed
candidate order. Exactly eight newly approved foreground calls were used; the
same batch resumes after a memory wait and cannot make a ninth call. Earlier
six attempts and today's spent discovery slot remain. No model weights or
trading defaults changed. 1,526 full offline tests, 67 focused tests and 54
protected checks pass. The live local dashboard shows 8/8 checks, two confirmed
calendar events and eight source leads. Narrow relevance qualification is
established; broad news accuracy, forecasts and P1 acceptance remain open.
R12 stays sole ACTIVE/PARTIAL. See
`docs/changes/2026-10-27-qwen-boolean-relevance.md` and ADR0080.

## Source radar restored; Qwen selection unqualified — 27 October 2026

Confirmed calendar dates and recent retained source leads now appear independently
of failed model extraction. Native verification completed exactly four approved
foreground calls: one selection pass, two abstention failures, one private real
packet diagnostic. No model watch or qualification was published; both historical
failures remain. A repeat invocation makes no fifth call. Routine ten-minute
idle, two CPU threads and memory limits remain unchanged. Two sourced calendar
events and eight news leads are visible; 1,519 offline tests and 54 protected
checks pass. The Sasol paired definition remains intact. R12 stays the sole
ACTIVE/PARTIAL milestone; P1 remains open. See
`docs/changes/2026-10-27-host-grounded-radar.md` and ADR0079.

## IRESS 600-session target met — 27 October 2026

Owner authorized finishing the signed-in ViewPoint capture here. A native 645-row
SOL.JSE daily CSV now supplies 600 completed sessions, 4 June 2024–26 October 2026,
through the existing installer/collector and accepted local PostgreSQL ingress.
Live row excluded; all raw bytes and 64 earlier source/capture hashes preserved.
All five OST series remain separate, Open null. Prior 324-session IRESS overlap
has zero revisions; all 600 OST/IRESS closes agree, with H/L/volume differences
retained. 79 focused tests pass; readiness/alignment/history-target checks pass.
No paper worker/model fit/cloud upload or strategy gate change. R12 remains sole
ACTIVE/PARTIAL; P1 and radar native correction checks remain separate. See
`docs/changes/2026-10-27-iress-600-history-complete.md`.

## Radar citation correction — 27 October 2026

Owner authorized fixing the observed Qwen response failure. Typed named fields
replace the ambiguous string-array probe; exact date/source/quote checks remain.
The original failed generation is retained. Corrective v2 has one immutable
three-probe contract, with reservations and passes scoped to that contract.
1,510 offline tests and 54 protected checks pass. Native v2 validation is still
0/3, waiting for ten minutes idle; no corrected-model success or forecast skill
is claimed. Memory/profile/idle controls and daily discovery budget are unchanged.
R12 remains ACTIVE/PARTIAL; P1 remains open. See ADR0078 and
`docs/changes/2026-10-27-radar-citation-correction.md`.

## Anticipatory advisory radar — 27 October 2026

Owner authorized the first radar integration slice. The existing calendar and
Hermes source archive now feed a separate cited discovery/watch lane and the
Market AI / News radar panel. Recurring public captures run at 08:00/12:00/16:00
SAST; the first real capture retained 25 articles (23 new identities). Scope is
18 curated issuers across nine sectors. Literal sector-topic navigation also
supports macro/industry watches without inventing affected issuer links.

The small Qwen worker is installed with 3.5-GiB free-memory and ten-minute idle
requirements, owned-process cancellation and bounded real-source qualification.
Native qualification is still pending idle: no production discovery or forecast
accuracy is claimed. Daily discovery has a spent-on-reservation budget; failed
attempts remain visible. Confirmed dates get immutable 48h/24h radar preparation;
unconfirmed dates and unscheduled watches stay distinct. Read-only UI/API never
starts model work. R12 remains the sole ACTIVE/PARTIAL milestone; P1 stays open.

The original calendar core is frozen by the Sasol paired experiment and remains
byte-identical. Extra warning preparation lives in the radar extension. Native
verification confirms the paired definition matches and the operational UI is
restored. One intermediate missed 48h legacy receipt from browser verification
is retained honestly; no experiment definition or old attempt was rewritten.
See docs/research/ANTICIPATORY_RADAR.md, ADR0077 and the operating checkpoint.

# AGENTS.md — Mandatory Entry Point

## Current context — 5 October 2026

The requirements below remain governing constraints. This reconciliation adds navigation/current context without weakening the original safety or evidence rules.

The current system centers on the canonical paper workflow, exact strategy lineage, local daily OHLCV collection and isolated AI/news research. The six-family local backtest/radar loop remains proposed; no validated profitability, automatic promotion or Live execution is established. See [current project state](docs/CURRENT_STATE.md) and [document index](docs/DOCUMENTATION_INDEX.md).

---

This repository is an **Adaptive South African Market Intelligence Platform**, not a generic trading bot.

## Before changing code
Read, in order:
1. `AGENTS.md`
2. `docs/agent/CONSTITUTION.md`
3. `docs/architecture/CURRENT_ARCHITECTURE.md`
4. `docs/architecture/TARGET_ARCHITECTURE.md`
5. `docs/roadmap/ROADMAP.md`
6. `docs/roadmap/CURRENT_MILESTONE.md`
7. Only domain docs relevant to the active milestone.

`MASTER_VSCODE_AGENT_PROMPT.md` was referenced by the earlier handoff but is not present in this checkout. Do not invent its contents; use the mandatory files above and the Constitution as the available governing contract.

## Non-negotiable rules
- Evolve existing code; do not rewrite without an ADR.
- Exactly one ACTIVE milestone at a time. Finish, test, document and commit it before advancing.
- Preserve legacy signal behavior as a benchmark; adaptive signals remain shadow-only until evidence supports promotion.
- Never commit or expose `.env`, credentials, API keys, browser profiles or cookies.
- Broker integrations remain read-only/paper/shadow. Never place live orders during this roadmap.
- Do not bypass CAPTCHAs, access controls or private-community restrictions.
- Do not claim accuracy without walk-forward evidence, costs/slippage context, sample size and uncertainty.
