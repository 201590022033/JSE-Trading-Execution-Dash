# JSE Dashboard — Top 40 universe and Project B collection handoff

**Prepared:** 4 December 2026, Africa/Johannesburg  
**Purpose:** Take this report into the next working session. It separates the live Top 40 rollout from the ViewPoint futures collection repair and the later Project B promotion decision.

## Executive finding

The owner-selected FTSE/JSE Top 40 (J200) share universe is wired into both the operational and development checkouts. It is active on the operational dashboard. It limits selectable cash shares and the share underlying any eligible CFD or single stock future. ALSI and ALMI index futures stay in their own instrument category. The operational screen visibly reports **20 eligible shares among 65 retained share histories**; its current five ranked shares are **GFI, IMPJ, MTN, CFR and BHP**. GPL and other shares outside J200 are absent from the current share selector and Radar collection roster.

This narrows the candidates but does **not** fix the ViewPoint chart race by itself. The existing equity collector can still navigate a shared chart while Project B tries to obtain ALMI or ALSI data. The next technical repair is named worksheet and chart ownership, followed by one serialized export coordinator. A wholesale merge of the development checkout into production is not recommended at this stage.

## Current systems and preservation

| Item | Verified state | Evidence or implication |
| --- | --- | --- |
| Operational checkout | `C:\Users\Deon\Documents\GitHub\JSE-Trading-Execution-Dash`, branch `master`, HEAD `7d1cbd046306e2bb1073a3841f96bb9ca120880e` | Existing dirty collector, monitor, API, frontend and test edits were retained; the Top 40 changes are also uncommitted. |
| Development checkout | `C:\Users\Deon\Documents\GitHub\JSE-Trading-Execution-Dash-dev`, branch `email-report-phase2`, HEAD `40c3dc2ec2572f079cc1d8b6e69d11ce1c52a966` | Existing Project B and M3–M6 edits were retained. Policy and manifest hashes match production. |
| Operational dashboard | Port 5000; `/health` and `/api/instrument-universe` returned HTTP 200 after reload | The visible page says “JSE Top 40 share universe · 20 eligible of 65 retained share histories” and “DEMO & PAPER · NOT LIVE MONEY.” |
| Five minute monitor | Running; existing 300 second `intraday_5m_research_v1` profile restored | Its new code filters the live collection roster. The saved monitor settings, including desktop alerts and autostart, were restored. |
| ViewPoint collector | Same authenticated collector processes before and after activation | It was **not restarted**, so its long-running Python process still has the prior collector code loaded. The restarted monitor now sends eligible requests; direct requests to that collector have not been proven to use the new filter. |
| PostgreSQL | Existing port 5433 listener process preserved | No production database migration or restore was made. Consistent copies of relevant Radar SQLite files were saved before dashboard activation. |
| Git and deployment | No commit, merge, push or Project B promotion | Both checkouts remain dirty. This report is not a release approval. |

The activation receipt is [`runtime/top40-universe-20261204/activation.json`](../../runtime/top40-universe-20261204/activation.json); the final read-only check is [`final-verification.json`](../../runtime/top40-universe-20261204/final-verification.json). The [browser screenshot](../../runtime/top40-universe-20261204/production-top40.png) and [browser result](../../runtime/top40-universe-20261204/browser-result.json) show the operational page. The browser check intercepted its screen-refresh POST so that observation did not launch a new screen; two unrelated POST requests were intentionally blocked and appear as failed network requests. No page errors occurred.

## Universe decision and source integrity

