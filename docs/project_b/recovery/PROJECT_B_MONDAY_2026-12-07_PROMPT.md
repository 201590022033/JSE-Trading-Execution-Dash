# Project B — normal-session automated observation

Owner directive: [Issue #1](https://github.com/201590022033/JSE-Trading-Execution-Dash/issues/1) accepts the retained native futures CSVs for development. Do not request another login, manual download, recapture, screenshot or historical CSV comparison. Do not treat this note as an implementation gate.

Use the existing single-owner collector and normal authenticated session when available. The isolated development implementation schedules exact `ALSI-DEC26.EDM` and `ALSIMN-DEC26.EDM` contracts, routes them to the ALMI worksheet, serializes exports with equity work, records raw download and ingestion clocks, and leaves the COLLECTOR worksheet selected after futures work. Chart IDs are session-specific; dynamic discovery is scoped to the named worksheet. The existing operational collector may run an older in-memory version until its next normal restart; do not restart it simply to repeat a completed acceptance exercise.

During normal open-market operation, observe automatic completed five-minute bars, source freshness, equity collection duration, monitor heartbeat and isolated API/chart updates. Record actual outcomes and failures. A closed market or expired session does not block independent development. Never label retained historical data as live. No broker order or Project A work is authorized.
