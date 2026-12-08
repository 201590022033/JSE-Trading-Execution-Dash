# Daily email report — implementation plan

Owner request: implement the supplied morning-report specification under the
System tab, use the existing E: mail configuration, and complete the live
release without disturbing Project B research, OST/ViewPoint sessions or
broker controls.

## PB01 shared ViewPoint portfolio — 8 December 2026

The PB01 implementation is in the isolated `email-report-phase2` worktree at
base `68c9f0aa6b5e2ee56642e86b625a457b08a4dd67`. It adds one private local
snapshot consumed by the authenticated accounts dashboard and the 08:00 email,
plus read-only collection through the existing serialized ViewPoint browser
owner. **Implementation is complete in the development candidate; synthetic
browser verification is complete; native broker verification and operational
activation are incomplete.** The collector navigates to the unique Portfolio
worksheet, parses exact-labelled values and headed positions/orders tables,
rejects ambiguous account identity, restores the prior worksheet, persists
atomically, refreshes on startup and every five minutes, and prioritises the
08:00 report at 07:58 SAST. The email reader and dashboard use the same local
snapshot; a missing or invalid portfolio remains an unavailable report section
instead of blocking the report. No second broker profile, order operation,
email send, operational restart, or promotion was performed.

The isolated headless Playwright/Edge browser exercised fresh, stale,
unavailable, partial-account, confirmed-empty and uncollected-position states,
including working-order/protective-stop display. A synthetic ViewPoint DOM test
also verified Portfolio-tab selection, field extraction, persistent snapshot
write and restoration of the original chart worksheet. Browser console, page,
request and HTTP error checks were empty. Test-created server, browser context
and browser process were closed. This does not establish native ViewPoint DOM
compatibility.

Final verification: **2,444 offline tests passed, five skipped**; **24 focused
portfolio/browser/email tests passed**; protected artifacts **54 checked, zero
failures**; Python compilation, `node --check`, and `git diff --check` passed.
The no-send preview contains only synthetic data and is labelled not live:
[HTML](../../runtime/daily-report/pb01-synthetic-no-send-preview-2026-12-08.html)
and [plain text](../../runtime/daily-report/pb01-synthetic-no-send-preview-2026-12-08.txt).
The HTML SHA-256 is `c2a6d99d3192804e555bf5169bb8ba9b88e0a1833b42013ffb6d90bc0455376b`.

Read-only runtime metadata showed the operational collector heartbeat active
and its retained Edge profile present, but its request protocol accepts only
equity/futures work; it cannot safely receive a portfolio request. No portfolio
snapshot exists in either checkout, and authentication or native account values
were not verified. Do not send an incompatible request, launch a competing
browser, or restart the existing owner. The precise controlled activation step
is in [the PB01 result](PB01_PORTFOLIO_INTEGRATION_RESULT_2026-12-08.md).

## Approved morning layout — implementation candidate, 2 December 2026 (historical)

- [x] Replaced the technical text-dump email with the supplied compact,
  table-based 680px HTML layout and matching plain-text alternative. It shows
  the four summary tiles, attention-ranked top five headlines, six-condition
  share table, placeholder-level backtest candidates, proposed-strategy
  placeholder, portfolio block, up to three cautions, and dashboard footer.
  The existing attention values and six checklist states are displayed as
  supplied; collection, scoring, and the 08:00 schedule were not changed.
- [x] Added the optional typed PortfolioStatus object and allow-list.
  Manual-journal and paper-fill rows are not holdings and are not used to
  estimate cash, exposure, or P&L. The earlier
  `PROJECT_A_PORTFOLIO_SOURCE_NOT_WIRED` note below is superseded by PB01 above;
  native activation remains unverified.
- [x] Kept proposed strategy changes as “No new proposals.” The existing
  research-proposal endpoint supplies per-share conditional references, not a
  strategy-change or hypothesis-change feed, so it is not presented as one.
- [x] The 91 daily-report tests pass, including empty/partial report handling,
  portfolio placeholder and test-only populated data, six dots, candidate
  ordering, plain text, escaping, and exclusion of the old technical dump.
