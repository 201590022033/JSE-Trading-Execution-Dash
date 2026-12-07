## Owner-authorised Top 40 universe — 4 December 2026

Shared selection and collection eligibility is wired in production and development.
Existing milestone statuses are unchanged. See [scope and evidence](../changes/2026-12-04-top40-universe.md).

## Zebra panel and Windows dashboard listener reliability — 28 November 2026

The read-only Zebra panel uses a compact 600-session summary and separate
volume reconciliation. Slow results are bounded and retried independently;
the dashboard does not need a live quote or collector action to display them.
On Windows' threading server, the dashboard claims its listener exclusively
before background workers start, preventing stale same-port Werkzeug processes
from serving a different revision. See the
[verification record](../changes/2026-11-28-zebra-panel-read-reliability.md).

## M10 manual ViewPoint CSV evidence — 12 November 2026

The local Radar upload accepts a manually supplied ViewPoint chart-table CSV,
retains its bytes by SHA-256, and stores the original row values alongside
normalized bars using the owner's accepted interpretation: ZAR cents, shares,
and UTC `Date` as interval start. The eight MTN.JSE rows feed local research
shadow; their convention is explicitly attributed to the operator. Normal
freshness rules still prevent stale bars from posing as current quotes. No
unattended collection, login automation or keepalive was added; the exact
browser idle timeout remains unknown. See the [M10 CSV/session change
note](../changes/2026-11-12-viewpoint-csv-import-and-session-review.md).

## M5 research context — 5 November 2026

The component research lane can read optional, source-clocked SENS, Hermes and calendar evidence into training-only proposer context. Reconstructed Brent and USD/ZAR captures provide a separately labelled descriptive overlay; price-only studies do not depend on them. Read-only dashboard routes expose saved coverage and comparisons. No model or broker operation is triggered by reads. See ADR0094 and `docs/changes/2026-11-05-m5-macro-proxy-cycle.md`.

## Public SENS source delivery — 28 October 2026

The local radar capture slots consume a bounded, replay-verified public SENS
discovery export from the separate research workspace. Source and dashboard
receipt clocks stay distinct, and date-only stale or future headlines remain
visible without becoming current model inputs. This advisory delivery does not
change Qwen budgets, forecasts or trading. See ADR0091.

## Generic commentary held for source review — 28 October 2026

The cited event-reading host now holds a narrow set of generic question phrases
for review rather than creating a specific event watch. It preserves model
responses, source leads and existing watches; event-bearing phrases and missing
dates remain eligible for their normal review path. See ADR0090.

## Source-reviewed outcomes and price context — 28 October 2026

Radar can retain attributed source-reported occurrences, including an already
linked pre-watch source for an event whose date ended before the watch. A
separate read-only adapter reuses native IRESS parsing and the existing
prospective-price archive for same-source paired Sasol/ETF observations.
Frozen reference hashes and receipt clocks remain distinct; later endpoint
revisions and missing pairs are surfaced. The radar API displays descriptive
context only, with no model calls or trading weights. The existing IRESS/OST
calendar forecast scorer and its source contract remain unchanged. See
[ADR0089](../adr/0089-event-outcome-and-paired-price-context.md).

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

## Assistant source reviews — 28 October 2026

The radar attaches explicitly attributed assistant source reviews to existing
watches without altering human outcome assertions. Review citations retain
source publication, actual capture and first local availability separately;
later-imported earlier captures are not presented as newly acquired. Manual
semantic links are distinguished from automatic phrase/word matches. Original
watch input packets remain reviewable after the fresh-feed window. No model
call, fit or trade is triggered by a read or source review. See
[review](../changes/2026-10-28-prospective-radar-review.md).

## Cited event reading and prospective watches — 28 October 2026

Alongside the existing daily source-screening parent, an independently bounded
event-reading parent freezes up to 100 fresh source receipts and spends up to
four idle-only Qwen calls per local day. Individual cited suggestions, literal
source-wording fallbacks, later-source links and expiry observations are
append-only advisory records; dashboard reads never invoke a model. The
dedicated five-minute radar clock scans follow-ups without asserting an outcome.
Direct source/issuer/date checks and actual saved clocks are retained. R12 is
ACTIVE/PARTIAL and P1 is open. See [ADR0086](../adr/0086-cited-event-reading-and-follow-up.md).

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

