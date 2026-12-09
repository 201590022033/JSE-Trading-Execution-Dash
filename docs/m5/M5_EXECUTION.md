# Project B assisted execution

## 9 December 2026 — M6 integrated release-candidate verification

The M5 manual workflow is included in the selective integrated candidate
based on operational master `a242c24ed34e2691d238e09270cacf2ac0e763a9`.
The actual swing dashboard now links to the dedicated Project B terminal and
returns without losing its persistent journal. PB01 snapshot reads are
disabled by default and require an explicit read-only configuration flag;
the optional snapshot path must be absolute.

The consolidated isolated headless Edge journey passed against `app.py`,
exercising both workspaces, the retained ALSI/ALMI historical replay modes,
manual worksheet/fill/exit/journal, synthetic reconciliation, alerts and
restart persistence. Browser access to non-loopback hosts was blocked. Five
expected fixture 404s, two expected `UNAVAILABLE` responses for the empty
isolated swing-report summary and 15 local request cancellations during
explicit navigation/refresh were separately classified. No unexpected page,
console, HTTP, request or external-network failures occurred. The candidate
SQLite copy passed integrity and logical row-parity checks; its raw file hash
differs from, but did not change, the development source.

The full safe offline suite passed **2,483 tests with five skips** in
185.652 seconds; the protected-artifact verifier passed **54/54**. These
results establish engineering and synthetic integration only. Native PB01
snapshot verification and operational activation remain incomplete.

**Single next executable task:** after separate owner authorization, use the
controlled activation steps in
[the M6 release procedure](../m6/PROJECT_B_M6_INTEGRATED_RELEASE_PROCEDURE_2026-12-09.md).
Leave native snapshot access disabled until the existing authorized provider
has produced a validated snapshot. Do not start a competing session or
collector.

## 8 December 2026 — M5 manual workflow completion and M6 handoff

The currently authorized M5 engineering workflow is implemented in the
isolated Project B terminal: retained market observation and hypothesis,
signal rationale and entry conditions, research-only whole-contract sizing,
an informational worksheet, owner-entered fills, read-only snapshot
reconciliation, position monitoring, manual closing fills and a final journal.
The worksheet is informational only; it never creates or submits a broker
ticket. Fill and closing records remain owner-entered, persisted and distinct
from synthetic replay and broker-reported facts. Advisory stop updates and
local alerts never change broker orders or imply execution.

Local alerts cover replay signals, owner-recorded entry-condition states,
owner-threshold proximity checks, research risk limits, freshness and
reconciliation discrepancies. Unchanged conditions are deduplicated. Price
proximity is evaluated only against a fresh broker-reported snapshot price;
entry-condition observations and thresholds remain owner supplied. Public
contract/cost references now carry source and checked date, but are explicitly
not actual-account terms. Missing tick, all-in fees and current margin remain
unavailable and disable only affected calculations.

