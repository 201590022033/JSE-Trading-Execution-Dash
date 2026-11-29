# Compatibility and open gates

Version 0.4, 29 November 2026.

| Area | Observed | Gate |
| --- | --- | --- |
| Operational checkout | `master` at `3127ba9`, clean tracked status | Research/follow-up acceptance unresolved |
| Running dashboard | After owner PC reboot at 22:31 SAST, port 5000 restarted from the operational checkout in `RESEARCH` mode; read-only Edge cold smoke passed | Preserve the owner's running service and profile |
| Database | The post-reboot startup task uses `run_local_pc.py` and its private environment file, selecting `127.0.0.1:55432/trading_local_20261015`. Read-only connection verified the target. The 02:00 dump from that environment passed a fresh isolated restore. `.env.local` instead identifies the earlier `SHADOW` launcher target `localhost:5433/trading`. | Keep identities separate; never infer the active database from `.env.local` alone |
| Development | Owner-approved `development` worktree from `3127ba9`; separate venv, port 5001 and local SQLite; workers disabled; outside write denied | The isolated dashboard has no retained research data; keep operational access out of development |
| Offline tests | Three full suites of 2,329 with five skips each; three mocked loopback cases passed separately. The saved-result selector also passed its Edge fixture | Historical full-suite failures remain on master; offline harness repairs are development-only |
| Protected research | Satrix daily close, scheduled SENS recovery and the historical 17:15 reload are evidenced. Archived morning news receipts show preparation | The unidentified historical manual sign-off and missing intraday import evidence remain holds on operational baseline promotion |
| Browser | Edge 158 and Playwright 1.56.0 fixture and development dashboard verified | Development research endpoints return 503 without retained data; broker login not verified |
| Codex | CLI 0.171.0-alpha.13.2, ChatGPT login, real fixture invocation | Model switching and billing changes need explicit approval |
| Project B | Chart candidates reviewed at source level | Data entitlement and broker units unknown |
| Project A | GO pack seed available | Full approved source and four workspace names missing |