## P1 conditional pilot — 21 October2026

Owner authorized P1; ViewPoint is currently unavailable. Independent research
completed a conditional pilot using14 source-clock leads and250 IRESS sessions.
16 engine attempts are recorded. The frozen candidate underperformed its baseline;
numerical result INCONCLUSIVE, P1 acceptance DATA_BLOCKED. Two model trials yielded
no supported candidates; Yahoo exact history remains quarantined.298 research
tests/54 protected checks pass. See [report](../research/P1_PILOT_2026_10_21.md).
No additional login needed now; no executing model/runtime/schedule change.
P1 qualification remains next; R12 stays sole ACTIVE/PARTIAL. Local checkpoint.

## R5b bounded refinement delivered for review — 21 October2026

Owner authorized R5b, commit and push. Independent research now coordinates finite
parent→training diagnosis→proposal→native campaign→decision→successor chains and
scoped lesson memory.278 research tests,21 synthetic engine attempts across three
generations and54 protected checks pass. See
[checkpoint](../research/R5B_REFINEMENT_2026_10_21.md).
No executing model, strategy, runtime or schedule change; no real accuracy or
accepted P1/release. P1 is next proposed; R3c is separate. R12 stays sole ACTIVE/PARTIAL.

## X5 observed execution feedback — 20 October 2026, for review

Owner requested X5. Shared-core0.4.0 adds immutable observed feedback; an explicit
append-only outbox/receiver returns idempotent batch receipts and durable sender
checkpoints. Decision/no-setup/risk/order/fill/cost/exit/correction provenance is
retained with causal as-of availability. No automatic learning/activation occurs.
All examples are synthetic; operational capture and real X3/X4 release acceptance
remain pending. R12 remains the sole ACTIVE/PARTIAL milestone. See
[checkpoint](../changes/X5_EXECUTION_FEEDBACK_2026_10_20.md),
[protocol](../research/X5_EXECUTION_FEEDBACK.md),
[ADR0076](../adr/0076-observed-execution-feedback-round-trip.md).
All numbered X software slices are delivered for review; research/P1, P2
operational shakedown and U1 reporting remain separate. Stop for owner review.

## X4 inactive StrategyRelease evaluator — 20 October 2026, for review

Owner authorized X4 and a GitHub push. Shared-core0.3.0 adds immutable strategy,
component and exact mapping contracts without changing earlier v1 identities.
The explicit inactive adapter reuses the existing Swing policy and verifies
frozen full-result parity, exact capabilities and current-as-of source/admission
timing. All qualification examples are synthetic; real research release acceptance
and operational activation remain pending. R12 remains sole ACTIVE/PARTIAL.
See [checkpoint](../changes/X4_INACTIVE_STRATEGY_EVALUATOR_2026_10_20.md),
[protocol](../research/X4_INACTIVE_STRATEGY_EVALUATOR.md),
[ADR0075](../adr/0075-inactive-strategy-release-boundary.md).
X5 feedback is the only remaining numbered X card. Research/P1, P2 operational
shakedown and U1 reporting remain separate. Stop after the authorized GitHub push.

## X3 reviewed radar evaluator — 20 October 2026, for owner review

Owner requested X3. Software is delivered: bounded frozen-JSON evaluator,
explicit current-radar adapter, separate review/selection/rollback journal and
source-bound decision feedback. Synthetic same-snapshot and lifecycle tests pass.
No compatible real accepted research artifact was supplied: real-artifact review
and production adoption remain pending. R12 remains the sole ACTIVE/PARTIAL
milestone; legacy defaults/runtime remain unchanged. See
[checkpoint](../changes/X3_REVIEWED_RADAR_EVALUATOR_2026_10_20.md),
[protocol](../research/X3_REVIEWED_RADAR_EVALUATOR.md) and
[ADR0074](../adr/0074-reviewed-radar-release-evaluation.md).
Stop for owner review. X4 and X5 are the two remaining numbered execution cards;
research R/P1, P2 operational shakedown and U1 reporting are separate.

## X2 inactive release inbox — 20 October 2026, for owner review

