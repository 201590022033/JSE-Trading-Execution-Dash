# 10 December 2026 — native collector recovery

## 10:27 SAST — navigation and maintenance corrections tested

The collector remains the single operational owner (PID 6472,
`PANEL_VERIFIED`, fresh heartbeat). Its 10:24:41 SAST automatic portfolio
attempt remains unavailable with
`VIEWPOINT_WORKSHEET_STATE_UNKNOWN`. No native account fields were read and
the candidate remains unactivated on operational `20a7390`.

The previous `fill('')` failure is addressed by focusing the accessible
Security Search control, sending `Control+A` and `Backspace`, then verifying
the field is empty. Instrument selection is followed by exact chart-symbol
confirmation; futures then select `5 Min` before table verification. When the
broker worksheet has no selected-tab accessibility state, the collector now
identifies the original worksheet from a unique visible configured chart and
restores it after the portfolio read.

Maintenance now holds a short shared admission lock while it changes the
maintenance marker or accepts a request. New equity/futures requests are
rejected while maintenance is requested; already admitted work drains before
the collector releases ownership. The existing supervisor restarts the
collector once after verifying identity, cooldown, profile and heartbeat.
There is no forced termination or automatic authentication.

**Tests:** 43 focused collector, supervisor-maintenance and synthetic browser
tests passed, including request rejection during maintenance and draining an
already admitted request. Native navigation, chart persistence, equity
continuity, PB01 values and post-restart authentication remain unverified.
The daily producer returned `OST_EXPORTS_EXPIRED`; 30 October research stays
historical and not current. No email or broker action occurred.

**Disposition:** implementation and synthetic verification complete;
operational activation and native verification pending. M6 remains open.

**Single next executable action:** apply the reviewed selective payload to
the clean operational `20a7390` baseline, run the bounded maintenance command
once, and inspect one automatic futures/portfolio cycle.

## Result

The active collector's latest supervisor state is `OWNER_RUNNING` with a fresh
heartbeat and `PANEL_VERIFIED` lifecycle. It is not a startup failure. The
latest futures request failed for `ALSI-DEC26.EDM` at `clear security search`
and for `ALSIMN-DEC26.EDM` at `verify five minute symbol`.

The futures exporter required a five-minute chart but did not set that interval
after a symbol selection. A bounded correction now selects `5 Min` for futures
when the requested five-minute chart is not visible. The collector test module
passes **19/19**. The separate search-input timeout remains unresolved because
its active DOM was not captured; no speculative selector change was made.

## Native evidence

- One 10 December `ALSIMN-DEC26.EDM` capture is present in the isolated
  futures store: five-minute interval, 13 source rows and 11 eligible rows.
- Its latest source interval ended at 08:55 SAST; acquisition was 09:09:46
  SAST. Provenance classifies it as historical, live-versus-delayed unknown,
  and not execution-ready. It is not claimed as fresh/live.
- No 10 December ALSI capture or current-day equity-cache rows were found.
  Later futures requests failed, so sustained collection, chart refresh and
  hypothesis consumption are unverified.
- PB01's 09:34:38 SAST attempt was `UNAVAILABLE` /
  `VIEWPOINT_WORKSHEET_STATE_UNKNOWN`. No native account values were read.
- The 07:30:30 daily producer returned `OST_EXPORTS_EXPIRED`; 30 October
  research remains historical, not current. The normal 08:00 email had already
  been sent; no additional email or preview was created.

## Activation boundary

The tested correction is on recovery branch
`project-b-m6-targeted-recovery-20261209`; it is not in the operational
collector. The live owner remains process 6472 with a fresh heartbeat. The
existing supervisor reports `OWNER_RUNNING` and has no stop/reload action.
No collector restart or competing session was attempted. Operational master
remains at the previously verified `20a7390` release.

**Disposition:** correction implemented and tested; deployment, current native
collection, current research and PB01 validation remain incomplete. M6 stays
open.

**Single next executable action:** after the dedicated collector releases its
owner lock without interrupting its authenticated session, selectively deploy
the tested recovery revision, start it once through the existing supervisor,
and verify one bounded futures/portfolio request cycle.
