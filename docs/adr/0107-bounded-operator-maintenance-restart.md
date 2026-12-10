# ADR 0107 · Separate planned collector maintenance from automatic retries

**Status:** Accepted for the Project B collector, 10 December 2026.

## Context

The existing collector had a healthy, authenticated owner, but the scheduled
supervisor had already used its two automatic starts for the day. The
documented, owner-authorized maintenance command refused with
`DAILY_ATTEMPT_LIMIT` before touching the process. The same automatic failure
counter was gating both automatic recovery and a deliberate maintenance
restart.

## Decision

- Preserve the two automatic-start cap and cooldown. Do not reset or increment
  that counter for a planned maintenance restart.
- Give a planned restart a separate one-per-SAST-day quota, recorded with its
  request ID in supervisor state. A duplicate request or second restart is
  rejected for that day.
- Permit the planned launch only after the existing owner is verified,
  `PANEL_VERIFIED`, has a fresh heartbeat, passes collector process identity,
  and exits through the maintenance handshake. The supervisor checks for
  pending requests, retains the normal profile and authentication checks, and
  launches once through its existing setup path.
- A matching maintenance request ID is required for the launch. The launch
  timestamp prevents a later supervisor tick from starting a duplicate. A
  failed or ambiguous restart remains visible and is not retried automatically.
- Accept a clean owner exit only when its lifecycle PID matches the original
  collector PID, the verified maintenance marker and supervisor state carry
  the same request ID, the marker records `RELEASED` or a caller-side
  `RELEASE_TIMEOUT`, and the verified ViewPoint panel/stage and zero exit are
  present. This recovers a release whose caller timed out after the owner had
  already stopped without spending another daily quota slot.
- Keep failed-process recovery separate, with its existing process-absence,
  released-lock, stale-heartbeat, profile, queue and one-per-day gates.

## Consequences

A previously blocked planned maintenance transition can proceed without
weakening automatic retry limits or manufacturing a clean-exit record. If the
maintenance quota is spent, the running owner is left unchanged. If the
maintenance release, request identity or process state is uncertain, the
supervisor fails closed.

The isolated regression group verifies a healthy-owner restart when automatic
attempts are already at the cap, preservation of those automatic counts,
rejection of a second same-day maintenance restart, and suppression of a
duplicate launch while one is in progress. Follow-up tests also verify the
request-ID and process-ID match for `RELEASED` and timed-out release markers.
