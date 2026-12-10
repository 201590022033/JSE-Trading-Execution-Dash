# 10 December 2026 — native collector recovery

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