- [x] Rendered the saved preview in local Edge at 720px: all five sections and
  the portfolio placeholder are visible, with no horizontal overflow. The
  visual check is saved at
  runtime/daily-report/email-layout-preview-2026-12-02.png.
- [x] Saved a labelled no-send HTML preview at
  runtime/daily-report/email-layout-test-preview-2026-12-02.html
  (SHA-256 b3c9b0cc8ca53ec3ec143271cbe9971a81d5ef07348ef50b977f575b8c54addd).
  The live source read returned watches, swing, monitor, freshness and calendar
  data; news was unavailable; portfolio showed the requested placeholder.
  The generated preview contained no password/account field or internal
  condition key.
- [x] Candidate `40c3dc2ec2572f079cc1d8b6e69d11ce1c52a966` passed three
  consecutive unchanged-tip safe suites (2,345 tests each; five skips each)
  and three protected-artifact checks (54/54 each). After-close backups,
  dashboard-only restart, enabled System controls, Ready 08:00 task, one
  labelled SMTP-accepted test, journal-scope denial, and post-release smoke
  checks are recorded in the release checkpoint below.

## Live release checkpoint — 2 December 2026

- [x] Fast-forwarded operational `master` from `9252b444b72e3feb424ab49dc91e20c8f8b5ea10`
  to tested candidate `40c3dc2ec2572f079cc1d8b6e69d11ce1c52a966`. Rollback
  tag `project-b-email-pre-release-20261202-9252b44` resolves to the prior
  commit. Operational worktree is clean; the three unstaged M3/M4 edits remain
  untouched in the development worktree.
- [x] Three final safe test runs each passed 2,345 tests with five skips;
  each following protected-artifact check passed 54/54. The focused daily
  report suite passed 91 tests.
- [x] At 17:07 SAST created a PostgreSQL 18.6 dump and monitor SQLite backup.
  PostgreSQL dump SHA-256 is
  `e26c0bd58e81f977667dc68f9da3722cc555dd613f86c2c640746728df792443`
  with 126 TOC entries. Monitor backup SHA-256 is
  `87dd0b46e61d0a6fc1c3bf4a732d06b9f21df759fca2e5cae42b35c4c707f46c`,
  SQLite integrity is `ok`, and the retained event count is 21. The receipt
  is `runtime/daily-report/release-backups/project-b-release-20261202T170738915701+0200.json`.
- [x] Backed up and hashed operational `.env` and `.env.local` before editing.
  A separate byte-verified `.env.local` backup was made before adding the
  report-only journal token. The single
  `JSE_REPORT_SCHEDULING_ENABLED=1` setting remained intact. The selected E:
  mail file was not modified.
- [x] Restarted only the verified dashboard process tree. The new dashboard
  serves HTTP 200 from port 5000, reports `schedule_controls_enabled=true`,
  mail configured, task present, `implementation=AVAILABLE`, and
  `live_execution=false`. PostgreSQL remained on the same port-5433 process;
  it was not restarted.
- [x] `JSE Dash Morning Report` is Ready. Restored one local five-minute
  monitor worker tree with the saved 300-second `intraday_5m_research_v1`
  profile, desktop alerts enabled, and autostart disabled. Its lease is valid;
  the after-close status is CLOSED.
- [x] One post-promotion labelled test report was accepted by the mail server.
  The saved artifact is
  `runtime/daily-report/2026-12-01-20261202T152219229121`; the text and HTML
  are TEST-labelled, all sidecar hashes validate, no configured secret appears,
  and no production delivery marker was created. The normal 08:00 delivery
  marker was unchanged. Inbox receipt is not verified.
- [x] Read-only System-tab smoke passed. The local journal check passed with
  zero trade rows, and the report-only token was denied paper-control access.
  The System-tab smoke used the bundled local browser check after CUA could
  not access the Windows cursor; no OST or ViewPoint browser was touched.
