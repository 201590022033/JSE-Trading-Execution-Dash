# Current M0 checkpoint

Version 0.2, 29 November 2026.

M0 remains active. Its ledger and acceptance report are in the separate Codex
task workspace for 29 November 2026. The owner approved `3127ba9` as the
development base. Three consecutive full offline suites passed in the
`development` worktree after runner and stale fixture repair: 2,329 tests per
run, five skips per run. Protected checks passed 54/54 on operational master.
The development dashboard loaded on port 5001 using its own SQLite database;
the operational dashboard stayed on port 5000. The operational follow-up gate
and cold live smoke remain unresolved, so no promotion is recorded. The
controller is a synthetic preparation proof. Stop before M1.
