# Project B milestone disposition

## Current M3–M6 status — 9 December 2026

| Category | Current evidence and disposition |
|---|---|
| Engineering functionality | M4 retained-data replay/evaluation/matrix and the authorized M5 manual workflow are included in selective release payload `15155c95cd2ab5983c00aa72da67e104805b48ec`, based on operational baseline `a242c24ed34e2691d238e09270cacf2ac0e763a9`. The swing dashboard links to the dedicated terminal; PB01 snapshot reads require an explicit read-only enable flag and an absolute override path. |
| Synthetic integration | The actual integrated `app.py` dashboard passed the consolidated isolated headless Edge journey. The full offline suite passed 2,483 tests with five skips; protected artifacts passed 54/54. Five fixture 404s, two isolated no-summary `UNAVAILABLE` 503s, and 15 navigation/refresh `ERR_ABORTED` cancellations were classified; no unexpected browser/network errors or external requests occurred. |
| Native futures verification | Not complete. Retained ALSI/ALMI history renders with its source labels, but no current five-minute collection or live/delayed state was verified through the existing collector. |
| Native portfolio verification | Not complete. No validated operational PB01 snapshot was present. The Project B read-only flag remains disabled; the shared snapshot interface must not be enabled until an existing authorized provider produces a validated snapshot. |
| Operational activation | Complete under the owner's separate 9 December GO. Operational `master` was activated at HEAD `c6057e01b1ab0ba300d7d357433836a425664e71`, containing payload `15155c95cd2ab5983c00aa72da67e104805b48ec` and its documentation-only follow-up. Health returned 200 with PostgreSQL `AVAILABLE`, `SHADOW` mode and live execution disabled. No push was made. See the [activation result](../../m6/PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md). |
| M3 formal foundation | Open: original detailed acceptance criteria and IT01–IT14 allocation were not recovered. No replacement acceptance gates are invented. |
| M4 research | Engineering integration is complete for this candidate; formal research acceptance and empirical performance remain open. No point-in-time, profitability, win-rate or trading-edge claim is made. |
| M5 manual assistance | Authorized functional implementation and synthetic verification are complete. Native broker verification remains pending; operational activation is complete. |
| Next executable action | When the existing authorized collector and normal market session permit, perform one bounded read-only verification of fresh ALSI/ALMI five-minute collection and, only if already available, the validated shared PB01 snapshot. Keep Project B snapshot reading disabled until validation; do not request another login or start/restart a collector. |

Historical table last reconciled 4 December 2026, 12:46 SAST. Current disposition added 8 December below; no milestone or gate is created.

## Current M3–M6 status — 8 December 2026

| Category | Current evidence and disposition |
|---|---|
| Implemented and synthetically verified | M4 retained replay/evaluation/matrix, and the authorized M5 manual workflow from signal through informational worksheet, owner-entered fill, snapshot reconciliation, position monitoring, manual exit and journal. Local deduplicated alerts and dated public reference display are included. 115 focused regressions, 54 protected artifacts and the consolidated isolated headless journey passed. |
| Native runtime verification still pending | No native broker observation was made in this package. The M5 read-only view needs one bounded comparison against a snapshot already produced by the existing authorized serialized collector, including labelled account, position/order collection state and freshness. Do not start/restart a collector or access operational PB01. |
| Operational activation still pending | No Project B promotion, operational runtime verification, database change or broker action was performed. M6 is prepared for integrated acceptance; it is not accepted or activated. |
| Genuine outstanding engineering | No additional implementation gap was identified in the authorized M5 manual workflow. The functional candidate is ready for M6 integrated verification; pending native evidence is not a request for more M5 code or another data audit. |
| Research and contract limitation | Current tick size/value, applicable margin, client fees, full round-trip costs, live/delayed status and statistically adequate prospective performance are not established. Research assumptions remain separate from actual-account calculations. |
| Formal acceptance limitation | The original detailed M3/M4 acceptance criteria and IT01–IT14 allocation were not recovered. Formal M3/M4 acceptance is therefore open; no substitute criteria have been invented. |
| Superseded by owner directive | Another login, CSV, recapture or historical-data acceptance exercise is not a prerequisite for isolated implementation using the retained accepted ALSI/ALMI data. |

The current M5 result and the exact M6 functional/native checks are in the
[M5 completion report](PROJECT_B_M5_MANUAL_ASSISTANCE_COMPLETION_RESULT_2026-12-08.md)
and [M6 acceptance work package](../../m6/M6_ACCEPTANCE.md). M4 remains
research-gated and no profitability claim is made.

## Current M3–M5 disposition — 8 December 2026

