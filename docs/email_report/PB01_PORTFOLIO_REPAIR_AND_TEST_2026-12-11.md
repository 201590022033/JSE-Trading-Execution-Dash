# Portfolio and morning report repair, 11 December 2026

The 08:00 SAST delivery record has a valid snapshot checksum and an empty
portfolio section. The existing collector ran later in the morning session,
but its 12:51 SAST portfolio attempt recorded `PORTFOLIO_CONTROL_UNAVAILABLE`.
The shared snapshot had no successful broker observation. A 13:05 SAST
collector startup then exited with `VIEWPOINT_PANEL_NOT_VERIFIED`, before
verifying authentication or a worksheet. The same-day gate prevented another
launch.

## Changes and tests run today

- In the existing serialized collector, support a unique, exact Portfolio
  toolbar action as well as the Portfolio worksheet. Wait for the associated
  Portfolio panel and a visible table, then close a named Portfolio dialog
  with its own close control and restore the original chart worksheet.
- Keep the dashboard's selected account through refresh and respect the
  shared snapshot's stale state after a failed capture. The report uses the
  same snapshot, carries section freshness, and explains known collection
  failures in its HTML and plain text.
- The isolated Playwright test opened a delayed toolbar dialog, captured
  balances, positions and orders, closed the dialog, preserved the chart
  worksheet and matched the displayed dashboard and email data from the same
  snapshot. The toolbar and values in this test are synthetic.
- The isolated Project B browser journey passed. The running dashboard
  responded to the swing, opportunities, Backtest Lab status and Project B
  reads. Both futures contracts returned 12 retained native 30-minute bars
  each. Checks of the raw bytes and normalized rows through an explicitly
  read-only SQLite connection agreed with the replay API.

| Contract | Latest completed retained bar (SAST) | Replay status |
| --- | --- | --- |
| ALSI-DEC26.EDM | 11 Dec 12:00 | Stale research data |
| ALSIMN-DEC26.EDM | 11 Dec 09:30 | Stale research data |

## Release

The focused suite passed 33 tests. The offline suite ran 2,584 tests with
five skips, and the protected-artifact checker passed all 54 checks.
The reviewed development commit `45796e3` was selectively applied to
operational `master` as `e22fbde`. Rollback reference:
`rollback/pre-pb01-portfolio-repair-20261211`.

The initial dashboard preflight detected active HTTP requests. After those
drained, the standard preflight and graceful restart passed. Health confirmed
`e22fbde`, `SHADOW`, one loopback listener on port 5000 and PostgreSQL
`localhost:5433/trading`. The existing morning report and collector
supervisor tasks remained scheduled. The previous collector lifecycle is
`EXITED` with no heartbeat. Today's automatic, failed recovery and planned
maintenance counts remain 1, 1 and 1.

The operational 13:55 SAST no-send preview rendered the observed collection
failure in both HTML and text. The preview is retained locally in
`runtime/daily-report/2026-12-10-20261211T115524819442`. The morning report's
delivery state checksum matched before and after the preview.

## Native acceptance

The dashboard and email software can be exercised with retained or synthetic
evidence today. A current broker comparison requires a verified ViewPoint
session and a successful capture for the intended portfolio. The broker's
current control, account identity and figures have yet to be verified. PB01
and overall M6 acceptance remain open.

**Next executable task:** On the first scheduled supervisor run that verifies
the existing ViewPoint panel, compare one automatic capture of the designated
portfolio with the protected dashboard view and a no-send morning report.
This comparison can run outside market hours.
