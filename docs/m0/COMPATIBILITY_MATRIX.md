# Compatibility and open gates

Version 0.2, 29 November 2026.

| Area | Observed | Gate |
| --- | --- | --- |
| Operational checkout | `master` at `3127ba9`, clean tracked status | Research/follow-up acceptance unresolved |
| Running dashboard | Port 5000 from same checkout through junction | No restart in M0 |
| Database | `.env.local` identifies PostgreSQL `localhost/trading`; the established launcher environment names `127.0.0.1:55432/trading_local_20261015`; live health says PostgreSQL available | Verify exact PID DSN and current-dump restore before an operational change |
| Development | Owner-approved `development` worktree from `3127ba9`; separate venv, port 5001 and local SQLite; workers disabled; outside write denied | The isolated dashboard has no retained research data; keep operational access out of development |
| Offline tests | Three consecutive clean suites of 2,329 with five skips each; runner and stale fixture repaired in development | Historical operational failures remain on master; do not promote without required cold live smoke |
| Browser | Edge 158 and Playwright 1.56.0 fixture and development dashboard verified | Development research endpoints return 503 without retained data; broker login not verified |
| Codex | CLI 0.171.0-alpha.13.2, ChatGPT login, real fixture invocation | Model switching and billing changes need explicit approval |
| Project B | Chart candidates reviewed at source level | Data entitlement and broker units unknown |
| Project A | GO pack seed available | Full approved source and four workspace names missing |
