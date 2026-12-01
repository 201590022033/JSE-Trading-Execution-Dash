> Current 1 December continuation: see [CURRENT_CONTINUATION.md](CURRENT_CONTINUATION.md). The 30 November checkpoint below is historical.

# Project B and email report context cache

Last reconciled 30 November 2026. Read this and `PLAN.md` before repeating
discovery. Validate current state, timestamps and branch before acting; these
are checkpoints, not claims that historical runtime state is still current.

## Email report

- The owner's supplied `MORNING_REPORT_SPEC (1).md` and accompanying pasted
  conversation define the requested feature: 08:00 SAST research email,
  System-tab controls, user trades, Top 5, alerts and outcomes, SENS/news,
  health, a Monday digest and a separately gated Phase 2 tier-upgrade lane.
  Their precise acceptance requirements are not replaced by this summary.
- Development happens in `JSE-Trading-Execution-Dash-dev` on `development`.
  The System-tab preview and report module are under active development. See
  `docs/email_report/PLAN.md`, `application/daily_report/`, and
  `scripts/send_morning_report.py` for actual current status and remaining work.
- The owner provided a local E: FileHistory environment file. Development
  `runtime/daily-report/settings.json` holds its path; the file holds Gmail
  settings. Credentials are never copied to Git, logs or report output. A
  labelled setup email and a labelled full development test report were
  accepted by SMTP on 30 November; inbox receipt is not independently
  confirmed. The current file has no optional portfolio
  journal token. Do not assume empty journal results mean no trades.
- `JSE Dash Morning Report` was not registered as of this checkpoint. No
  operational promotion or restart was performed. The supplied spec gates the
  separately approved Phase 2 until Phase 1 is live and separately gated.
- The owner approved using credible secondary calendars instead of waiting for
  an official release. The report's separate 2027 calendar uses corroborated
  government and JSE market listings; the shared radar still has its own 2026
  calendar. The latest integration exercise used SQLite backup copies and
  retained captures in a temporary isolated dashboard: five current cards,
  monitor available, capture/radar fresh. The fixture did not exercise live
  news, journal or calendar. The integration log and report are ignored runtime
  artifacts under `runtime/daily-report/integration-evidence/`.
- A 30 November release proposal for `e379235` was withdrawn before promotion:
  the final spec review found topic sentiment and source-authority work missing.
  Any new candidate needs fresh tests and a new explicit release approval.
- On 1 December Windows PowerShell 5's default restricted execution policy
  prevented the task-installer script from running. The System control now
  prefers an existing PowerShell 7 runtime, without changing execution policy.
  A mocked Task Scheduler fixture checked installation settings, duplicate
  refusal, owned removal and protection of unrelated tasks. It did not register
  or remove an actual Windows task. This supersedes the `2c76e79` proposal.
- The report now builds a partial freshness summary from the radar, capture,
  monitor and cached-news values already read for the report. It does not call
  the existing dashboard freshness route that initializes stores, and labels
  its narrower coverage explicitly. A copied-data integration on 1 December
  produced five radar clocks, monitor status and the expected missing current
  capture before the morning refresh. This supersedes the `1c7fd82` proposal.

## OST and ViewPoint

- Use the existing signed-in broker session if present and protect the existing
  ViewPoint collector/tab. Do not open a duplicate login, place orders, alter
  account settings, or assume an account application is active. The owner
  expected futures activation to be checked on 1 December.
- OST menu **Instruments → Index Futures → Price History → Save To Excel**
  supplied separate ALMI and ALSI December 2026 daily tables on 30 November.
  The original files, hashes, date coverage and limitations are recorded in
  `docs/m3/M3_EXECUTION.md` under “OST history discovery”. They are real
  broker exports; they do not themselves establish intraday data or automated
  reuse rights. The final 30 November row was captured during market hours.
- Broker account costs must be checked in OST's **My Account → Cash → Cost
  Structure** and the instrument-specific summaries. The owner authorized
  R12.50 excluding VAT as provisional, with a separate 2 December 09:00 SAST
  reminder to verify the account page. Do not treat JSE fees as a substitute
  for broker tariffs or claim complete round-trip costs.
- Today's 07:30 ShareData receipt and 64 capture files were checked read-only;
  the current Top 5 capture sessions and radar sessions matched 27 November.
  The new read-only capture endpoint is development-only until promotion.
  The missing approved M3 criteria, current account activation, contract
  tick/roll terms and intraday feed rights still need their own evidence.

## Safety and release

Preserve operational `master`, its dashboard and collector processes, retained
ViewPoint data and protected research definitions. Broker actions stay manual.
The original M0 pack and morning-report spec require their operational promotion,
backup, restart and acceptance gates. A clean development test is not a live
deployment or proof that emails arrive automatically.