`application.release_inbox` and the explicit one-package CLI validate transport,
shared v1 contracts, consumer-owned support profiles and referenced JSON bytes.
A dedicated local SQLite store atomically retains the complete package, immutable
INACTIVE registry record and acknowledgement; it is separate from runtime/account
databases. No route, startup import, watcher, scorer/model execution or activation
is wired. Shared-core 0.2.0, current research-summary endpoint, strategy defaults
and services are unchanged. R12 remains sole ACTIVE/PARTIAL. See [ADR0073](../adr/0073-inactive-radar-package-inbox.md),
[protocol](../research/X2_INACTIVE_RELEASE_INBOX.md) and [checkpoint](../changes/X2_INACTIVE_RELEASE_INBOX_2026_10_20.md).

## X1b pure legacy scorer — 20 October 2026, for owner review

Shared core 0.2.0 adds `legacy-news-v1`: pure keyword/mention scoring and
normalization of caller-supplied assessments, with immutable provenance and
pinned original/hand-answer parity fixtures. The execution analyzer remains
unchanged; nothing imports the package at runtime. X1a contract schemas/IDs,
R12 issuer guards, source weights and strategy defaults are unchanged. R12 is
still the sole ACTIVE/PARTIAL milestone. See [ADR0072](../adr/0072-pure-legacy-news-scorer.md)
and [checkpoint](../changes/X1B_PURE_LEGACY_NEWS_2026_10_20.md).

## Operational Sasol paired refinement — 20 October 2026

The fixed baseline/candidate numerical shadow loop is implemented and active on real local source data. One change only: relative-volume threshold>1.2 versus>1.0; other1.1/1.2 rules fixed,3-observed-session horizon. The existing five-minute clock records controls, paired outcomes and comparative reviews. Native:1episode, bothNO_SETUP,0/20informative pairs; no further software prerequisite to collecting this experiment. Source dates/actual receipts, whole feature dependencies, executable hashes and revision exclusions are frozen; independent source/time and integration reviews passed.1355safe tests/54protected checks pass; dashboard verified. This is sampled-path exploratory numerical research with assumed costs, no model training, promotion or Live execution. R12 remains the sole ACTIVE/PARTIAL milestone for broader news/historical/execution evidence. See [operating record](../research/SASOL_PAIRED_REFINEMENT_2026_10_20.md) and ADR0070. Earlier checkpoints below remain historical.

## Evidence-bound learning coordinator — 20 October 2026

R12 remains the sole ACTIVE/PARTIAL milestone. The existing light clock now records idempotent weekly/evidence-triggered training reviews and source-linked lesson memory, with separate news/Swing acceptance checks. Heldout labels do not enter adaptive memory; prior lessons cannot become news citations. The older Swing validator now enforces one changed parameter. Native PostgreSQL shows1review/0lessons/0adjudicated targets, correctly WAITING. The21–28October frozen protocol and four acquisition attempts remain unchanged. A calibrated Qwen actual-source trial is queued behind10-minute idle/3.5GiB gates; production llama3 remains unchanged.1330safe tests/54protected checks pass. No executable candidate, learned weights, source unpause or trading promotion is claimed. See [operating record](../research/HERMES_COORDINATOR_2026_10_20.md) and ADR0069.

## Research software continuation — 20 October 2026

The existing paper-record repository now stores immutable calendar as-of references, prospective source endpoints, close-only benchmark outcomes and revision overlays. The light calendar clock runs deterministic scoring without retrieval/model/trading work. New protected news-plan/review/adjudication actions and read-only status extend the existing weekly research API; Market AI / News provides blinded review controls. Protocol/guard/corpus hashes bind a future evaluation to its preregistration. Human assertions and AI suggestions remain separate; source pause and zero weights persist.

Whole-source IRESS routing accepts registered cash-share candidates with exact lineage while preserving canonical OST. An explicit duplicate-only transformation archives native/derived bytes and survives v3 normalization/ingest. The current configured universe remains Sasol-only. A separate bounded small-model calibration passed one synthetic generation; the hourly production profile is unchanged. See [ADR0068](../adr/0068-prospective-reviews-and-calendar-price-outcomes.md) and [native operating evidence](../research/PROSPECTIVE_LEARNING_COMPLETION_2026_10_20.md).

## Cited expectations and daily import routine — 19 October 2026

