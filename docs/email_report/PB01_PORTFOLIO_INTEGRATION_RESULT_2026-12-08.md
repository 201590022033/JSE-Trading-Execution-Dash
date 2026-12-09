# PB01 shared ViewPoint portfolio — 8 December 2026

## 9 December operational follow-up

This supersedes the 8 December statements that PB01 remained solely in an
isolated candidate and that no operational transition had occurred.

| Requirement | Current status |
|---|---|
| Implementation | **Integrated in the active operational dashboard/report code.** `PortfolioSnapshotStore` remains the single persistent source for the Accounts dashboard and morning report; the serialized collector has a portfolio request path. |
| Synthetic browser verification | **Complete; retained unchanged.** Existing isolated headless tests cover fresh, stale, unavailable, partial, confirmed-empty and uncollected data, working orders, persistence, and browser error checks. |
| Native broker verification | **Not complete.** The one authorized supervisor invocation recorded unrelated Edge as non-blocking, but collector startup timed out at OST navigation before authentication or a ViewPoint panel was verified. No portfolio request was made and no broker values were read. |
| Operational activation | **Dashboard integration active; native portfolio read remains gated.** Dashboard health is SHADOW on `localhost:5433/trading`, with live execution disabled. The shared snapshot file is absent and the Project B snapshot-read flag remains off. |
| Morning report | **Schedule unchanged.** The 08:00 task remains Ready and last returned 0. The previously generated no-send preview showed the portfolio as unavailable; no additional preview or email send was performed. |

The collector process and task-created dedicated Edge processes exited after
the timeout; no heartbeat or validated snapshot exists. The exact receipt,
task configuration, database comparison, backups, and tests are recorded in
the [M6 activation result](../m6/PROJECT_B_M6_OPERATIONAL_ACTIVATION_RESULT_2026-12-09.md)
and [canonical recovery checkpoint](../project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md).
Broker execution remains manual-only; no order or account action was
performed, and no additional/test email was sent.

## Completion status at the 8 December candidate checkpoint (historical)

| Requirement | Status | Evidence |
|---|---|---|
| Implementation | **Complete in the isolated development candidate** | Shared validated snapshot; serialized read-only collector; five-minute/startup scheduling; 07:58 SAST morning priority; dashboard and email wiring; explicit partial/stale/unavailable states. |
| Synthetic browser verification | **Complete** | Headless Playwright/Edge covered fresh, stale, unavailable, partial account, confirmed-empty and uncollected positions, working orders, selected-panel extraction, snapshot persistence and restoration of the chart worksheet. No console, page, failed-request or HTTP error entries. |
| Native broker verification | **Not complete** | The operational owner is active, but its request protocol supports only equity/futures. No portfolio request was sent, no account values were read, and native panel compatibility is unverified. |
| Operational activation | **Not complete** | No operational file, process, profile, session, schedule or email was changed. The development collector has no running owner/profile. |

Synthetic values and the email preview are not live portfolio evidence. Broker
execution remains manual only; no order submission, cancellation, amendment or
account modification was added or performed.

## Implementation and data flow

The candidate reads the visible, uniquely identified ViewPoint Portfolio
worksheet through the existing serialized collector owner. It parses exact
balance labels and headed position/order tables, masks a unique account
identifier, and marks conflicting account identities partial rather than
choosing one. It restores the prior worksheet after the read and atomically
persists validated observations at
`runtime/portfolio/snapshot.json`. A missing snapshot schedules an initial
request immediately; regular requests are due after 300 seconds, and a
weekday 07:58 SAST request receives morning-report queue priority. The queue
remains single-owner and fair to equity/futures requests.

The authenticated accounts dashboard and `read_portfolio_status()` consume the
same local snapshot. Account completeness is now explicit in the dashboard and
email; positions and working orders distinguish confirmed empty from
uncollected. Missing or invalid portfolio data becomes an unavailable
portfolio section and does not prevent report rendering. The existing email
schedule is unchanged. The no-send preview contains account value, available
cash, a synthetic open position and broker-style P&L, a synthetic protective
stop, source/retrieval time, freshness and completeness:

- [Synthetic no-send HTML preview](../../runtime/daily-report/pb01-synthetic-no-send-preview-2026-12-08.html) — SHA-256 `c2a6d99d3192804e555bf5169bb8ba9b88e0a1833b42013ffb6d90bc0455376b`
- [Synthetic no-send plain-text preview](../../runtime/daily-report/pb01-synthetic-no-send-preview-2026-12-08.txt) — SHA-256 `8f1b81244707e9546635cd5403ca8815e3c51ef3ff88ba7efe12ba6fb3f457c6`