The policy is **J200 constituent securities**, rather than an arbitrary market-cap threshold. The JSE describes J200 as 40 investable companies that may have more than 40 security lines. The [reviewed roster](https://tradeintel.co.za/jse/constituents) had 41 security lines. The [JSE 2 December quarterly review notice republished by ShareData](https://sharedata.co.za/sensad.asp?id=568671) announced no Top 40 additions or deletions for the changes effective 21 December. The source roster is secondary; the notice supplied 18 corroborated member ISINs. Other members are explicitly recorded with a null ISIN and exact JSE symbol, not an invented identifier.

The dated manifest is [`config/jse_top40_universe.json`](../../config/jse_top40_universe.json), read by [`instrument_universe.py`](../../instrument_universe.py). Both checkouts have the same manifest SHA-256 `C6458C788F933FCC301E29867305A7641776F9CFC651BC9771183F1263474A76` and policy-code SHA-256 `ABDA877B8190127F64512F3B8AC0FDF519C5CD2EE5A00A1BFC395D010FB0D09F`. The manifest records source URLs, source-byte hashes and acquisition times. The raw source pages are in `runtime/top40-universe-20261204/`, outside tracked application code. Those acquisition clocks are **4 December 17:09:55 SAST**, not index publication times.

The rule became effective on **4 December 2026** for new selections. Old archived observations remain readable. Earlier replay dates retain their legacy evaluation; the system does not pretend to know historical J200 membership. A current-universe replay of older bars must be labelled as such. Membership refresh is reviewed manually at quarterly index changes. The manifest's March 2027 review reminder is not an official effective date. Membership does not establish five minute liquidity, broker availability, data entitlement or permission to submit an order.

## What was wired

| Path | Current behavior | Main files |
| --- | --- | --- |
| Zebra Top 5 | Excludes outside-J200 shares before ranking and filters older saved snapshots when displaying current opportunities | [`zebra_research_screen.py`](../../application/opportunities/zebra_research_screen.py), [`dashboard.js`](../../static/js/dashboard.js) |
| Cash share catalog | Presents 41 current securities, including members absent from the earlier curated catalog; saved historical catalog remains readable | [`public_research.py`](../../application/opportunities/public_research.py), [`zebra_instruments.py`](../../application/opportunities/zebra_instruments.py), [`dashboard_feeds.py`](../../dashboard_feeds.py) |
| Radar selection | Applies the rule to manual share selection, pinning, daily job execution and current public catalog | [`service.py`](../../application/strategy_radar/service.py), [`api.py`](../../application/strategy_radar/api.py) |
| Five minute collection | Filters current watch requests and monitor evaluation; retains the four existing ETF benchmarks as context | [`roster.py`](../../application/strategy_radar/roster.py), [`monitor.py`](../../application/strategy_radar/monitor.py), [`viewpoint_collector.py`](../../application/strategy_radar/viewpoint_collector.py) |
| Research and replay | Filters current share setup while preserving retained source evidence and previous results | [`exact_run_job.py`](../../application/backtest_lab/exact_run_job.py), [`prepared_context.py`](../../application/strategy_radar/prepared_context.py), [`swing_radar.py`](../../application/strategy_radar/swing_radar.py) |
| Instrument categories | Checks a share CFD or SSF through its underlying share; registered non-share instruments keep their separate definitions | [`intraday_instruments.py`](../../intraday_instruments.py), [`instrument_registry.py`](../../instrument_registry.py) |

The live Radar catalog returned 41 eligible shares with GPL absent in **0.113 seconds** after its current-selector lookup was separated from historical archive scanning. The saved old ranking contained 65 candidates, with GPL fourth. Applying the new policy yielded 20 eligible candidates and the GFI/IMPJ/MTN/CFR/BHP Top 5. This is a scope change, not a new scoring model or evidence of profitable selection. The automatic Top 5 still requests up to five shares plus its existing pin and required benchmarks. Less time lost on illiquid outliers is expected; an actual reduction in export duration has not been measured at market open.

## Verification levels

| Claim | Result |
| --- | --- |
| Code installed in both checkouts | **Verified.** Shared manifest and policy hashes match; existing worktree edits were preserved. |
| Automated checks | **Verified.** Production safe suite: 2,360 tests passed, five skipped. This full run preceded a small selector/status optimization; focused checks passed afterward: 74 production and 49 development. Protected artifacts: 54/54 in both. JavaScript syntax checks passed. |
| Live operational API and visible screen | **Verified.** HTTP 200 health/policy endpoints, 41 share choices, 20 currently eligible retained candidates, current Top 5 and visible Top 40 label. |
| New monitor settings and collector session preservation | **Verified.** Monitor running under its saved profile; collector and PostgreSQL processes and environment-file hashes unchanged. |
| Automatic market-open export throughput | **Not yet measured.** The activation and visual check were after market hours. |
| Worksheet separation and ALMI automatic collection | **Not implemented or accepted.** Top 40 selection alone cannot prevent chart or download collisions. |
| Project B native historical ALSI display | **Previously verified in the isolated checkout.** This is a captured historical file, not a live automatic futures feed. |
| Production Project B terminal | **Not promoted.** M3 formal foundation acceptance and Project B operational promotion remain separate. Live order execution remains disabled. |

## Why two worktrees are still useful

At this inspection there was one running dashboard on port 5000; the development port 5001 was not running. The second checkout is a source and data isolation boundary, not a second collector that needs to compete for ViewPoint. Production contains recent collector timeout, partial receipt and monitor repairs. Development contains uncommitted terminal, replay, SQLite persistence, futures parsing and UI work. Copying one whole checkout into the other would mix these unfinished changes and make rollback difficult. A selective promotion of tested Project B components is practical once their exact dependencies are reconciled.

Project B already has a genuine ViewPoint-associated `ALSI-DEC26.EDM` historical CSV in its isolated audit workspace: 154 raw rows, 153 eligible five minute bars, raw SHA-256 `44865911B1BB130EC2DE4BBD8B9E0B68E171F10BD573E5BB81634CBAD08D5EC4`. The 12:45 SAST raw row and stored/API/visible tooltip agree at `101522 / 101552 / 101488 / 101501`, volume `48`. Its isolated receipt was 4 December **14:53:22.318184 SAST**; the file last-write clock was **13:04:48 SAST** and does not prove download completion. See the [native persistence update](../../../JSE-Trading-Execution-Dash-dev/docs/project_b/recovery/PROJECT_B_NATIVE_FUTURES_PERSISTENCE_UPDATE_2026-12-04.md) in the development checkout. Automatic collection, ALMI availability, live/delayed status, account-specific contract terms and execution readiness remain unverified.

## Next actions, in dependency order

1. **Finish ViewPoint ownership without disturbing the collector session.** Identify the current equity worksheet and dedicated Project B futures worksheet. Use the proposed names `SHARES` for the operational equity chart and `ALMI` for the futures worksheet. Record both worksheet and chart-widget identities; a worksheet name alone is insufficient. If UI automation is denied again, use one precise owner action to rename the two worksheets, then resume code work.
2. **Implement one export coordinator.** Route equity requests to the pinned `SHARES` widget and futures requests to the dedicated futures widget. Serialize navigation and downloads across both. Bind each GUID-named download to the initiating request using stable-file completion, source content, exact instrument/contract, interval, bar timestamps and SHA-256. An equity request must never switch the futures chart, and an ALMI request must never overwrite a share selection.
3. **Prove native futures acquisition.** On the dedicated futures chart, verify the exact ALMI identifier, expiry, permitted five minute OHLCV export and live/delayed indication; repeat a fresh ALSI export. Preserve raw bytes and separate source, download/acquisition and store clocks. Keep price units in futures index points unless the source proves otherwise. Check permitted automated storage/collection before scheduling it.
4. **Close the isolated data path.** Reuse Project B's existing futures store and chart. Verify raw CSV → normalized completed bars → isolated SQLite → API → visible tooltip and eligible hypothesis input. Test duplicate/revised/incomplete bars, missing ALMI data and independent ALSI operation. Do not substitute synthetic bars for native prices.
5. **Measure one open-market alternating run.** Demonstrate equity and futures exports in the same period with no chart switching, cross-instrument file attribution or lost share-monitor lease. Record elapsed time and failures so the benefit of the Top 40 scope can be measured rather than assumed.
6. **Prepare selective Project B promotion.** Compare the current operational and development diffs file by file, retain production collector repairs, and select only tested terminal/API/store components. Keep futures sizing and broker-ready instructions unavailable until contract multiplier, tick, margin, fees and account entitlements are verified. Complete the existing M3–M6 evidence and regression work before operational promotion; do not invent another P0 milestone.
7. **Maintain the dated universe.** Acquire a reliable permitted J200 constituent update at each quarterly review, reconcile symbols and ISINs, archive old manifests and use each manifest only from its actual effective date. Avoid rewriting past rankings or research records.

## Immediate next executable task

Work in the development checkout first. Read `AGENTS.md`, `docs/email_report/CONTEXT.md`, `docs/email_report/PLAN.md`, the latest Project B recovery checkpoint and this report. Compare the existing production collector edits against development without overwriting either. Implement a small shared export coordinator with explicit `SHARES` and dedicated futures worksheet/widget identity, a single export lock and per-request download attribution. Use isolated tests and retained CSVs before touching the authenticated ViewPoint session. Then verify alternating equity and ALSI/ALMI exports in the authorised session. Keep the operational dashboard and its collector usable throughout; do not merge or submit an order. Save actual source/export/store/API/chart clocks and update the canonical Project B checkpoint.

**Paths:** The Top 40 change record is [`docs/changes/2026-12-04-top40-universe.md`](../changes/2026-12-04-top40-universe.md). The detailed J200 design decision is [`docs/adr/2026-12-04-j200-universe.md`](../adr/2026-12-04-j200-universe.md). Operational activation and browser artifacts are under `runtime/top40-universe-20261204/`. Project B native futures evidence remains in the development checkout under `docs/project_b/recovery/` and `runtime/project-b-audit/`.