R12 remains the sole ACTIVE/PARTIAL milestone. Source-bound local Ollama draft preparation, strict citation/issuer/numerical checks and explicit operator freeze are implemented; outcome scoring and learned weights remain pending. The hourly idle task is enabled with two CPU threads, owned-process cancellation and a 7 GiB free-RAM start gate. Current free RAM is about 4 GiB: actual inference is waiting, with zero new model calls. A weekday08:00SAST internal-calendar routine and persistent red import button provide a copyable broker-login/capture prompt. Published Top5 changes queue source/evidence requests and preserve prior candidates; the actual fresh universe is still Sasol-only, the ranking is stale, and eight pilot/context requests exist. Five-share price-row planning is1.92MB, distinct from109MB runtime/4.66GB models and raw/news/backup growth. Browser/API/native clock verification, 1207 safe tests and 54 protected artifacts pass. Existing weekly source pause was restored after an earlier explicit source-toggle POST; source writes now require operator authority and strict boolean input. No B5/AI/execution promotion. See [operating record](../research/SOURCED_EXPECTATIONS_AND_DAILY_IMPORTS.md) and ADR0067.

## Internal early-warning calendar and news testing — 19 October 2026

R12 remains ACTIVE/PARTIAL. Market AI / News now shows a source-bound research calendar with separately confirmed dates, optional frozen expectations and append-only warning/acknowledgement records. The light local five-minute clock runs while signed in, without model/provider/paper calls; heavy work retains idle gating. Three official date-only events are installed: Sasol quarterly22Oct, AGM13Nov and SARB19Nov. Actual sources/receipts, native PostgreSQL restart/idempotence and Windows taskresult0 are verified. A late seven-day Sasol window is marked missed. Fresh public-feed capture retains25articles, expanding the biased review corpus to27articles/486pairs, still0labels/noholdout/learnedweights.147focused/1115fullsafe/54protected checks pass; browser verified. Next is the prospective prediction/trigger/outcome radar, not yet an active news-to-price learning loop. Weekly source remains paused; B5/AI/execution gates unchanged. See [calendar operating and next-learning record](../research/RESEARCH_EARLY_WARNING_CALENDAR.md) and ADR0066.

## Local Hermes evidence foundation — 16 October 2026

R12 remains the sole ACTIVE/PARTIAL milestone. The owner-requested local Hermes first slice now has durable scientific experiment storage, a hash-bound retained-excerpt review corpus, blinded human label queue/import, descriptive frozen-guard evaluation and a read-only dashboard summary. Native PostgreSQL restart/idempotence/exclusive-lock proof passes. Actual first run: two retained articles, 36 article/share examples, zero reviewed labels, one DRAFT experiment; INCONCLUSIVE, no learned weights or model calls. Future weekly ingress preserves bounded normalized supplied articles including zero-case scans; legacy missing denominators stay explicit. Full safe suite:1058 pass; final focused suite:91 pass;54 protected checks pass. No source unpause, new supervisor schedule, B5/historical AI admission or execution change. Next: prospective denominator, independent adjudicated labels and grouped chronological holdout before evaluating a candidate or scheduling either Hermes supervisor. See [local Hermes operating record](../research/LOCAL_HERMES_FOUNDATION.md) and ADR0065.

## X1a shared contract boundary — 20 October 2026, for owner review

`packages/jse_intelligence_core` is an installable Python 0.1.0 distribution with
no runtime dependencies or application imports. Immutable SectorScope,
EvidenceReference and RadarReleaseManifest v1 records define explicit product
scope, provenance/time uncertainty and inert release identities/compatibility.
No runtime imports it; scoring, strategy, provider/database configuration and
activation remain unchanged. This is a bounded continuation of sole
ACTIVE/PARTIAL R12. See [ADR0071](../adr/0071-shared-intelligence-contract-boundary.md)
and [schema/API](../../packages/jse_intelligence_core/README.md). X1b scorer
characterization/extraction is proposed only, pending owner review.

# Current architecture — local placement override, 15 October 2026

The new owner-authorized local lineage uses one isolated PostgreSQL18 cluster on loopback55432 for dashboard and paper worker. Private acceptance requires the matching database/account, LOCAL/LOCAL_UPLOAD and explicit provider/model disable switches. Windows worker/backup tasks require10minutesidle; interactive news inference has zero budget. Railway web/worker source connections and cron are removed; original inactive volume retained. No hosted ledger was restored. See [local operating guide](../research/LOCAL_PC_OPERATING_GUIDE.md). Earlier cloud diagrams below are historical checkpoints.

