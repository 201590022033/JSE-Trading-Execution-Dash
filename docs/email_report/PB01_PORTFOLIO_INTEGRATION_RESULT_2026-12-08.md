# PB01 shared ViewPoint portfolio — 8 December 2026

## Latest operational update — after-close 8 December 2026

The tested candidate is released locally on operational `master` at
`a242c24ed34e2691d238e09270cacf2ac0e763a9` (parent
`b8bb2950f5ec9eca1df325b9d5b19f56ccf2b8ca`); the release is unpushed.
Pre-release tag `pb01-pre-release-2026-12-08-1705` points to that parent.
The 17:05 SAST backup/preflight and release are complete, not outstanding.

The exact 15-file release inventory is:
`application/daily_report/email_layout.py`,
`application/daily_report/portfolio_contract.py`,
`application/daily_report/sources.py`, `application/portfolio_snapshot.py`,
`application/strategy_radar/viewpoint_collector.py`,
`application/strategy_radar/viewpoint_export_coord.py`,
`application/strategy_radar/viewpoint_portfolio.py`, `connected_accounts.py`,
`connected_portfolio_api.py`,
`docs/email_report/PB01_PORTFOLIO_INTEGRATION_RESULT_2026-12-08.md`,
`docs/email_report/PLAN.md`, `static/js/accounts.js`,
`test_portfolio_browser.py`, `test_portfolio_snapshot.py`, and
`tests/test_daily_report_email_layout.py`.

| Requirement | Status |
|---|---|
| Implementation | **Complete and released locally.** |
| Synthetic browser verification | **Complete.** |
| Native broker verification | **Incomplete.** The dedicated profile reached normal OST sign-in; no credentials were entered, no account fields were read and no snapshot was written. |
| Operational portfolio activation | **Incomplete.** The dashboard and monitor are restored, but the PB01 collector is not authenticated/running; native display and automatic refresh are unverified. |

Dashboard health is HTTP 200 on port 5000 (dashboard PID 68932); PostgreSQL
remains on port 5433 (PID 7320). Report status is configured, scheduled, and
has schedule controls enabled. The existing `JSE Dash Morning Report` task is
Ready for 08:00 SAST on 9 December. The monitor reports
`AVAILABLE`, worker running, enabled, and `live_execution=false`; its separate
ViewPoint collection state remains `START_OST_SETUP`. No portfolio snapshot
exists. Existing equity/futures collection was not intentionally altered.

A fresh no-send operational preview was generated successfully and explicitly
states “Portfolio snapshot unavailable. No balance or position is assumed.”
No delivery marker was created and no email was sent:
[HTML preview](../../../JSE-Trading-Execution-Dash/runtime/daily-report/2026-12-07-20261208T151659802195/report.html) ·
[plain-text preview](../../../JSE-Trading-Execution-Dash/runtime/daily-report/2026-12-07-20261208T151659802195/report.txt).
HTML SHA-256: `75651de727e0036d2ccc30a7b575c47f8228734a8b1f87ee50c79be4208f397d`;
plain-text SHA-256: `b7c0c865572dbc422b53aeb687a43bad21245fd33e9d46ae132debfb951a56c4`;
report snapshot SHA-256: `b9715b328400a481aac4350c0e7f4d5c1369d5f066be3b4a16fca91d29307449`.
This proves missing portfolio data does not prevent report preparation; it is
not native data or scheduled-delivery evidence.

The account page was not loaded for this check because its initial refresh can
authenticate to the separate IG Demo integration. No such request was made.
Dashboard service health is verified, but native portfolio display is not.

Operational backups were validated before release. The receipt is
[here](../../../JSE-Trading-Execution-Dash/runtime/daily-report/release-backups/project-b-release-20261208T170523940412+0200.json).
PostgreSQL dump: 2,117,541 bytes, SHA-256
`75f5f62189c75c1dff572766273956045491c68b1d0571d2ebc939d6e671ae47`,
111 TOC entries. Monitor backup: 946,176 bytes, SHA-256
`4c65abebe5c208f6ae6d30ee0067a58e049ab1a9b5576703827bff4e6f3ed5f0`,
integrity `ok`, 65 events and 11 tier upgrades.