**Verification:** 115 focused Project B, snapshot and email-layout tests
passed; protected artifacts passed **54/54**. The consolidated fresh,
headless Edge journey exercised both retained exact-contract identities,
signal/rationale, all three replay modes, worksheet and research-risk states,
manual entry/partial/full close, synthetic PB01 reconciliation, alerts,
journal, browser refresh and a fresh isolated Flask server using the same
temporary stores. The retained futures-store SHA-256 was unchanged:
`63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.
There were no page or console errors, unexpected HTTP errors, or unexpected
failed requests. Five expected fixture 404s were recorded. Two `ERR_ABORTED` portfolio reads
occurred exactly during explicit browser refreshes after partial and full
manual closes; both were separately classified as expected cancellations,
not hidden as unexpected network success. The test server stopped and temporary
synthetic storage was removed. `node --check` and `git diff --check` passed.

**Disposition:** the authorized M5 functional implementation and synthetic
verification are complete for the current candidate. Native broker
verification and operational activation remain separate and unperformed.
No native account/session, operational PB01 store/service, or broker action
was accessed. The verified native terms do not yet support actual-account
sizing. Formal M3/M4 acceptance remains unresolved because the original
detailed criteria and IT01–IT14 allocation were not recovered; this does not
block the authorized engineering. See the [M5 completion result](../project_b/recovery/PROJECT_B_M5_MANUAL_ASSISTANCE_COMPLETION_RESULT_2026-12-08.md),
[contract reference evidence](../project_b/recovery/PROJECT_B_CONTRACT_SPECIFICATIONS.md)
and [M6 acceptance work package](../m6/M6_ACCEPTANCE.md).

**Single next executable task:** when the existing authorized serialized
collector has already produced a snapshot through the controlled read-only
interface, perform one bounded native comparison of its account-labelled
positions, working orders and section freshness against the terminal. Do not
start/restart a collector, request another login, or alter the operational
PB01 runtime. If no such snapshot exists, keep native verification pending.

## 8 December 2026 — M5 portfolio reconciliation and review assistance

The read-only reconciliation helper now consumes the development-side
`PortfolioSnapshotStore`; it does not create another collector, browser owner,
portfolio database or source of broker facts. It compares owner-entered
positions with broker-reported positions and working orders, preserving exact
account/contract/direction and stable identifiers. Matched, unmatched,
ambiguous, conflicting and partial-closure states remain distinct.

Only fresh, complete sections support absence conclusions. Stale, partial or
unavailable position/order collections do not imply closure or missing
protection. Broker prices/P&L retain the snapshot source and retrieval/freshness
context; owner facts are never silently overwritten and broker facts are never
imported into the manual ledger. Advisory stops remain local-only.

Local discrepancy alerts are deduplicated and position-scoped. The new
append-only owner review receipt records a note against current alert IDs; it
does not resolve the discrepancy or change position/snapshot facts. Broker-only
position alerts now carry the broker position identity, and the review form is
wired to the isolated local submit handler. A receipt follows that identity
through a later unambiguous owner-position match.

**Verification:** 36 focused tests passed across manual positions, the
Project B API and research-risk calculation. The isolated headless Edge
journey passed synthetic matching, broker-only alert/review, matched working
orders, partial quantity reconciliation, confirmed-empty handling, and the
existing signal-to-position lifecycle. No unexpected browser, console,
request or HTTP errors occurred; the two 404s were expected fixture cases.
Protected artifacts: **54/54**. Retained futures-store SHA-256 unchanged:
`63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.

**M5 remains PARTIAL.** Native broker verification, operational activation,
authenticated live/current prices, verified current contract terms, complete
costs and actual-account calculations are not established. Formal M3/M4
acceptance remains unresolved because original detailed criteria and IT01–IT14
allocation were not recovered. No operational PB01 runtime, database, broker
session, account or order was accessed or changed.

**Single next executable task:** when the existing authorized serialized
collector has already produced a development-side snapshot, perform one
bounded read-only comparison against its labelled positions/orders and
freshness. Do not request another login or start/restart a collector. If the
snapshot is unavailable, keep native verification pending and continue
independently authorized M5 engineering. See the [portfolio reconciliation
result](../project_b/recovery/PROJECT_B_M5_PORTFOLIO_RECONCILIATION_RESULT_2026-12-08.md)
and [canonical checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md).

## 8 December 2026 — M5 owner-entered fill reconciliation update

The existing isolated Project B store now persists owner-entered entry and
closing fills, append-only advisory-stop updates and per-position research-risk
scenarios. Entry records retain the exact contract, direction, whole quantity,
intended and actual prices, timezone-aware execution time, optional broker
reference, signal/hypothesis references, intended stop/target, known costs and
owner notes. Stable position/fill identifiers and duplicate checks prevent
silent replacement. All such records remain `OWNER_ENTERED` and
`NOT_INDEPENDENTLY_VERIFIED`; they are distinct from synthetic replay
positions and are not broker-confirmed.

The terminal shows open/partially closed/closed status, remaining quantity,
entry and stop/target references, stale retained-price context and a final
journal summary. Partial and full manual closing fills are supported.
Research-assumption risk is explicitly unverified and not actual-account
sizing. Realised gross P&L is shown only when a point-value assumption exists;
net P&L is withheld when actual costs are incomplete. The retained futures
close is historical and labelled stale/non-live; current/unrealised P&L is
withheld. Advisory stop updates never modify broker orders.

A read-only PB01 comparison helper supports stable-ID or bounded identity
matching and exposes broker-reported values and conflicts without importing or
overwriting them. At this earlier point it was not connected to
`PortfolioSnapshotStore`; the integration is documented in the update above.
No PB01 release, operational database, broker session or account was touched.
No actual fill, order or stop was accessed or changed.