| Category | Evidence-based disposition |
|---|---|
| Implemented and verified | The retained-data replay timeline, frozen-hypothesis evaluation and summary-only matrix are implemented in the isolated Project B terminal. The matrix preserves all three modes, four base hypotheses per exact contract, exact-time ALSI confirmation, summary counts, decision cutoffs, and bounded source/revision clocks. M5 includes explicit-assumption research risk, persistent owner-entered fills, read-only snapshot reconciliation, freshness-aware protective-order comparison, local deduplicated discrepancy alerts and append-only owner review receipts. Focused/API tests and isolated headless Edge verification passed; the retained futures-store hash is unchanged. |
| Implemented; awaiting native runtime verification | M3's single-owner export/collector path and isolated storage exist, but authenticated collector activation/restart, current source freshness/live-delay classification, actual native source reconciliation, and runtime continuity evidence remain open in the M3 correction record. M5's snapshot integration still needs a bounded comparison against an already-existing collector-produced snapshot; no login, collector start/restart or operational PB01 change is authorized or required for current synthetic development. The research matrix reads retained captures, not a live feed. |
| Genuine outstanding implementation | No additional implementation gap was identified in the current M5 reconciliation package. Formal M3/M4 approval prose and the IT01–IT14 allocation were not recovered; no detailed acceptance requirements are invented here. Continue independently eligible M5 engineering without treating this evidence gap as a global blocker. |
| Research limitation | Provider publication time, live/delayed classification, current expiry-specific tick/margin, complete account costs, rollover semantics and adequately powered out-of-sample performance are not established. The small retained sample and scenario calculator support no profitability, win-rate or daily-income claim. |
| Superseded by owner directive | Separate written export/storage permission for the already retained captures, another ViewPoint login, another CSV/recapture, and repeated historical-data acceptance are not prerequisites for isolated implementation. The retained native ALSI/ALMI data are owner-accepted for development. This does not certify wider licensing terms, current entitlement, live operation or broker terms. |

Formal M3 foundation and M4 milestone acceptance remain **open** because the
detailed approved acceptance criteria were not recovered. That is an evidence
status, not a global development blocker: the owner's current GO authorizes
independently eligible M5 engineering. The current executable handoff is in
the [canonical checkpoint](PROJECT_B_RECOVERY_CHECKPOINT.md) and
[M5 portfolio reconciliation result](PROJECT_B_M5_PORTFOLIO_RECONCILIATION_RESULT_2026-12-08.md).

| Existing milestone | Recorded definition/state | New evidence from isolated recovery | Disposition |
|---|---|---|---|
| M3 — foundation | Formal acceptance remains open in `docs/m3/M3_EXECUTION.md` and `M3_PREFLIGHT_FINDINGS.md`. Detailed approved criteria and IT01–IT14 allocation remain unrecovered. Current terms/account readiness are not established. | Added/reused an isolated synthetic terminal and a historical research chart. Neither proves account entitlement, current ALMI/ALSI contract terms, licensed data, or approved M3 scope. | **OPEN / NOT FORMALLY ACCEPTED.** Do not infer acceptance from implementation or local tests. Recover the owner-approved detailed acceptance definition and current source/contract evidence through the existing process; no new gate added here. |
| M4 — research | Active/research-gated per `docs/m4/M4_EXECUTION.md`; permitted native history and intended-use terms are required for empirical evaluation and holdout. | A complimentary Portara/CQG ALSI 2026M sample supports an explicitly historical, read-only 1m→5m replay and software-path verification. It is not a licensed full dataset or evidence of trading performance. | **OPEN / EMPIRICAL WORK STILL GATED.** Software candidate hypotheses and tests remain research-only. No claim about profitability, holdout, or full futures data. |
| M5 — assisted paper flow | Partial in `docs/m5/M5_EXECUTION.md`; native broker verification and operational activation remain separate. | Owner-entered fills, partial/full closes, advisory stops, research-risk scenarios, PB01 snapshot reconciliation, working-order comparison, local alerts and review receipts are implemented in the isolated candidate. 36 focused tests, 54 protected checks and the headless synthetic journey passed. | **PARTIAL.** Functional implementation and synthetic verification are complete for current slices; no native broker confirmation, operational activation, verified account terms or actual-account sizing is claimed. |
| M6 — regression/integration | Overall acceptance pending in `docs/m6/M6_ACCEPTANCE.md`; formal overall acceptance not claimed. | Current focused M5/API/risk regressions: 36 passed; protected-artifact check: 54 checked, 0 failures. Headless evidence covers synthetic reconciliation and historical replay. Earlier full-suite evidence remains as recorded; the unrelated full suite was not repeated for this package. | **OPEN / INTEGRATION NOT ACCEPTED.** Operational promotion, native-futures verification and final overall acceptance remain unverified. |

## Preparation baseline retained

P0.0–P0.3B and M0 retain their accepted historical status as directed. P0.3B's MTN equity pipeline does not automatically establish ALMI/ALSI futures entitlement. No P0.4 was created or activated. Project A was not started. Live broker submission remains unauthorized.
