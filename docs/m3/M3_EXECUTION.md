# Project B master-roadmap M3 checkpoint

**Status:** ACTIVE — PREFLIGHT CHECKPOINT DELIVERED; IMPLEMENTATION GATED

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
- The original Project B planning chats and the approved M0 GO pack were
  reviewed. They recover product intent and four candidate hypotheses, but no
  detailed approved M3 acceptance criteria or IT01–IT14 milestone mapping.
  `docs/m3/M3_PREFLIGHT_FINDINGS.md` records the history and architecture audit.

## M3 entry gates

The repository contains only the provisional Project B seed in
`docs/m0/PROJECT_B_REQUIREMENTS.md`; the detailed approved specification and a
mapping from IT01–IT14 to M3–M6 have not been recovered in the reviewed
roadmap, M0/M2 documents, or the earlier `Intraday Terminal Planning` and
`Locate Project B` chats. M3 preflight therefore starts with requirements
recovery; no feature scope is being invented.

The previously inspected signed-in OST page showed a Futures Application
Received message with activation
taking up to two business days. The supplied Cost Structure screenshot covers
cash, equity/warrants, and CFDs but contains no Futures cost row. See
`docs/m2/M2_SHARED_INTERFACE_COMPATIBILITY.md` and the local task evidence
`C:\Users\Deon\Documents\Codex\2026-11-29\p\work\m2\OST_COST_STRUCTURE_EVIDENCE.md`.
ALSI/ALMI data entitlement, quote delay/cost, historical OHLCV, depth, export or
API access, exact current contract identifiers, multiplier/tick, margins,
broker fees/VAT, account pass-through and rollover remain unverified. JSE's
2026 exchange-level on-screen/reported index-futures fee rates were verified;
see `docs/m3/M3_PREFLIGHT_FINDINGS.md`. The historical JSE ALMI references
conflict on tick value and are not used as current contract data. The OST cost
page does not establish which ViewPoint price packages cover futures, and the
user-provided account cost screenshot has no Futures row. Current-repository
architecture findings and the public JSE data-licensing gate are recorded in
`docs/m3/M3_PREFLIGHT_FINDINGS.md`.

## Boundaries and next action

Preflight evidence is recorded, but M3 implementation remains gated pending the
detailed approved scope plus current written data, contract and cost evidence.
Keep broker entry and submission manual. Do not use sample margin figures as
current, enable paid market data, change the OST account, promote to operational
`master`, or push this checkpoint. No M3 feature code has been added. Continue
with implementation only after the owner-approved M3 scope and these gates are
verified.