Use [current state](../CURRENT_STATE.md) for the operating snapshot and [target architecture](TARGET_ARCHITECTURE.md) for work not yet implemented. Earlier accumulated milestone notes are preserved in [the checkpoint archive](../history/CURRENT_ARCHITECTURE_PRE_2026-10-05.md).

## Canonical decision path

```mermaid
flowchart LR
    Inputs[Canonical instruments and causal evidence] --> Rank[M13 opportunity ranking]
    Rank --> Policy[M14 TradePolicy]
    Policy --> Risk[M15 RiskEngine veto]
    Risk --> Size[Paper sizing]
    Size --> Paper[Paper broker and durable ledger]
    Paper --> Outcomes[Attributed matured outcomes and M11 evaluation]
    Targets[M16 evaluation targets] -. requirements .-> Outcomes
    Profiles[Immutable Strategy Profile ID and version] -. lineage .-> Rank
    Ledger[Shared persistence] --> UI[Dashboard and read-only Top-5 API]
    Paper --> Ledger
```

Relevant code lives in `application/opportunities/`, `domain/evaluation/`, `domain/policy/`, `domain/risk/`, `domain/strategy/`, `domain/broker/` and `persistence/`. `app.py` composes Flask/SocketIO and API blueprints. Default Top-5 reads committed worker state when the paper loop is configured; a web refresh is not another trading cycle.

M13–M16 contracts are preserved. Registry references carry both `strategy_profile_id` and `strategy_profile_version`; selecting a card does not activate another decision engine. No broad strategy-column migration was added: compatible immutable records carry exact lineage, and old records stay unattributed. See [strategy profiles](../research/STRATEGY_PROFILES.md).

## Research lanes

R2's `/api/v1/learning/overview` exposes a bounded aggregate projection of existing frozen Swing decisions, 3/4/5-session labels, controls and AI sample counts. Runtime/database ownership is explicit. A configured local dashboard reads the pinned Railway public status endpoints without credentials or account fields; hosted services read their own repository. The relocated Windows collector uses the main checkout with preserved ignored receipts/configuration. No rules, database ownership or worker schedules changed. See [daily learning connection](../research/DAILY_LEARNING_CONNECTION.md) and ADR 0052.

The local backtest evidence panel in Trading Strategies reads a fixed, bounded `dashboard-summary.json` through GET `/api/v1/local-backtest/research-summary`. `LOCAL_BACKTEST_REPORT_DIR` configures its directory; absence or invalid content produces an explicit unavailable state. The offline exporter admits only the owner-approved B5 partial-close projection and matching conditional reference/comparison. Refresh does not execute replay or provider calls. B5 real-data admission remains false, and IG access is separately unverified. See [R1 operating interface](../research/LOCAL_BACKTEST_RESEARCH_INTEGRATION.md) and ADR 0051.

Swing 1.0.1 remains canonical. Separate 1.1.0 technical shadow, additive 1.1.1 three-session EMA20 reclaim Radar profile, 1.2.0 cash LONG daily policy replay, and 1.3.0 AI hypothesis comparisons keep independent attribution. The 1.2.0 policy remains pinned to feature 1.1.0. It uses an observable later close, fixed structure/ATR stop and entry-based 2R target, conservative ambiguous-bar handling, 3/4/5 observed-session exits and hypothetical costs. It grants no M15 approval.

Cloud hypothesis proposals are immutable and drawn from a bounded parameter family. Training precedes the holdout, with a purge; repeated holdout use is explicitly ineligible for automatic promotion. Daily attempt reservation and stored proposals prevent retries from spending another cloud model call. These are historical experiments, not a trained LLM or validated execution strategy.

Local weekly-news analysis stores briefs, source-linked cases, receipts and delivery outboxes. Distinct publishers and duplicate controls gate the small research attention boost. Only already FLAGGED historical cases qualify for the local descriptive screen; actual receipt time determines availability. See [weekly news research](../research/WEEKLY_NEWS_RESEARCH.md).

## Physical placement

