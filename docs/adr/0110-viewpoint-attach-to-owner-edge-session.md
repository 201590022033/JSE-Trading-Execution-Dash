# ADR 0110: Attach the existing ViewPoint collector to the owner's Edge session

Accepted 13 December 2026 with guarded runtime activation.

## Context

The scheduled collector launched its separate persistent Edge profile while
the owner had OST open in another Edge profile. That collector showed the OST
authentication form and timed out without reaching the ViewPoint worksheet.
The owner reports that the extra sign-in context interfered with the active
OST/ViewPoint session. The exact broker-side cause is not proven, but the
overlapping browser contexts are real and must be prevented.

The existing collector and Playwright flow remain the system of record for
equity, ALSI, ALMI, and portfolio work. Edge can expose its already-open
default user-data session through `edge://inspect` remote debugging. The
collector can discover that session from `DevToolsActivePort` without choosing
a profile label or opening a second login.

## Decision

- Keep the existing serialized ViewPoint collector and supervisor.
- When Edge has an active debugging endpoint, attach to it. Remember this
  choice locally. Missing endpoint, ambiguous session or visible broker tabs
  without a verified connection prevent a second browser launch.
- Pin the loopback endpoint to its `DevToolsActivePort` websocket path. Verify
  the IPv4 listener's owning Windows user, Microsoft-signed Edge executable,
  user-data root, and unique browser process before attaching.
- Select one unique exact OST or ViewPoint page. Multiple broker tabs or OST
  and ViewPoint pages split across browser contexts remain ambiguous and block
  collection. Never close the attached Edge context.
- Keep `no_defaults=True` to preserve Edge settings. Read the recorded OST
  portfolio immediately through the existing page. Gate only chart exports on
  a local download check at the first CSV request. The canary marker is
  bound to the Edge version, Playwright version, user-data root, active profile
  set, websocket path, and known payload digest. A new canary attempt first
  invalidates any earlier pass marker.
- Keep authentication failures blocked across SAST days. The existing audited
  one-shot recovery remains the only retry path after authentication failure.

## Consequences

The collector can use any active profile in the current Edge Stable user-data
root with a unique broker context and an approved browser connection.
The supervisor remembers attach-only operation in the local runtime. Loss of
the endpoint blocks launch instead of falling back to a second login.

At the earlier 10:56 SAST check, Edge had no DevToolsActivePort. The owner later
enabled the endpoint and the collector attached successfully. Native download
verification is still pending and no portfolio snapshot exists. Offline tests
validate the guards and adapter logic but do not claim that native downloads or
OST values were captured.

## Rejected options

- Repeatedly launching the dedicated collector profile: it creates another
  broker authentication context and already failed to reach the worksheet.
- Attaching to an arbitrary localhost port or accepting a profile from its
  display name: that does not prove that the endpoint belongs to the owner's
  Edge session.
- Requiring a CSV export before reading portfolio labels. OST uses the account
  menu and the contents of a verified portfolio table.

## 13 December implementation follow-up

The owner enabled Edge remote debugging. The existing collector attached to
that Edge root, verified a unique broker context, and stopped before broker
navigation at the download canary. The earlier scheduled
VIEWPOINT_PANEL_NOT_VERIFIED result remains an authentication-session failure
from the separate collector profile; the later attached attempt did not reach
an authentication form or a ViewPoint selector.

The canary's original Playwright expect_download check was incompatible with
connect_over_cdp(..., no_defaults=True). In the installed Playwright 1.65.1,
no_defaults leaves acceptDownloads at Edge's internal browser default and
skips Browser.setDownloadBehavior. No Playwright Download event is emitted in
that mode. The collector now listens for Browser.downloadWillBegin and
Browser.downloadProgress through a browser CDP session on the same WebSocket.
It sets behavior=default with events enabled for the bounded capture, then
disables those notifications. Edge's native download policy and destination
remain in force. The implementation is covered offline; native download
verification has not yet passed, so the canary remains PENDING.

The supervisor retains the existing two automatic starts, cooldown and one
audited recovery per SAST day. The automatic and recovery counters are
independent. At 14:45 the supervisor used the remaining automatic start.
The collector requires the exact designated account number and label and
restores any prior selection. An isolated Edge test verified frame-specific
download attribution when two tabs requested the same filename. The dated
[operational result](../email_report/P0_OST_PROFILE_HANDOFF_RESULT_2026-12-13.md)
tracks the separate owner-session evidence.

## Connection timeout and human permission

At 14:46 SAST a 90-second connection attempt expired. Edge still showed its
permission dialog after the collector exited. Keep the same single Playwright
connection pending for up to 30 minutes and show its deadline in SAST on the
protected dashboard. Leave the Edge permission decision to the browser user.
An expired request cannot be revived by approving a stale dialog. Waiting for
Edge remains distinct from seeing the broker's sign-in form. The process lock
stays held during the wait. The service records a heartbeat only once it serves
verified requests. Neither the attempt counters nor the morning report time
change. A delayed loopback handshake in isolated Edge succeeded at 96.031 s.

The browser behavior is documented by [Playwright's noDefaults option](https://playwright.dev/docs/api/class-browsertype)
and the [Chrome DevTools Protocol download methods and events](https://chromedevtools.github.io/devtools-protocol/tot/Browser/).

## 14 December amendment to the connection deadline

The 12:21 and 12:55 permission windows both expired before the 14:12 owner
response. Use the remaining 07:50 to 17:50 SAST supervisor window for a
single Playwright request. Retain a 30-minute minimum for late or off-hours
starts. The collector records the deadline and the dashboard checks the
owner lock before displaying it. Older lifecycle records keep their original
30-minute interpretation. Existing tab replacement and authentication waits
use the same bounded duration on the original connection. Edge can end an
attempt earlier. No browser permission, cooldown, attempt limit, login
procedure or morning report schedule changes.