Both files state `SYNTHETIC PB01 FIXTURE - NOT LIVE`. Neither was sent.

## Native runtime assessment at 10:28 SAST on 8 December (historical)

Read-only metadata checks at approximately 10:28 SAST found:

- The operational `viewpoint-requests` heartbeat was current (less than one
  second old at the check), and the operational Edge profile's `Local State`
  file existed. This establishes an active collector/profile, **not** an
  authenticated ViewPoint account.
- At that checkpoint, the operational request coordinator defined only
  `equity` and `futures`; the later integrated collector adds a `portfolio`
  request path. No native portfolio request has since been sent because the
  one controlled startup did not verify authentication or the ViewPoint panel.
- No portfolio snapshot exists in either the development or operational
  checkout. No real account balances, positions or working orders were read.
- The development checkout has neither a collector heartbeat nor its own
  retained Edge profile. Starting it would create a competing/unauthed browser
  owner rather than reuse the operational session.

Accordingly, native broker verification and operational activation remain
incomplete. The synthetic DOM test validates the candidate mechanism, not the
real ViewPoint DOM, account selector, or account labels.

### Safe activation procedure recorded on 8 December (superseded)

At a separately approved idle transition, selectively stage the reviewed
candidate files into the operational checkout while preserving its existing
equity repairs. Keep the existing operational
`runtime/local-swing-data/strategy-radar/viewpoint-edge-profile`; do not copy it
or launch another browser. Using the operational owner's normal process
manager, gracefully stop that single owner only after its chart/export queue is
idle, then wait for its heartbeat to disappear and its collector lock to
release. Start exactly one updated owner from the operational checkout with:

```powershell
.\.venv\Scripts\python.exe -m application.strategy_radar.viewpoint_collector
```

Confirm the same profile is reused and one fresh heartbeat is present. Only
then issue one bounded read-only portfolio request through that owner, compare
the selected account and extracted values against visible labelled fields,
and verify the resulting snapshot in both dashboard and no-send email
rendering. Do not silently restart the current owner or perform an order action.

## Original development-candidate files (historical)

- `application/portfolio_snapshot.py`
- `application/strategy_radar/viewpoint_portfolio.py`
- `application/strategy_radar/viewpoint_collector.py`
- `application/strategy_radar/viewpoint_export_coord.py`
- `connected_accounts.py`
- `connected_portfolio_api.py`
- `static/js/accounts.js`
- `application/daily_report/sources.py`
- `application/daily_report/portfolio_contract.py`
- `application/daily_report/email_layout.py`
- `test_portfolio_snapshot.py`
- `test_portfolio_browser.py`
- `tests/test_daily_report_email_layout.py`
- `docs/email_report/PLAN.md`
- `docs/project_b/recovery/PROJECT_B_RECOVERY_CHECKPOINT.md`
- `docs/email_report/PB01_PORTFOLIO_INTEGRATION_RESULT_2026-12-08.md`
- `runtime/daily-report/pb01-synthetic-no-send-preview-2026-12-08.html`
- `runtime/daily-report/pb01-synthetic-no-send-preview-2026-12-08.txt`

## Regression evidence at the candidate checkpoint (historical)

- Current focused snapshot, parser, scheduler, browser and email run:
  **24 passed**. The browser test used an isolated headless Edge context and
  local synthetic Flask server; all test-created processes and contexts were
  closed.
- Final offline suite: **2,444 passed, five skipped**.
- Protected-artifact verifier: **54 checked, zero failures**.
- Python compilation, `node --check static/js/accounts.js`, and `git diff
  --check`: passed.
- Earlier retained evidence remains: the pre-final-renderer full suite passed
  2,437 tests with five skips; the post-renderer focused run passed 76 tests.

At that checkpoint, the development branch was `email-report-phase2`, based
on `68c9f0aa6b5e2ee56642e86b625a457b08a4dd67`; no commit had yet been
created there.

## Recommended next action at the 8 December checkpoint (superseded)

After an approved idle transition, perform the controlled single-owner
activation described above, then complete one read-only native portfolio
observation and verify its shared snapshot. Until that is done, do not describe
the integration as operational.

## Current single recommended next executable action

Inspect the next naturally scheduled supervisor receipt once after its
30-minute cooldown. If the ViewPoint panel is verified and a validated
snapshot already exists, perform one bounded read-only check of that shared
snapshot and its dashboard/report status. Do not trigger another manual start,
request a login, send an email, or perform a broker action.
