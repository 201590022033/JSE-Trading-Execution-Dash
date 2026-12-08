# Top 40 instrument universe and Project B collection recommendation

Owner authorised the same eligibility policy in operational master and the
isolated development checkout on 4 December 2026. This is maintenance within
the existing roadmap; P0 and M0 acceptance is unchanged.

## Implemented scope

`instrument_universe.py` reads `config/jse_top40_universe.json`. The current
roster contains 41 security lines for 40 companies. New cash-share selections
use that roster. Share CFDs and SSFs require an eligible underlying; registered
non-share instruments, including ALSI and ALMI, retain their existing capability
and execution restrictions. No entitlement or liquidity is inferred.

The policy is wired into current Zebra ranking and old snapshot presentation,
public share selectors, Radar catalog/manual selection and pinning, enabled
intraday definitions, replay setup, daily job execution, prepared context,
swing evaluation, five-minute monitoring, collection submission and collector
export. The four existing ETF benchmarks remain collection context. A rejected
share does not stop eligible shares. Existing raw archives, news/SENS intake,
saved results and watch history remain readable. Calculators without a selected
instrument remain illustrative; selected-share requests enforce eligibility.

Current ranking evidence before activation: 65 retained candidates, 20 eligible
under the new policy. Previous Top 5: MTU, SBP, ACS, GPL, GFI. Filtered Top 5:
GFI, IMPJ, MTN, CFR, BHP. Ranking scores are unchanged. These are retained
observations, not fresh quote or profitability claims. The roster remains a
maximum of five shares plus the existing pin and distinct required benchmarks;
reduced retries are expected, not a measured throughput improvement.

## Membership provenance and limits

Full roster: https://tradeintel.co.za/jse/constituents (secondary provider).
JSE's 2 December review, republished by ShareData:
https://sharedata.co.za/sensad.asp?id=568671 . It announces no Top 40 membership
changes effective 21 December. It corroborates 18 member ISINs; remaining ISINs
are explicitly null and selection uses exact venue symbols. This is not a
licensed full index feed. Source bytes, hashes and acquisition clocks are under
`runtime/top40-universe-20261204/`; source receipts are also in the manifest.

Policy starts 4 December. It does not manufacture prior constituent history.
Earlier evaluations keep legacy behavior. New replay selection uses today's
universe and is therefore a current-universe historical study, not a historical
index-membership backtest. A later membership update must retain this manifest
as an archived version and cite its effective date; never backdate it. The
status endpoint `/api/instrument-universe` exposes provenance and review due
status. Refresh of the membership file is presently reviewed/manual. A missing
automatic membership feed does not disable otherwise valid market data.

## Validation and activation evidence

See `runtime/top40-universe-20261204/` for before-status inventories, consistent
SQLite backups, source files, shared-code hashes, test logs and browser evidence.
The two worktrees have identical policy/configuration. Their existing feature
differences were preserved. No unrelated dirty edits were committed or reverted.
Final runtime results are recorded below.

## Recommendation on consolidating Project B

Do not merge the complete development worktree into production yet. Production
has newer collector timeout/partial-receipt and monitor recovery changes;
development has uncommitted terminal, replay, persistence and futures-parser
repairs. Wholesale copying in either direction would lose useful differences.
No development listener was running on port 5001 during this inspection, so
there were not two active dashboard servers causing the observed contention.

Use one persistent operational ViewPoint session and one collection coordinator.
Keep code development isolated and launch its UI only during testing. Give
equities a named SHARES worksheet/widget and futures a separately identified
ALMI/ALSI worksheet/widget. Pin both worksheet AND widget identity, serialize
navigation/export, and attribute each opaque download to the initiating request
before import. Share retained raw exports through a read-only interface; let
Project B retain normalized futures bars and simulation positions in its own
store. Do not let development write to operational equity stores.

The Top 40 filter reduces thin-share requests but does not implement worksheet
ownership or export locking. Moving Project B into production would not solve
that race. Automatic ALMI acquisition and futures live/delayed status remain
unverified. Historical native ALSI file-to-store/API/chart integration and the
synthetic lifecycle are evidenced in the development recovery reports; they do
not establish live automatic collection.

Next work package: reconcile the existing production collector repairs into an
isolated candidate, implement named worksheet/widget ownership and one shared
export lock, then verify alternating equity/futures exports without symbol or
download contamination. Promote that bounded repair separately. A later
selective Project B release can expose the tested replay/historical terminal on
the operational dashboard with execution disabled and a reversible configuration.

## Final live verification — 4 December 2026

Production dashboard `/health` and `/api/instrument-universe` return HTTP 200.
`/api/public-shares` and Radar catalog each expose 41 eligible securities; GPL
is absent. The current screen retains 65 historical share records, of which 20
are eligible. Visible Top 5: GFI, IMPJ, MTN, CFR, BHP. The actual browser shows
“JSE Top 40 share universe · 20 eligible of 65 retained share histories” and
“DEMO & PAPER · NOT LIVE MONEY.” The screenshot and browser network result are
`runtime/top40-universe-20261204/production-top40.png` and
`browser-result.json`. The browser guard prevented unrelated POST requests;
those aborted requests are recorded, and no page errors occurred. The 41-member
Radar catalog returned in 0.113 seconds after the fast selector change.

Production full safe suite: 2,360 passed, five skipped. Final focused suites:
74 production and 49 development passed. Protected artifacts: 54/54 in each
checkout. Node syntax checks passed. The dashboard and monitor were reloaded
with saved settings. Collector and PostgreSQL processes and environment file
hashes stayed unchanged; `activation.json` records this. The monitor has a
valid running lease and retains its existing 300-second profile. The collector
itself was intentionally not reattached or restarted; the next open-market
cycle is needed to measure export contention and ALMI acquisition.

The J200 manifest is reviewed manually; it must be refreshed after quarterly
changes. No claim of real-time membership automation or historical index
constituency is made. No source data was deleted. Both worktrees remain dirty
with their existing owner and Project B changes; no commit, merge or push.