```mermaid
flowchart TB
    Yahoo[Daily public Yahoo histories] --> Local[Home PC daily archive]
    Local --> Upload[Authenticated complete daily snapshot]
    Upload --> DB[Railway shared PostgreSQL research records]
    DB --> Worker[Bounded 08:00 SAST worker]
    Worker --> AI[Ollama Cloud bounded hypothesis]
    AI --> Replay[Frozen baseline and candidate comparison]
    Replay --> DB
    DB --> Web[Railway dashboard/API]
    Web --> News[Retrieved current source articles]
    News --> LocalAI[Local Ollama weekly case analysis]
    LocalAI --> Outbox[Local receipts and derived-case outbox]
    Outbox --> Web
```

The actual uploader sends all configured histories; selective radar packets are a future design. `SWING_DATA_SOURCE=LOCAL_UPLOAD` gates the cloud paper-input path. On-demand quotes/charts and news feed reads remain separate. Windows collection at 07:30 SAST precedes Railway's `0 6 * * *` scheduled worker at 08:00 SAST; the worker exits after its work. PostgreSQL is durable, shared and does not fall back to local SQLite on failure.

Existing append-only ledger boundaries store the new research records; migrations for prior paper/shadow features remain explicit and additive. Startup never performs a production migration. Secrets remain private local/hosted configuration; dataset bodies and raw model outputs remain ignored runtime data.

## Presentation and safety

Six dashboard sections expose separate paper, strategy, canonical ranking, news, technical and system states. Printable worksheets and a manual Demo journal are available behind existing operator controls. Connected IG cash keeps account/currency provenance separate from simulator cash; journal records are self-reported.

Read-only IG authentication/discovery is working, while tested JSE history is entitlement-blocked. Alpha Vantage repair logic exists but verified JSE coverage is unresolved and scheduled calls are disabled. Estimated display bars never become trade evidence. Intraday CFD and long-term cards remain truthful placeholders. Legacy multi-agent/60–30–10 benchmark code remains preserved without reconnecting it to canonical ranking. Broker Live execution remains disabled; Demo mutations require their own existing safety gates and authorization.

The architecture's current limiting factor is admissible evidence, not proof of an AI edge: cloud replay has zero closed holdout samples and the first weekly-news scan has zero corroborated flags.

Local research addition: isolated domain/backtest core and frozen-policy bridge; no runtime wiring. See docs/research/LOCAL_BACKTEST_IMPLEMENTATION.md for scoped acceptance.

Historical SENS research extends the existing fetcher/evidence normalization with bounded ShareData/Moneyweb/Sharenet parsers and an optional event context sidecar. Actual receipt governs availability; source copies are one disclosure origin. No running collector or trade behavior is rewired. See [historic SENS pilot](../research/LOCAL_SENS_HISTORY.md) and ADR 0048.

Local implementation navigation: [operating interface](../research/LOCAL_BACKTEST_OPERATING_GUIDE.md), [B1–B5 evidence and gates](../research/LOCAL_BACKTEST_IMPLEMENTATION.md). B1–B4 are implemented in an isolated local lane; B5 real-data acceptance is blocked. The architecture's running services and safety boundaries are unchanged.

The isolated replay now supports opt-in directional OST cash-share cost sensitivity through `domain.backtest.costs.OSTCashShareCosts`, reusing the existing published component diagnostic. It includes purchase-only tax and fees during sizing, and rejects non-ZAR/non-equity manifests. This does not wire a broker or change canonical costs. Official pilot daily sessions are now verified; action, intraday volume/interval and execution evidence still block B5 acceptance. See ADR 0049 and the [continuation record](../research/LOCAL_BACKTEST_B5_CONTINUATION.md).

6 October R3: offline readiness command reuses completion/OHLC validation and recovers a separate hashed IRESS Sasol series. It does not feed or mutate cloud datasets, frozen decisions or admission. See ADR 0053 and DATA_READINESS_AUDIT.md.

R3 continuation captures OST STX40 HLCV and uses completed closes for an offline benchmark comparison. Missing opens and inconsistent HLC stay explicit. Numeric Sasol coverage is complete in the separate paired diagnostic; cloud inputs and admission gates are unchanged.