- [x] Confirmed `origin/master` remained at the verified `9252b44` base and
  pushed tested candidate `40c3dc2ec2572f079cc1d8b6e69d11ce1c52a966` after
  clean live acceptance. No force-push was used.

## Historical phase status — 2 December 2026, 15:13 SAST

Phase 1 is live on operational `master` at `9252b444b72e3feb424ab49dc91e20c8f8b5ea10`.
Its weekday 08:00 SAST task called the operational checkout today, returned
exit 0, and produced the 1 December session report with a delivery marker.
The prior audit also records the message in the inbox at 08:00:37 SAST.

Phase 2 implementation is complete in development code commit
`1e8c65e7986530e80a5d7d51cea6e9f24a749a34` on `email-report-phase2`. It fixes
a scoped-journal integration gap found during the final release audit: the
report client loaded its token from `.env.local`, but the journal API previously
accepted only a process-environment token. The API now reads only the scoped
key from process environment, dashboard `.env.local`, or the selected mail
environment file, and duplicate file entries fail closed. This is a tested
descendant of the current operational and remote master. Do not confuse the
candidate's PREVIEW/TEST artifacts with production delivery.

## Implementation and candidate evidence

- [x] Read-only report assembly covers the specified sections, session-aware
  freshness, stale-data retries, holidays, Top 5 changes, share cards,
  scorecards, owner journal, paper-fill separation, SENS/news, data health,
  weekly review and digest. Missing or partial inputs remain explicitly
  labelled; report reads do not write the database.
- [x] SMTP uses multipart text and HTML, TLS 1.2+, bounded timeouts, three
  attempts, safe diagnostics and an idempotence marker. A labelled System-tab
  test on the base Phase 2 candidate was accepted by Gmail SMTP. One labelled
  post-promotion test on 2 December was also accepted; its inbox receipt was
  not independently checked.
- [x] Windows 08:00 weekday scheduling, missed-run handling, stale capture
  retries at 08:10/08:20, calendar skipping, unreachable-dashboard email,
  failure notification and duplicate suppression are implemented. The actual
  task is enabled, `StartWhenAvailable=true`, and points to the operational
  CLI and the same selected E: file used by the System setting.
- [x] System tab provides local configuration, preview, test-send, status and
  same-origin schedule controls. Schedule controls remain gated until
  `JSE_REPORT_SCHEDULING_ENABLED=1`; the optional tier-upgrade threshold
  defaults OFF.
- [x] Phase 2 adds tier-upgrade records without changing legacy alert rows,
  keeps scorecards and upgrade records across pruning, and documents backup
  and rollback. The report-only journal token cannot grant paper-control access.
  Tests now prove the post-restart `.env.local` token fallback and the selected
  mail-file token path, while denying the scoped token access to paper controls.
- [x] The final attention-rendering fix displays sentiment analyzer asset
  impacts and topic mention counts separately from the display-only attention
  score. Macro impacts map to explicit macro context, and corroboration counts
  independent registered sources while grouping mirrored SENS feeds. The 25
  focused attention, report and weekly tests pass.
- [x] Candidate validation on `1e8c65e7986530e80a5d7d51cea6e9f24a749a34`:
  the repository safe runner passed 2,345 tests with five skips in each of
  three consecutive runs; all 54 protected-artifact checks passed after each
  run; the nested daily-report suite passed 86 tests.
- [x] A fresh no-send preview of the 1 December session was built from the
  latest code against the current local dashboard at 13:47 SAST on 2 December.
  Snapshot SHA-256 is
  `c5cd8232df04be376ed34f13740627fcf3f1cbe9d2777fbfc67ffa800a3693b3`;
  snapshot and rendered-file hashes validate, text and HTML are valid UTF-8,
  sentiment and attention appear in separate columns, and no SMTP password or
  journal token or account-id field appears in the artifacts. No delivery
  marker was created.
- [x] The selected E: mail file is the user-supplied history copy dated
  28 November 2026 09:15:06 UTC. All six expected mail settings are populated.
  Only key names and presence were inspected; the file was not modified.