**Verification:** 23 focused `unittest` cases passed across the new manual
ledger, Project B API and research-risk tests; 54/54 protected artifacts
passed. The fresh headless Edge journey verified signal-linked owner fill,
browser-refresh persistence, risk scenario, advisory stop, partial/full exits
and final journal, with no unexpected browser, console, request or HTTP errors.
Two expected 404s were the unsaved initial synthetic position and an ALMI
as-of selection with no eligible bars. Temporary browser/server/store
resources were closed or removed. The retained futures-store SHA-256 remained
`63b76681b4249fb382af75d9ac8d0e5148fe93a329704fdca371fd793b850dcf`.

M5 remains **PARTIAL**: the isolated owner-entered workflow is implemented and
synthetically verified, but native broker verification, current authenticated
prices, verified broker terms, complete costs and actual-account calculations
are not established. Formal M3/M4 acceptance remains unresolved because the
original detailed criteria and IT01–IT14 allocation were not recovered.

The next executable M5 task recorded at this earlier point was to connect the
read-only compatibility helper to the development-side `PortfolioSnapshotStore`.
That task is complete; see the update above for the current handoff.
See the [M5 fill reconciliation result](../project_b/recovery/PROJECT_B_M5_MANUAL_FILL_RECONCILIATION_RESULT_2026-12-08.md)
and [canonical recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md).

## 8 December 2026 — M5 risk-scenario implementation update (earlier slice)

The Project B terminal now offers a non-persistent, research-only
whole-contract scenario calculator. Contract identity and expiry, point value,
tick size, margin, stop distance, round-trip costs, slippage, scenario capital
and daily-risk inputs must be supplied explicitly. The calculator rounds stop
distance upward to the assumed tick and caps size by position risk, remaining
daily risk and assumed margin. It has no broker defaults, account linkage,
paper-journal linkage or order route. A five-contract result in the isolated
browser test used invented test-only values and is not broker or strategy
evidence.

At this earlier slice, owner-entered broker-fill reconciliation had not yet
been implemented. It is implemented in the later update above, but has not
been natively verified. The older ALMI paper-fill worksheet below is a
historical, separate workflow with provisional terms; it is not evidence that
current futures specifications or complete costs are verified. No actual fill
was entered or reconciled in this earlier work package.

Focused calculator/API tests: **15 passed**; headless Edge verified both the
unavailable state and an explicitly labelled scenario. The existing synthetic
position-monitoring and report lifecycle still passes. The recommendation to
implement manual reconciliation was completed in the later update above.

The retained ALSI/ALMI captures are accepted for isolated development under
the 5 December owner directive. No additional login, CSV, recapture or data
acceptance exercise is required. Actual account contract terms, current
entitlement, complete costs and broker-confirmed fills remain unverified.

Open Dashboard > More research tools > ALMI paper fills. Enter simulated opening and closing prices, direction and whole contracts. The DEC-26 worksheet uses the observed OST multiplier of R1 per point and provisional R12.50 ex VAT brokerage per contract per side. It shows gross P&L and round-trip brokerage. Net P&L awaits complete costs. A preview can be saved and reopened in the same browser using the paper journal. The paper session loss alert uses a user-entered threshold and counts today's paper gross less provisional brokerage only. VAT, spread, slippage and exchange charges remain unknown, so the alert is an estimate. Clearing browser storage removes these records and settings.

M3 follow-up enforces exact whole contract positions. M4 confirmation checks expiry and session under the current ALMI_DEC26 / ALSI_DEC26 naming convention. Impulse lineage now includes the previous close used in the ATR calculation.

M3 still needs formal acceptance, current terms and verified account costs. M4 engineering and retained-data development have advanced, but formal acceptance remains unresolved because detailed approved criteria were not recovered; no out-of-sample performance evidence exists. See [M4 execution](../m4/M4_EXECUTION.md) for current disposition. M5 remains partial because native broker verification, verified terms and current authenticated prices remain outstanding.

Validation covered the worksheet GET, long and short paper round trips and fractional contract rejection in an isolated Flask client. Eleven existing Project B unit tests passed.