R4 integrates provenance-preserving supplemental IRESS Sasol and OST STX40 charts through dataset v2 for prospective shadow research only. Canonical Yahoo inputs, historical AI evaluation, worker schedule and B5 gates remain intact. See ADR 0054 and SUPPLEMENTAL_RESEARCH_INTEGRATION.md.


## R4 deployed state, 6 October 2026

The v2 supplemental research lane is installed in local and hosted runtimes, with durable source receipts in Railway PostgreSQL. The API reports current Sasol inputs AVAILABLE while preserving the separate last frozen worker snapshot and genuine pending labels. The canonical Yahoo lane and historical AI evaluation remain unchanged. The local Windows launcher supports a hidden persistent background process. Final web deployment 8c0d6f26-26a3-40bf-a802-8fdf9f74c5af and worker deployment c7a6ffee-5a94-4cba-8b3a-c71d2752414e are successful; public health and overview endpoints return HTTP 200. B5 source semantics/admission remain deferred.


## R5 OST primary research path

Dataset v3 carries whole-source OST HLCV charts and explicit source receipts for registered cash shares and sector ETFs. A local-only import route and credential-free batch CLI save ignored runtime copies; the existing collector performs authenticated cloud upload. UploadedFetcher and on-demand JSE research use fresh OST charts without Yahoo fallback after v3 activation. Hosted import is disabled. The dashboard reports per-instrument coverage and source expiry. Missing opening prices and invalid HLC remain visible. Historical AI comparison is gated while source semantics are unverified. Older v1/v2 datasets and frozen records remain readable. Gold and USD/ZAR reference charts are outside the OST equity contract. See ADR 0055 and the [onboarding guide](../research/OST_PRIMARY_ONBOARDING.md).

OST's native Save To Excel control delivers an HTML price-history grid with an `.xls` name. The same local importer reads that grid or a CSV, retains the raw-file hash and exact capture time, and admits only the latest 600 completed sessions per instrument. Six real exports are present locally and in Railway, including all three sector ETFs and Naspers as a non-Sasol share. The sign-in/session belongs to the owner; scheduled collection republishes installed fresh exports but cannot renew expired evidence or operate an unattended broker login.

## R6 local multi-source resolution

`source_resolution` audits alternative whole-source IRESS histories, the archived pre-cutover Yahoo charts and provider access routes for every registered stock. Local dashboard status computes the plan on refresh; the daily collector saves the same audit before uploading its unchanged OST v3 snapshot. Exact instrument identity, complete OHLCV, raw-file hash, capture receipt, source freshness and OST close overlap are checked before an IRESS history is labelled a candidate. ShareData and JSE remain contract/access leads, not configured data feeds. No source field is copied into an OST bar, and the source-resolution audit is not uploaded to Railway or used for paper decisions. See ADR 0056 and [operating record](../research/MULTI_SOURCE_PRICE_RESOLUTION.md).

## R11 separate IRESS numerical path, 8 October 2026

The OST v3 collector may now carry one optional full `research_charts.SASOL` IRESS history derived from hash-matched raw archive at its original acquisition time. Normalization preserves and validates it. Canonical `get_chart` remains OST; research selection supplies the complete IRESS chart to technical shadow calculations and retains the OST close benchmark. Hosted audits derive exact integer-cent/whole-unit comparisons from these two charts without a second store. Receipt expiry, missing benchmarks and immutable same-source label rules remain enforced. Historical AI still stops before its model for v3; B5/execution gates are intact. See ADR 0061 and [R11 evidence](../research/IRESS_OPEN_ROUTING_R11.md).
## Strategy Radar M11 - local freshness and prepared context, 12 November 2026

The dashboard now has a loopback-only source-freshness endpoint backed by
retained local caches and data. Source-specific clocks remain distinct; status
reads do not fetch providers or invoke models. Per-tab refresh controls link to
existing explicit/manual flows, and OST/ViewPoint browser sign-in visibility
has no inferred timeout or keepalive.

The Strategy Radar stores bounded SQLite context packets on Top-5 membership,
manual choice/pin, ViewPoint CSV, news-capture, and SENS/calendar-tick events.
Packets retain current-choice evidence and source citations; they are not
automatic model prompts, forecasts, or Backtest executions. The already-running
dashboard process predates the endpoint and must be normally restarted.
