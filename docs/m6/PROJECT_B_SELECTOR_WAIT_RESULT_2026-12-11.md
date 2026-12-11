# Project B futures selector wait follow-up - 11 December 2026

## Natural-slot observation

The 09:10 SAST futures cycle began its ALSI request at 09:10:48 and finished
at 09:11:09 with `REQUEST_UNAVAILABLE`. The sanitized failure stage was
`verify selected security`; the prior chart-identity wait was 15 seconds.
No ALSI CSV was downloaded.

The serialized cycle then captured `ALSIMN-DEC26.EDM` (ALMI) from a native
30-minute chart. The download event was observed at 09:16:41.878 and the
receipt was ingested at 09:16:42.009 SAST. Its SHA-256 is
`be9536b7fdf65affdb685d19cf74f8978073abef848229fd08efa31be2f4fcd7`;
the stored raw bytes hash to that value and total 1,113 bytes. The receipt has
12 source rows, 10 eligible rows, and one newly completed bar ending at
09:00 SAST. The 09:00-09:30 interval was incomplete at acquisition.

The provider publication clock is unavailable. The retained row is labelled
historical, publication delay is `UNVERIFIED`, live-versus-delayed status is
unknown, and `execution_ready` is false. A read-only SQLite check confirmed
the capture and normalized rows. `/api/project-b/replay` returned HTTP 200
with the native 30-minute source marked stale; `/project-b` returned HTTP
200. The rendered chart was not visually inspected.

## Development change

The implementation branch starts at the reviewed `origin/master` commit
`d61d0c1`; the previous 30-minute documentation branch remains intact. The
futures selected-security visibility wait is now 30 seconds instead of 15.
The exact search result and later exact table symbol remain required before a
CSV can be downloaded. The equity path retains its existing 15-second wait.

## Verification and boundary

- Focused collector / Project B suite: **162 passed**.
- Full offline suite: **2,574 passed, 5 skipped**.
- `git diff --check`: passed before this documentation update; rerun after it.
- No code was promoted. No operational dashboard, collector, database,
  browser profile, or broker session was restarted or changed.
- Overall M6 remains open; this wait adjustment has no operational-runtime
  verification yet.

## Next step

Review the bounded wait candidate and, after any controlled release, inspect
one naturally scheduled ALSI request through raw provenance, storage, API,
and chart. Do not request another login, manual capture, or duplicate session.
