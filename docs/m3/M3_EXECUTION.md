# Project B master-roadmap M3 checkpoint

**Current owner directive (5 December 2026):** [Issue #1](https://github.com/201590022033/JSE-Trading-Execution-Dash/issues/1) supersedes historical implementation gates below requiring another owner-assisted CSV exercise, a fresh login, separate written export approval, or recovery of missing acceptance prose. Retained native ALSI and ALMI captures are accepted development inputs. Continue implementation and automated testing. Broker execution remains manual and live market behavior must be reported separately.

**Owner correction, 5 December 2026:** The separately written futures export/storage permission prerequisite mentioned in historical M3 preflight material is withdrawn. Normal authenticated ViewPoint access and actual platform entitlements still apply. Current implementation and acceptance are recorded in [the Project B correction](../project_b/recovery/PROJECT_B_M3_EXPORT_GATE_CORRECTION_2026-12-05.md); M3 remains open for technical and operational evidence.

**Status:** PREFLIGHT CHECKPOINT DELIVERED; FORMAL FOUNDATION ACCEPTANCE OPEN

**Owner authorization:** 30 November 2026 in this Codex task.
Scope: Project B segment of the master roadmap, not Strategy Radar M3 or a
legacy research milestone.

## Start checkpoint

- Development worktree: `JSE-Trading-Execution-Dash-dev`, branch `development`.
- Start revision: `dc064d9`; working tree was clean and three local commits were
  ahead of `origin/development`.
- Operational `master`: `3127ba9`; no operational files or processes changed.
- M0, M1, and master-roadmap M2 are complete at their recorded scopes.
- No Project B feature code or live broker actions have started.

## Milestone count

- Master roadmap: **four Project B milestones remain, M3 through M6**.
- Project B planning seed: **fourteen work packages, IT01 through IT14**.
- The seed does not map IT01–IT14 onto M3–M6. No formal IT completion record
  appears in the reviewed current repository documents, so all fourteen remain
  open at the Project B package level. M0/M2 preparation does not close them.
- The original Project B planning chats, approved M0 GO pack, and shared-space
  playbook were reviewed. The playbook is a planning draft with proposed B1–B6
  work, not detailed approved M3 acceptance criteria or an IT01–IT14 milestone
  map. `docs/m3/M3_PREFLIGHT_FINDINGS.md` records the source review and audit.

## M3 entry gates

The repository contains only the provisional Project B seed in
`docs/m0/PROJECT_B_REQUIREMENTS.md`; the detailed approved specification and a
mapping from IT01–IT14 to M3–M6 have not been recovered in the reviewed
roadmap, M0/M2 documents, or the earlier `Intraday Terminal Planning` and
`Locate Project B` chats. M3 preflight therefore starts with requirements
recovery; no feature scope is being invented.

A fresh read-only inspection of the existing signed-in OST session found
`ALMI DEC-26` and `ALSI DEC-26`, both expiring 17 December 2026, plus displayed
point multipliers and initial margins. Quote pages returned five-level
bid/offer panels and a five-minute VWAP chart view, but the quote pane says
`Live` while the route says delayed. OST also explicitly says this account
cannot trade Index Futures. Its current Cost Structure page still has no
Futures row. The Product Registration `Apply` control was not used. See
`docs/m3/M3_PREFLIGHT_FINDINGS.md` for evidence and limits.

JSE's 2026 exchange-level on-screen/reported index-futures fee rates were
verified. The public OST fee and futures pages reviewed on 30 November list
index-futures brokerage at R12.50 per contract, excluding VAT; their examples
charge separately on opening and closing. On 30 November the owner authorized
using R12.50 ex VAT as a **provisional** broker-fee input, pending a repeat
check of My Account → Cash → Cost Structure on Wednesday 2 December at 09:00
SAST. This is not verified as applicable to the account. Exchange-fee
pass-through, other account fees and full round-trip cost remain unconfirmed.
Futures quote pricing/entitlement and history/export/API rights remain
unresolved. Current contract minimum tick and account-specific roll/settlement
terms are not fully verified. No M3 feature code was added.

## Boundaries and next action

Preflight evidence is recorded, but M3 implementation remains gated pending the
detailed approved scope plus current written data, contract and cost evidence.
Keep broker entry and submission manual. Do not use sample margin figures as
current, enable paid market data, change the OST account, promote to operational
`master`, or push this checkpoint. The M3 preflight itself added no feature
code. Later M4–M6 commits include limited downstream contract-unit and paper
workflow behavior, which does not close M3 acceptance. Continue with any
M3-specific implementation only after the owner-approved M3 scope and these
gates are verified. On 30 November the owner directed transition to M4 research
preparation; that authorization is recorded in `docs/m4/M4_EXECUTION.md` and
does not retroactively assert M3 foundation acceptance.

## Resumption checkpoint — 30 November 2026, 14:35 SAST

- Before this checkpoint edit, development was clean at `development@d8709bc`,
  17 commits ahead of `origin/development`; this update changes documentation
  only. Operational `master` remains `3127ba9`.
- Requirements recovery: the full accessible Projects A & B Space contains
  only its root and the planning-draft Playbook. The requested readiness
  checklist Page was not created. Targeted Space searches and the relevant
  Project B ChatGPT histories found no approved master-roadmap M3 criteria or
  IT01–IT14-to-M3–M6 map. The detailed evidence is appended to
  `docs/m3/M3_PREFLIGHT_FINDINGS.md`.
- Downstream M4–M6 code now contains limited research, contract-unit and paper
  workflow behavior. It is not M3 acceptance evidence for live entitlement,
  full contract terms, all-in costs, or approved M3 scope.
- The owner expects the futures account activation to be reviewable on
  1 December. Recheck the existing signed-in OST account read-only after it is
  active. The separate Cost Structure reminder remains 2 December at 09:00
  SAST. No new login, application submission, paid data, order action, restart,
  push, or operational promotion occurred in this checkpoint.
- **Decision:** M3 remains PREFLIGHT CHECKPOINTED; FORMAL FOUNDATION ACCEPTANCE
  OPEN. Wait for the activation-dependent read-only review and recover the
  approved M3 criteria before any further M3 implementation.

## Scope-search checkpoint — 30 November 2026, 14:46 SAST

- The complete attached M0 GO pack was re-read. Section 4 gives only the broad
  M3–M6 progression; its Project B seed lists IT01–IT14 but does not allocate
  them to M3 or state M3-specific acceptance criteria.
- A filename and exact-text search across the local Codex documents,
  Downloads, and attachment folders found no additional Project B M3 scope
  artifact. The complete active/archived history indexes and relevant Project
  B conversations likewise yielded no such approved specification.
- This confirms the current search boundary; it does not infer requirements
  from the planning-draft B1–B6 table. M3 remains open pending the missing
  approved criteria and the already-recorded account-dependent data, contract,
  and cost review.

## Data-prerequisite inventory — 30 November 2026, 14:52 SAST

- Rechecked the M2 downstream entry gate: M3 requires approved detailed
  requirements, ALMI/ALSI contract identities, licensed data coverage and
  source clocks, spread/depth semantics, rollover handling, and broker unit
  and fee evidence.
- A targeted read-only scan found no ALMI/ALSI/futures-labelled datasets in
  either runtime tree or Downloads. The 121 downloaded CSV files contained no
  ALMI or ALSI symbol strings. The operational ViewPoint collection manifest
  had no such references and was last modified on 20 November.
- This inventory cannot rule out unlabelled exports elsewhere and does not
  establish data licensing or reuse rights. Therefore the data prerequisite
  remains OPEN. No operational database, process, feed, browser, account, or
  broker state was accessed or changed.
- **Decision:** Keep M3 at PREFLIGHT CHECKPOINTED; FORMAL FOUNDATION
  ACCEPTANCE OPEN. Do not promote on this evidence.

## Public prerequisite-source review — 30 November 2026, 14:55 SAST

- **Contract identity:** the JSE's August 2012 index-futures sheet identifies
  ALMI as the FTSE/JSE Top 40 Mini future, underlying J200, at R1 per point;
  Standard Bank's public futures page describes ALMI at R1 per point and
  ALSI at R10 per point. A prior read-only OST review on 30 November observed
  the account's `ALMI DEC-26` and `ALSI DEC-26` listings. This establishes the
  product relationship and observed listing, not current exchange terms or
  account trading authority.
- **Tick and expiry remain unverified:** the JSE 2012 ALMI sheet says a
  one-point on-screen move is R10, while the JSE's 2010 ALMI notice says one
  index point equals R1. The 2010 notice's expiry valuation time also differs
  from the later sheet's quarterly auction description. Do not silently
  select a tick, expiry clock, or roll rule from these conflicting and old
  documents. Obtain current contract reference/specification evidence.
- **Research data path identified, rights not established:** JSE describes
  historical equity-derivatives tick data containing full-depth Level 2 order
  book events via CME DataMine. Its policy requires an ad-hoc purchase with
  the data range and intended use specified; use remains subject to the
  applicable JSE data agreement. The public reports/specs also describe
  non-live end-of-day statistics and reference products, which are not a
  substitute for licensed intraday depth/history. No applicable subscription,
  instrument/date coverage, delivery sample, timestamp basis, or reuse rights
  were found locally. No purchase or subscription was made.
- **Cost basis:** the current public OST fees page lists Index Futures
  brokerage at R12.50 per contract plus VAT. Keep the previously authorized
  R12.50 ex-VAT model input explicitly provisional until the account's
  My Account → Cash → Cost Structure page is rechecked on 2 December at 09:00
  SAST. The supplied account screenshot has no Futures row; exchange pass-through
  fees and total round-trip charges are still unconfirmed.
- Relevant sources: [JSE 2012 index-futures specifications](https://www.jse.co.za/sites/default/files/jse_document_manager/RW/Internal/Equity%20Index%20Futures/ContractSpecifications.pdf), [JSE 2010 ALMI notice](https://clientportal.jse.co.za/Content/JSENoticesandCircularsItems/NoteF4384.pdf), [Standard Bank futures page](https://onlinesharetrading.standardbank.co.za/standimg/OST/futures.html), [Standard Bank fees page](https://onlinesharetrading.standardbank.co.za/standimg/OST/fees-and-costs.html), [JSE historical data page](https://www.jse.co.za/market-data/historical-market-data), and [JSE Market Data Policies](https://www.jse.co.za/sites/default/files/media/documents/jse-market-data-policies/JSE%20Market%20Data%20Policies%20v5.0.pdf).
- **Decision:** product identity and a public broker-fee reference are
  documented, but current tick/expiry/roll terms, licensed usable history,
  source clock and account-specific full costs remain OPEN. No account or
  operational state was touched; M3 remains unpromoted.

## OST history discovery — 30 November 2026, 15:53 SAST

The owner directed a fuller search of the signed-in OST instrument pages and
identified broker instrument summaries as relevant cost evidence. The earlier
local inventory did not establish that OST history was unavailable. In the
existing signed-in session, **Instruments → Index Futures → Price History**
provided a Statistics History page and a **Save To Excel** control for both
`ALMI DEC-26` and `ALSI DEC-26`. OST explicitly describes using the displayed
table in a spreadsheet for charts and calculations. This is useful direct
broker evidence for a personal research workflow; separate streaming, API,
intraday and redistribution rights were not established by that instruction.

The two original `.xls` downloads are HTML tables, each containing 60 dated
rows from 4 September through 30 November 2026, for the December contracts.
Their columns include close, high, low, mark-to-market, move, volume, deals,
value and open interest; no opening-price column or five-minute bars are
present. The 30 November row was downloaded while the market was open and must
be treated as provisional. No historical roll series is implied. Originals
remain in Downloads; hash-verified copies and a receipt are retained in the
development worktree's ignored `runtime/project-b/ost-history/2026-11-30/`.
Neither file was imported into a database:

- `StatisticsHistory-ALMI_DEC-26-2026-11-30.xls`, SHA-256
  `139edba0c21faefa5cd040535c10e387a79b21e40cdce81f9c7c686b5c04caab`.
- `StatisticsHistory-ALSI_DEC-26-2026-11-30.xls`, SHA-256
  `080ad46724151152fba86097c34dc91fbd2139e1a78ceaa22d092e6e6f4359c0`.

The listing showed the contracts as market `Trading/Open`; that product status
does not establish account activation. It displayed account-platform initial
margin figures at the time, which can change and are not copied into a fixed
model. The OST tab was subsequently closed; no order, application, account
setting or ViewPoint session was changed. The owner-requested 2 December
account cost review and provisional R12.50 ex-VAT fee remain in place. Inspect
the instrument-specific broker cost summary when the existing session is next
available; do not assume an exchange tariff is the account tariff.

## 2 December 2026, 09:00 SAST — account cost follow-up

The existing OST tab redirected the Cost Structure request to the login page. The 2 December account recheck is pending the owner's sign-in; no new login or trading action was attempted. On 1 December the authenticated account page displayed index-futures brokerage of R12.50 per contract (R12.50 minimum), excluding VAT. That confirms the brokerage component on that date only; full all-in costs and a fresh account review remain open.