- [x] Rechecked after the owner reboot at 15:38 SAST. The Desktop
  `Start JSE Dashboard.lnk` targets `scripts/start_local_postgres.ps1`;
  that sources `load_local_env.ps1`, loads operational `.env.local`, and
  invokes `app.py` only. It does not start PostgreSQL. `.env.local` has one
  literal scheduling flag set to 1; the six SMTP settings remain in the
  selected E: file. The current port 5000 server responds HTTP 200 but its
  status endpoint reports `schedule_controls_enabled=false`, so it is not
  accepted as the post-promotion server. A second launch failed on that
  already-occupied port. After promotion, replace only the verified dashboard
  process tree and check that the fresh server inherited `.env.local` before
  sending. This records the pre-release state, resolved by the live checkpoint.

## Release actions — 2 December 2026

- [x] After 17:00 SAST, made and verified fresh PostgreSQL and monitor-store
  backups; preserve and verify both local environment files before adding a
  separate report-only journal token to `.env.local` with the byte-verified
  helper. Verify exactly one literal `JSE_REPORT_SCHEDULING_ENABLED=1` entry
  in `.env.local`, which the Desktop shortcut loads. If it is missing or not
  enabled, run the schedule helper against `.env.local` with a separate
  verified backup. Do not rely on an `.env`-only setting for this launcher.
  The journal API reads the scoped token directly from `.env.local` after
  restart. Never alter the E: mail file. The monitor had no running worker or
  valid lease at preflight, so no pause was required.
- [x] Tagged the pre-release master and fast-forwarded operational master to
  the exact tested candidate. With the morning report task idle, stopped only
  the verified dashboard process tree owning port 5000; confirmed port 5000
  was free and the PostgreSQL 5433 listener was unchanged. Started once with
  `scripts/start_local_postgres.ps1`, the target of the Desktop shortcut. This
  script only loads `.env.local` and launches `app.py`; despite its name, it
  does not start PostgreSQL. Do not use `scripts/run_local_pc.py dashboard`,
  which calls `start_database()` for a separate isolated cluster. Require
  HTTP 200, `schedule_controls_enabled=true`, and the Ready 08:00 task before
  the test send.
- [x] Verified the read-only System page and sent one labelled
  post-promotion test through its same-origin endpoint; confirmed the scoped
  journal read and paper-control denial; restored the
  monitor's existing 5-minute profile, 300-second interval, desktop alerts
  on and autostart off; verified one worker tree, valid lease and the 08:00
  task. The test send was accepted, hashes validated and no production marker
  changed; do not repeat the test.
- [x] Verified `origin/master` still at the base before pushing the accepted
  candidate. Pushed `40c3dc2ec2572f079cc1d8b6e69d11ce1c52a966` to `master`
  without force. The previous code remains available at the rollback tag;
  never restore an old monitor database over newer events.

## Data and acceptance limitations

The active five-minute ViewPoint collector still reports `START_OST_SETUP`;
the email release does not start a second OST login or alter the signed-in
session. The owner opened the grey Portfolio button in the existing ViewPoint
session and selected the owner-designated futures portfolio for a read-only
observation. That manual portfolio view does not yet provide an automated
five-minute cash and open-position capture to the dashboard. The live journal
has been verified read-only but returned zero trade rows; its report-only
token is stored in operational `.env.local`, and the selected E: mail file
remains unchanged. The Portfolio page currently reads the paper ledger while
`/api/portfolio` is an in-memory CSV import; neither is a ViewPoint account
feed. The email accepts a typed, allow-listed `PortfolioStatus` object and
renders the balance and open-position panel when that verified backend object
is supplied. No real market-hour tier upgrade, itemized
trade costs or production Monday briefing has been observed. The report labels
missing data instead of treating it as zero or a pass. A live report run and
the labelled System-test SMTP acceptance are distinct from inbox receipt.
These limitations
do not change the test evidence above.

Operational mail task: `JSE Dash Morning Report`. In Task Scheduler, disable
that task to stop future sends; the System schedule controls are enabled in
the verified post-release process. Keep the M3/M4 OST notes and broker
sessions separate from this email feature.

