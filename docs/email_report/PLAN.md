# Daily email report — implementation plan

Owner request, 30 November 2026: build the supplied morning-report spec into
the System tab in the isolated development checkout. The actual data source
and account-specific OST instrument summaries remain relevant for Project B;
this reporting work does not replace that source review. Do not modify the
running dashboard, collector, broker session, research definitions or live
monitor to deploy this work without the gates below.

## Work and evidence

- [x] Read the supplied spec and accompanying conversation; identify current
  endpoints and the user's separate E: configuration file without copying it.
- [x] Build SMTP transport with TLS, safe diagnostics and retries. A labelled
  connection test and an assembled development report test were accepted by
  the Gmail SMTP server on 30 November 2026. Inbox receipt remains
  owner-verifiable; a test report is never a delivered production baseline.
- [x] Start report-side tiering and sequential-bar outcome evaluation; missing
  or disputed bars are not scored. Add focused fixture tests.
- [x] Start configurable display-only headline attention and preserve the
  provider's sentiment score separately. Missing score components renormalize.
- [ ] Complete read-only ingestion and truthful rendering of every specified
  report section, including quote freshness, evidence, trades, SENS, news,
  health, alert tallies, previous-report changes and Monday digest. Preserve
  timestamps, unknowns and endpoint limits; never include account identifiers.
- [ ] Complete hashed, persistent scorecard and daily/weekly snapshots, with
  exact input bars, delivery status, idempotence and failure handling.
- [ ] Finish delivery CLI, missed-run behavior, exchange holidays, retry at
  08:10/08:20 on stale daily data, unreachable dashboard and SMTP failure
  notification; installable 08:00 task and disable instructions.
- [ ] Implement System-tab preview, configuration status and explicit test
  controls, with local same-origin protection and no secrets displayed.
- [ ] Phase 2: verified monitor backup and rollback, additive tier-upgrade
  events, optional notification threshold, retention and focused tests.
  Phase 2 is owner-approved but the supplied spec places it after Phase 1 is
  live and behind its own branch and deployment gate.
- [ ] Run the spec's offline fixtures and required full/protected suites;
  complete actual UI and local send verification. Record gaps and operating
  instructions. The specification requires separate promotion gates, backup,
  a tag, three consecutive clean suites and 54 protected checks, an outside
  market-hours restart, a live smoke and push. M0 also requires explicit
  promotion approval. These are separate from development implementation.

## Current evidence and known integration gaps

Current development branch base: `4c68f9b`. Local health, watches, swing,
monitor, calendar and news endpoints responded on 30 November. The freshness
endpoint timed out in the first bounded check. Monitor returns its latest 100
events; the report must not claim a complete history beyond that limit. The
manual demo journal is behind the existing portfolio access key and its API
requires a per-account key. The supplied email config does not contain the
portfolio token; preserve this control and report the gap until an authorized
read path is supplied. The current trade-plan calculator is POST-only, whereas
the spec calls for dashboard GETs; do not silently calculate different figures.
The data freshness check and after-hours scheduling remain to be built and
verified. The shared research calendar covers 2026 only. Following the owner's
30 November instruction to use credible secondary calendars, the report has
its own 2027 weekday-closure list, corroborated against the government public
holiday calendar and independent JSE listings at https://freshtim.es/markets/jse/
and https://exchanges.com/stocks/johannesburg-stock-exchange. It does not change
the shared research calendar or claim direct access to the JSE notice. Unknown
years still show a Windows warning. The shared radar may separately flag its
2027 research dates as unavailable until its own calendar is updated.

The first preview is an incomplete development artifact under ignored
`runtime/daily-report/`; it is not a sent report or a previous-report baseline.
The builder currently displays explicit no-data states for incomplete sections.
No scheduled task or production service was changed.

## Continuation checkpoint — 30 November 2026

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
