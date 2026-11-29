# M0 repair register

Version 0.4, 29 November 2026.

- Initial controller call placed `-a` after `codex exec`; CLI rejected it with
  exit 2 before model invocation. Option order was corrected and the unused
  Codex call allowance restored with an event entry.
- Initial SQLite fixture backup waited on its own uncommitted write, then
  timed out. The fixture now commits before the backup and the retry passed.
- The operational checkout's full offline suite initially had one stale endpoint
  fixture failure and three Git environment or local socket errors. The owner
  approved an isolated development worktree from `3127ba9`. The runner now
  clears inherited `GIT_CONFIG_*` variables and permits only loopback ephemeral
  ports bound by a test in the same process. The endpoint test patches its
  current data seam. Three consecutive full development suites passed 2,329
  tests, with five skips each. No repair was applied to operational master.
- The isolated development dashboard loaded on port 5001 and local SQLite.
  Two research endpoints returned 503 because retained data was absent. Edge
  saw no page errors. The server was stopped after the smoke check.
- A concurrent controller invocation exposed unreliable Windows `os.kill(pid,
  0)` behavior. The lock check now uses `OpenProcess` and `GetExitCodeProcess`.
  Live contention rejects the second worker and a dead-PID lock recovers. A
  subsequent review found a race when replacing a stale lock file, so the
  runner now holds a Windows file lock for its whole lifetime. Live contention,
  status and stale metadata recovery passed after that change.
- The deterministic fixture runner now invokes `codex sandbox` with the built-in
  `:workspace` permission profile. A synthetic write outside the sandbox was
  denied during a controller task.
