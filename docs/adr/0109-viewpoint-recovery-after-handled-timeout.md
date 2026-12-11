# ADR 0109 - bounded ViewPoint recovery after handled timeouts

**Status:** Accepted for Project B under the 11 December 2026 owner GO.

## Context

The 11 December operational recovery verified the existing ViewPoint panel and
captured a native 30-minute ALSI receipt. The serialized ALMI request then
failed at security selection three times within the existing per-slot cap.
Separately, a controlled maintenance release exited with code 0 from the
verified `serve` stage, but the lifecycle retained a `TimeoutError` from an
earlier handled worksheet-restore attempt. That stale field prevented the
matching maintenance request from completing its supervisor handshake.

The matching request was subsequently relaunched through the supervisor. Its
new process timed out before the ViewPoint navigation committed; the panel was
not verified, no dedicated-profile owner or heartbeat remained, and the
maintenance launch was recorded as failed. No credentials were entered and no
additional start was issued.

## Decision

- On every successful transition to `PANEL_VERIFIED`, clear a previously
  handled restore error before recording the lifecycle and entering `serve`.
- For a lifecycle already written by an earlier version, accept a retained
  `TimeoutError` only when the same maintenance request and collector PID
  match, the collector exited with code 0 and a clean stop reason, the stage
  begins with `serve`, and authentication was verified at startup. Other
  error types remain rejected. Pending-request, process-identity, profile,
  daily maintenance and automatic-start limits remain in force.
- Navigate to ViewPoint using the browser's `commit` milestone. If navigation
  times out, continue only when the page has reached the exact ViewPoint host;
  a closed page or another host remains a failed, unverified start.
- For futures only, wait for one unique exact search result and allow one
  repeat click only while that exact result is still visible and the search
  dialog remains open. The exact selected chart and exact table symbol remain
  mandatory before export. Equity selection behavior remains unchanged.

## Consequences

The maintenance correction can finish the same matching release after a
recoverable setup timeout without incrementing automatic starts or consuming a
second maintenance allowance. A navigation that does not reach ViewPoint still
fails closed. The selector correction adds one bounded retry and cannot export
until the requested symbol is verified in both chart and table. These changes
do not establish current feed status, provider delay, native ALMI freshness,
portfolio verification, M3/M4 acceptance, or overall M6 acceptance.

The 11 December code and runtime evidence are recorded in the
[collector restart and selector result](../m6/PROJECT_B_COLLECTOR_RESTART_AND_SELECTOR_RECOVERY_RESULT_2026-12-11.md).
