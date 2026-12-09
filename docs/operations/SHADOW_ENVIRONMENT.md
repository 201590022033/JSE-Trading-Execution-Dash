# Shadow runtime environment

## Current context — 5 October 2026

The original module/design contract below is retained. Its delivered/planned labels describe that scope/checkpoint; use the current snapshot for later integration and deployment state.

Railway now hosts durable shared paper/research state and a bounded 08:00 SAST scheduled worker. Local daily collection is at 07:30 SAST. Earlier non-deployment statements are checkpoint-specific; new research records reuse the append-only ledger without a broad strategy migration. See [current project state](../CURRENT_STATE.md) and [document index](../DOCUMENTATION_INDEX.md).

Current deployment observations: LOCAL_UPLOAD daily source, SWING_RESEARCH_ENABLED=1, ALPHA_VANTAGE_ENABLED=0, bounded worker at 06:00 UTC. These non-secret values describe the accepted checkpoint; this documentation task does not change hosted variables or run migrations.

---

| Setting | Use |
| --- | --- |
| DATABASE_URL | Shared PostgreSQL repository when using a PostgreSQL URL. Never logged. |
| SQLITE_DB_PATH | Shared local SQLite file; default `market_intelligence.db`. |
| APP_MODE | Deployment/read-only health classification; no trading enablement. |
| PORT | Web port only. |
| COMMIT_SHA | Worker release metadata. |
| WORKER_ID | Stable worker identity; not a broker credential. |
| PYTHON_DOTENV_DISABLED | `1`, `true`, or `yes` disables repository dotenv loading globally. |

`project_environment()` preserves explicit mapping/process precedence over the
repository-root `.env`. A process-wide dotenv opt-out cannot be bypassed by
passing a mapping which omits the flag or sets it to false. File-loading tests
must explicitly clear the process opt-out while mocking the file loader; they
must never read real secrets. The canonical regression runner sets the opt-out.
Broker authentication protocol and endpoint logic are unchanged.

For loopback `/health` requests, runtime diagnostics include the checkout name
and path fingerprint, configured commit when present, listener configuration,
sanitized database host/port/name, and the collector lifecycle/authentication
labels plus heartbeat-file time. Credentials, URL options, process IDs and
collector error text are omitted; non-loopback health responses retain the
existing public shape. These fields describe configuration and retained
collector state, not successful native collection.

The isolated `run_local_pc.py dashboard` and `cycle` launch paths verify that
the configured database matches the private local-cluster identity and that
its runtime directory resolves inside the same checkout. Dashboard startup
also performs a read-only connection identity check and requires a loopback
listener. This validation is scoped to the isolated local launcher; it does
not add a global application-mode gate or change the separate `.env.local`
operational launcher.

Web/worker persistence reads process configuration; it does not load `.env`
implicitly. Runtime reliability uses the same repository. The old standalone
research `reliability.db` is left untouched, not automatically migrated. Network
MI provider/text-loader dependencies must be explicitly approved and supplied by
the host; absent dependencies fail jobs closed. No provider or IG settings are
invented or reconstructed. No connection URL, token or arbitrary job checkpoint
is exposed by readiness/LearningStatus responses.