## Historical development notes — 30 November 2026 (superseded by this status)

### Historical continuation checkpoint — 30 November 2026


The development report has separate local, read-only monitor, retained quote
and intraday snapshot endpoints. They use SQLite read-only connections and do
not create missing stores. Fifty focused report tests pass, including checks
that reading fixture databases leaves their bytes unchanged. Live master does
not yet have these endpoints, so those sources remain unavailable there until
promotion. Other dashboard GET endpoints need an end-to-end side-effect audit,
including whether lazy construction of RadarService initializes its database.

The report now checks radar readiness before using radar GETs, including during
freshness retries. The old dashboard freshness GET constructs SQLite stores,
and the ordinary news GET can launch a scan and persistence, so the report
does not call either. It reads the existing news cache via a new local endpoint
and derives a partial freshness view from sources it has already read, with
broader coverage explicitly marked unavailable. Repository-backed reads are currently
permitted only for the existing PostgreSQL configuration; SQLite repository
construction can initialize schema and is therefore treated as unavailable.
These development endpoints are not present on operational master yet.
Journal discovery now uses a local authenticated retained-journal endpoint,
without the connected-account route that can refresh IG and currency data. The
endpoint limits its scan, reports truncation as partial, and omits account and
broker references. A real journal fixture confirmed notes survive and database
bytes do not change; the user's actual journal remains unverified until the
optional access token is supplied and the feature is deployed.
The report now preserves the analyzer's topic sentiment and mention counts,
labels thin and keyword-fallback results, and reads source authority without
seeding the registry. BASIC alert details are expandable in HTML; FULL and
STRONG precede BASIC. Re-run the full release suite on the new revision before
requesting promotion; the prior `e379235` approval proposal was withdrawn.

Recheck the spec sections, test the finished System UI, and run the required
three full suites and protected checks on the unchanged candidate. Verify inbox
delivery and the scheduled path after the authorized operational gates. Phase 2
remains dependent on Phase 1 going live.

## Development checkpoint — 30 November 2026

An isolated dashboard instance showed the System-tab report controls, recognized
the E: file, and generated a preview; the temporary server was stopped. The
preview included MTN's stale 11 November quote and flagged unavailable freshness
and keyword news analysis. It does not establish a live deployment or email
acceptance. The user-supplied SMTP configuration sent one labelled connection
test which the server accepted; a later labelled full report test was also
accepted. Inbox arrival has not been observed.

The development code now includes a task-installer script, a scheduled runner,
same-session capture freshness checks, an optional authenticated demo-journal
read, the existing dashboard calculator for eligible reference plans, and
issuer-news reads. No scheduled task was registered. The source receipt exposed
by the watch API is a particular refresh receipt and may not represent the
07:30 whole-universe capture. A new read-only development endpoint checks the
actual whole-universe refresh receipt and its capture-file hashes, symbols and
last sessions. Against today's operational files it verified 64 captures;
GPL, GFI, DTC, IMPJ and MTN each ended 27 November, matching the radar. The
running operational dashboard does not yet serve that new endpoint, so the
scheduled end-to-end comparison remains unverified. The supplied E: configuration
contains no journal token; the optional `JSE_REPORT_JOURNAL_TOKEN` must match
the already-configured dashboard portfolio access token before journal reads
can be verified. Do not place that token in Git or logs. Current mail controls
remain labelled development preview. System-tab schedule controls are locked
unless the post-gate process explicitly enables `JSE_REPORT_SCHEDULING_ENABLED=1`;
no task has been registered. The Monday digest, health, news windows,
running tallies, scheduler integration, delivery idempotence and Phase 2 still
need full acceptance against the supplied spec.

The first full offline suite run completed with 2,345 tests and five skips,
and one protected-artifact check passed 54/54. Report code continued changing
during that run, so it is a diagnostic result only, not one of the three final
unchanged-revision release runs. The labelled full test email used an earlier
development preview; it did not activate scheduling or prove inbox receipt.
