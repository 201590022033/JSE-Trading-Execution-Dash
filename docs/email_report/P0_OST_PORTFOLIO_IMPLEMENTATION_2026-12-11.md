# P0 OST portfolio implementation and acceptance — 11 December 2026

Dashboard [Portfolio & Demo](http://127.0.0.1:5000/#view=portfolio) and
[Project B](http://127.0.0.1:5000/project-b). Operational branch `master`.
Rollback reference `rollback/pre-p0-ost-portfolio-20261211` at `eaac941`.

## Baseline and recovery

The last operational portfolio attempt at 12:51 SAST recorded
`PORTFOLIO_CONTROL_UNAVAILABLE`. The snapshot contained zero captured rows
and no successful retrieval time. At 13:05 SAST the existing collector
exited during ViewPoint navigation with `VIEWPOINT_PANEL_NOT_VERIFIED`.
The sanitized diagnostic recorded a timeout before reaching ViewPoint and
observed neither a broker authentication form nor a worksheet.

The continuation preserved the three interrupted agent changes in the
single operational checkout. The Recovery work covers startup navigation
and supervisor classification. The Extraction work covers exact portfolio
selection, table classification and account-scoped persistence. The
Dashboard work covers authorized capture requests, queue status and the
Portfolio & Demo display. The lead integrates these paths, runs the release
checks and maintains the shared morning-report reader.

## Files and behavior

| Package | Changed files | Delivered behavior |
| --- | --- | --- |
| Recovery | `viewpoint_collector.py`, `viewpoint_supervisor.py`, and their focused tests | One normal OST launcher fallback in the same persistent Edge context after failed direct navigation. Diagnostics separate navigation, visible auth and worksheet verification. |
| Extraction and integrity | `viewpoint_collector.py`, `viewpoint_portfolio.py`, `portfolio_snapshot.py`, `test_portfolio_snapshot.py`, `test_portfolio_browser.py` | Exact designated account identification, ownership checks, separate position and order classification, deduplication, worksheet restoration before atomic publication, and same-account last-known data. |
| Dashboard and scheduling | `viewpoint_export_coord.py`, `viewpoint_portfolio_requests.py`, `connected_accounts.py`, `connected_portfolio_api.py`, `templates/dashboard.html`, `static/js/accounts.js`, `static/css/accounts.css`, `test_portfolio_refresh.py` | Authenticated local request to the serialized collector with coalescing, expiry and a polled receipt. Separate source views, section freshness, last successful update and error messages. |
| Morning email | `application/daily_report/sources.py`, `portfolio_contract.py`, `report.py`, `email_layout.py`, `tests/test_daily_report_email_layout.py` | Shared snapshot in HTML and text, with unavailable and stale sections distinguished from fresh broker-confirmed empty sections. |

## Reporting

The morning report reads the same snapshot as Connected Accounts. It uses
the retained portfolio even when dashboard research endpoints are down.
Both formats label stale retained rows. A broker-confirmed empty section
requires a fresh, complete read. The report omits raw account IDs and broker
order IDs. The current portfolio integration is display-only.

## Regression evidence

- Recovery agent tests passed 95 checks across startup, supervisor,
  collector and equity work roster, including intercepted Edge navigation.
  An exploratory Edge probe exposed a pre-commit Chromium race. The retained
  regression passed after the collector waited for browser navigation to settle.
- The extraction agent passed 49 focused snapshot, browser and reconciliation
  tests. Its initial browser run caught an outdated UI wording assertion.
- The dashboard agent passed 19 focused checks. The synthetic Playwright
  workflow exercised manual click, HTTP 202, queue admission, terminal receipt
  and reread of the newly persisted snapshot.
- Morning-report suite passed 93 checks. Two assertions on the initial run
  caught changed dashboard-unreachable wording. The wording was corrected
  and the suite rerun successfully.
- The protected-artifact checker passed all 54 checks.
- The isolated Project B browser journey reached the frozen hypothesis
  matrix, where the read-only request returned HTTP 503. The same request
  returned 503 from the running baseline `eaac941`. Its retained-data
  evaluator raised `Partial bars cannot masquerade as complete timeframes`.
  The portfolio work leaves that evaluator and its evidence unchanged.
