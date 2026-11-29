# M0 preparation instructions

Version 0.4, 29 November 2026.

Authority comes from the attached `JSE_M0_CODEX_GO_PACK.md`, version 1.0.
The native goal in the owner's Codex chat is the persistent master goal. The
ledger and controller evidence are retained in the separate M0 task workspace
under `Documents/Codex/2026-11-29/p/work/m0`. The controller accepts `status`,
`stop` and `go`, and has been exercised only on synthetic fixture commands.
Its deterministic commands run under the Codex `:workspace` permission profile.
It holds a Windows file lock for each GO run. The proof does not authorise a
production workload or unattended host operation.

The operational repository is
`C:\Users\Deon\Documents\GitHub\JSE-Trading-Execution-Dash`.
`trading-system-complete` is a junction to it. `master` at `3127ba9` is the
initial observed HEAD. Its port 5000 process uses that checkout. Following the
owner's PC reboot, the startup task selected the separate fresh-PC `RESEARCH`
profile and PostgreSQL database on port 55432; the earlier `SHADOW` launcher
used `.env.local` on port 5433. Do not confuse the two database identities. This
`development` worktree is based on `3127ba9` with its own Python 3.12 venv and
SQLite database under `runtime/m0-development`. The M0 smoke used port 5001,
disabled dashboard workers and live execution, and ran under the Codex
workspace sandbox. A write outside this worktree was denied. Do not use this
worktree to write to operational files or databases.

At each restart, inspect the current goal and M0 task ledger, Git status,
worktrees, running services and research gates. Resume only verified eligible
tasks. M0 does not authorise M1 or promotion to operational master.