**Next executable action:** when the existing dedicated browser profile is
already authenticated through the normal ViewPoint flow, perform one bounded
read-only collection through the single operational owner; compare fields to
the labelled broker UI, persist the first snapshot, then verify dashboard and
no-send preview from that snapshot. Do not request another login, launch a
competing browser, or perform broker actions.

## Development candidate acceptance (pre-release)

| Requirement | Status | Evidence |
|---|---|---|
| Implementation | **Complete in the isolated development candidate** | Shared validated snapshot; serialized read-only collector; five-minute/startup scheduling; 07:58 SAST morning priority; dashboard and email wiring; explicit partial/stale/unavailable states. |
| Synthetic browser verification | **Complete** | Headless Playwright/Edge covered fresh, stale, unavailable, partial account, confirmed-empty and uncollected positions, working orders, selected-panel extraction, snapshot persistence and restoration of the chart worksheet. No console, page, failed-request or HTTP error entries. |
| Native broker verification | **Not complete** | The pre-release owner accepted only equity/futures. The later PB01 release added portfolio support, but its startup reached normal OST sign-in; no native values were read. |
| Operational activation | **Not complete at this checkpoint** | This was superseded by the controlled local release recorded above. The portfolio collector remains unauthenticated and native activation is still incomplete. |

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

## Historical pre-release native runtime assessment — 10:28 SAST

This section records the pre-release assessment only; the latest operational
status and release evidence are recorded at the top of this report.

Read-only metadata checks at approximately 10:28 SAST found:

- The operational `viewpoint-requests` heartbeat was current (less than one
  second old at the check), and the operational Edge profile's `Local State`
  file existed. This establishes an active collector/profile, **not** an
  authenticated ViewPoint account.
- The operational checkout's request coordinator defines only `equity` and
  `futures`; it does not accept `portfolio`. Sending a candidate request to it
  would be unsupported and could leave work stranded or interfere with
  collection, so no request was enqueued.
- No portfolio snapshot exists in either the development or operational
  checkout. No real account balances, positions or working orders were read.
- The development checkout has neither a collector heartbeat nor its own
  retained Edge profile. Starting it would create a competing/unauthed browser
  owner rather than reuse the operational session.

Accordingly, native broker verification and operational activation remain
incomplete. The synthetic DOM test validates the candidate mechanism, not the
real ViewPoint DOM, account selector, or account labels.

### Initial safe activation plan (superseded by the release update above)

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

## Development worktree changes and synthetic artifacts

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

## Regression evidence

- Exact released candidate `a242c24ed34e2691d238e09270cacf2ac0e763a9`:
  **2,378 passed, five skipped**; focused portfolio/email tests:
  **41 passed**; protected checks: **54/54**.
- Accepted isolated development evidence: **2,444 passed, five skipped**;
  focused snapshot/parser/scheduler/browser/email run: **24 passed**;
  protected-artifact verifier: **54 checked, zero failures**.
- The headless browser acceptance used an isolated context and local synthetic
  Flask server; all test-created processes and contexts were closed. The
  synthetic suite was not repeated for the operational release follow-up.
- Python compilation, `node --check static/js/accounts.js`, and `git diff
  --check`: passed.
- Earlier retained evidence remains: the pre-final-renderer full suite passed
  2,437 tests with five skips; the post-renderer focused run passed 76 tests.

The operational release commit is local-only and unpushed. The current report
and recovery-checkpoint updates are documentation changes in the isolated
development worktree; they are not included in the operational release commit.

## Single recommended next executable action

When the existing dedicated browser profile is already authenticated through
the normal ViewPoint flow, perform one bounded read-only collection through
the single operational owner, compare fields to the labelled interface,
persist the first snapshot, and verify dashboard and no-send email from that
snapshot. Do not request another login or describe the integration as fully
operational until this succeeds.
