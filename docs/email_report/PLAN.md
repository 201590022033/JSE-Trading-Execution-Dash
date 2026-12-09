# Daily email report — implementation plan

Owner request: implement the supplied morning-report specification under the
System tab, use the existing E: mail configuration, and complete the live
release without disturbing Project B research, OST/ViewPoint sessions or
broker controls.

## PB01 shared ViewPoint portfolio — 8 December 2026

The implementation adds one private snapshot shared by the dashboard and 08:00
email, with read-only collection through the existing serialized ViewPoint
owner. It navigates to the unique Portfolio worksheet, parses labelled fields
and headed positions/orders tables, rejects ambiguous account identity,
restores the prior worksheet, persists atomically, refreshes on startup and
every five minutes, and prioritises the 08:00 report at 07:58 SAST. Missing or
invalid portfolio data remains unavailable and does not block report
preparation.

**Implementation:** complete and released locally.
**Synthetic browser verification:** complete.
**Native broker verification:** incomplete. The retained dedicated profile
reached the normal OST sign-in screen; no credentials were entered, no native
account values were read, and no snapshot was persisted.
**Operational activation:** partial. The tested candidate is on operational
`master` at `a242c24ed34e2691d238e09270cacf2ac0e763a9`, parent
`b8bb2950f5ec9eca1df325b9d5b19f56ccf2b8ca`. The 17:05 SAST backup/preflight
and local release are complete, but the PB01 collector is not authenticated or
running. No push occurred.

The dashboard health endpoint is HTTP 200; mail status reports the existing
08:00 schedule configured and enabled; the scheduled task remains Ready. A
no-send preview built successfully with the portfolio snapshot missing and
states “Portfolio snapshot unavailable. No balance or position is assumed.”
No email was sent. Links and backup evidence are in the
[PB01 result](PB01_PORTFOLIO_INTEGRATION_RESULT_2026-12-08.md).

The 07:58 refresh priority is implemented but not operationally confirmed while
the collector is stopped at authentication. Native dashboard rendering,
automatic portfolio collection, and native-data email preview remain
unverified. Do not request another login, launch a competing browser, restart
the owner without an approved idle transition, or perform broker actions.

The isolated headless Playwright/Edge acceptance covered fresh, stale,
unavailable, partial-account, confirmed-empty and uncollected-position states,
working orders/protective stops, panel selection, extraction, persistence and
worksheet restoration. Browser console, page, request and HTTP errors were
empty; test-created processes and contexts were closed. It does not establish
native ViewPoint DOM compatibility.

Released candidate validation: **2,378 passed, five skipped; 41 focused tests
passed; 54 protected checks passed**. Accepted development evidence:
**2,444 passed, five skipped; 24 focused tests passed; 54 protected checks
passed**. No unchanged suite was repeated for the operational status update.

**Next executable action:** when the existing dedicated browser profile is
already authenticated through the normal ViewPoint flow, perform one bounded
read-only collection through the single operational owner, compare fields to
the labelled broker UI, persist the first snapshot, and verify dashboard and
no-send email from that snapshot. No further login request or competing
session is needed.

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
- [ ] Candidate exact-tip full-suite repetition, protected-artifact checks and
  after-close release are pending. The operational dashboard remains on the
  current master; its port-5000 listener is healthy but still reports schedule
  controls disabled. Do not promote or restart it before the documented
  after-close gate.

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
  test on the base Phase 2 candidate was accepted by Gmail SMTP. Its inbox
  receipt was not independently checked; the latest candidate still requires
  one post-promotion test.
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
- [x] The supplied E: mail file exists and all six expected mail settings are
  populated. Its filesystem modification time was 30 November 2026 12:59 UTC;
  this check recorded only key names and presence, never values.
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
  sending.

## Release still pending

- [ ] After 17:00 SAST, make and verify fresh PostgreSQL and monitor-store
  backups; preserve and verify both local environment files before adding a
  separate report-only journal token to `.env.local` with the byte-verified
  helper. Verify exactly one literal `JSE_REPORT_SCHEDULING_ENABLED=1` entry
  in `.env.local`, which the Desktop shortcut loads. If it is missing or not
  enabled, run the schedule helper against `.env.local` with a separate
  verified backup. Do not rely on an `.env`-only setting for this launcher.
  The journal API reads the scoped token directly from `.env.local` after
  restart. Never alter the E: mail file.
- [ ] Gracefully pause the live monitor, verify its lease clears, tag the
  pre-release master and fast-forward operational master to the exact tested
  candidate. With the morning report task idle, stop only the verified
  dashboard process tree owning port 5000; confirm port 5000 is free and the
  PostgreSQL 5433 listener is unchanged. Start once with
  `scripts/start_local_postgres.ps1`, the target of the Desktop shortcut. This
  script only loads `.env.local` and launches `app.py`; despite its name, it
  does not start PostgreSQL. Do not use `scripts/run_local_pc.py dashboard`,
  which calls `start_database()` for a separate isolated cluster. Require
  HTTP 200, `schedule_controls_enabled=true`, and the Ready 08:00 task before
  the test send.
- [ ] Verify the live System tab and send one labelled post-promotion test;
  confirm the scoped journal read and paper-control denial; restore the
  monitor's existing 5-minute profile, 300-second interval, desktop alerts
  on and autostart off; verify one lease and the 08:00 task.
- [ ] Push only after clean live acceptance and if remote master is unchanged.
  Roll back to the pre-release tag on a failed live gate; never restore an old
  monitor database over newer events.

## Data and acceptance limitations

The active five-minute ViewPoint collector still reports `START_OST_SETUP`;
the email release does not start a second OST login or alter the signed-in
session. The owner opened the grey Portfolio button in the existing ViewPoint
session and selected the owner-designated futures portfolio for a read-only
observation. That manual portfolio view does not yet provide an automated
five-minute cash and open-position capture to the dashboard. The live journal
has not yet been verified with a non-empty owner record; the selected E: file
has no report-only journal token. No real market-hour tier upgrade, itemized
trade costs or production Monday briefing has been observed. The report labels
missing data instead of treating it as zero or a pass. A live report run and
the labelled System-test SMTP acceptance are distinct from inbox receipt.
These limitations
do not change the test evidence above.

Operational mail task: `JSE Dash Morning Report`. In Task Scheduler, disable
that task to stop future sends; the System schedule controls remain gated by
release configuration. Keep the M3/M4 OST notes and broker sessions separate
from this email feature.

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
