# Copilot transcript recovery index — 10 December 2026

## Source and treatment

The attachment requested as `Pasted text(20261210-094303).txt` was available
as `Pasted text.txt` in the conversation attachments. It contains 31,227 lines
and 2,106,844 bytes; the final collector recovery result and handoff are present
at lines 31,217–31,227. The owner's estimate was approximately 31,945 lines.
This index records the completed work and decision changes without copying the
transcript into repository history. Transcript claims were compared with the
current Git trees, current acceptance documents, and the post-restart runtime.

The transcript is historical evidence. The 5 December owner directive in
[GitHub Issue #1](https://github.com/201590022033/JSE-Trading-Execution-Dash/issues/1)
and the 10 December owner GO govern this takeover where earlier gates conflict.

## Chronological evidence bands

| Transcript lines | Work and evidence | Current disposition |
|---|---|---|
| 1–2,151 | Earlier Project B and PB01 implementation, synthetic checks, and a previous Computer Use refusal at line 714. | Synthetic implementation is retained. The old UI refusal and old request for a separate approval are superseded by the current GO. No native account values are inferred. |
| 2,152–7,884 | Project B foundation, retained-data plumbing, source-clock controls, and M4 replay work. | Code and historical evidence were checked against the recovery checkpoint and current repository. M3 formal foundation acceptance and M4 empirical acceptance remain open. |
| 7,885–10,420 | Frozen hypothesis comparison, M5 manual position handling, and PB01 reconciliation. Completion markers include lines 7,885, 8,680, 9,524, and 10,408. | Manual workflow and synthetic browser evidence are retained; native PB01 and current contract/account inputs remain unavailable. |
| 10,421–17,641 | Continued M4/M5 and native data-path work; repeated handoffs distinguished retained history from live collection. | Retained native ALSI/ALMI evidence stays accepted for implementation. No historical source is labelled live. |
| 17,642–22,205 | Collector ownership, branch preparation, database identity and operational launcher investigation. | Later code and live runtime supersede earlier branch snapshots. The operational checkout remains the release target. |
| 22,206–27,329 | M6 activation records and the 7:30/7:50/7:58/8:00 schedule plan. Completion markers include lines 22,206, 24,154, 24,831, 24,955, 25,666, and 26,802. | The schedules were inspected after the restart. The 7:30 task returned `2` because retained OST data was expired; no upload or email send occurred. |
| 27,330–31,227 | Scheduled receipts, failed collector startup, and one-time legacy maintenance recovery. Completion markers include lines 27,330, 28,425, 29,405, and 31,217. | The final handoff reports that a tested maintenance bootstrap existed but operational activation/native verification were incomplete. Current source and process checks confirm those limits; reviewed recovery code is now being activated under the 10 December GO. |

## Owner requirements recovered

- No repeated owner login, manual CSV, recapture, screenshot, or historical
  acceptance exercise for retained ALSI/ALMI evidence.
- Normal broker authentication and the one serialized collector/profile remain
  intact. Authentication is never automated or bypassed.
- Keep daily data provenance, source time, acquisition time, and freshness
  explicit. Do not promote retained history to live status.
- Preserve operational and historical database identities and histories.
  Operational writes stay on port 5433; historical research reads use port
  55432 with transaction read-only enforced.
- Keep broker actions manual-only; do not submit, amend, or cancel orders.
- Keep the existing 08:00 report schedule and email content available, and use
  no-send previews for verification.

## Completed implementation and verification reported in the transcript

- PB01 shared snapshot contract and dashboard/report integration were
  implemented and synthetically exercised. Native worksheet retrieval,
  validated snapshot, and native portfolio reading were still pending.
- M4 replay, frozen comparisons, revision-aware history, and M5 manual
  reconciliation/position-management paths were implemented. Their synthetic
  evidence does not establish profitable strategies or live broker execution.
- The local research projection uses the separate retained 55432 database and
  reports historical-only freshness. The 7:30 task is a local producer; its
  action has no `--upload` switch.
- A dashboard restart controller, a narrow retained-research reader, a
  collector maintenance bootstrap, and a one-shot failed-collector recovery
  path were built on isolated branches. Current master already contains the
  previously reviewed collector maintenance and restart payload; this takeover
  adds supervisor diagnostics, browser-close records, and the dashboard
  recovery request.
- Earlier full offline results were recorded around 2,483 tests with five
  skips and 54 protected-artifact checks. The final takeover suite is recorded
  in the [takeover report](CODEX_TAKEOVER_AND_INTEGRATION_REPORT_2026-12-10.md).

## Commits, deployment attempts, and unresolved runtime defects

- The transcript's last recovery report records recovery branch
  `project-b-m6-targeted-recovery-20261209` at `12cee09` and selective release
  branch `project-b-m6-collector-release-20261210` at `bd3dd34`. The latter is
  documentation-only relative to current master; the collector payload is
  already present in current master.
- The operational dashboard reached its reported revision, but its daily
  research source remained stale. A supervisor task result of `0` did not mean
  that the collector had started: the persisted state was
  `DAILY_ATTEMPT_LIMIT` after two automatic launches.
- The collector exited at `OST launch` with `TargetClosedError`. That error
  alone did not establish an expired login. Earlier runs did not record page or
  context close events, so the actor that closed Edge was not established.
- The legacy collector could not consume the new maintenance marker. Historical
  handoffs required a graceful exit from its own console. The current
  takeover instead uses a gated one-shot failed-process recovery request and
  preserves the original owner/profile checks.
- The final transcript handoff did not establish native ALSI/ALMI, equity, or
  PB01 data freshness, a successful post-restart authenticated session, or M6
  acceptance. Those remain separate acceptance conditions.

## Decisions corrected during this takeover

- Reconciled the two visible PowerShell launches with the supervisor's
  `CREATE_NEW_CONSOLE` child launch and the two recorded automatic attempts.
  The candidate hides that already-redirected setup helper and reports blocked
  supervisor results as non-zero task results.
- Found that the OST navigation waited for `DOMContentLoaded` before the
  existing 30-minute owner window. A navigation timeout could therefore close
  a valid login page. The candidate now waits for commit, preserves a valid
  broker page after a navigation timeout, records authentication required or
  pending, and retains the bounded owner window.
- Kept the exact `TargetClosedError` actor unresolved until sanitized page,
  crash, and context events are observed in a later recovery run.
- Excluded a stale `start_dashboard.ps1` change that removed the operational
  database and duplicate-listener checks, and excluded a partial-store change
  that removed fail-closed regression tests. Only the safe research-handoff
  tests and stricter browser timeout classification were selected.
- Kept the 7:30 stale-export result as a freshness failure. The available
  incoming files and primary OST dataset are dated 30 October; uploading or
  relabelling them would conceal the missing current source.

## Unavailable content

The named continuation document was absent from the current master tree. It was
located in the preserved `email-report-phase2` branch and read there. Its
older separate-permission and login instructions are superseded by Issue #1;
the current GO authorizes this takeover's operational promotion. No transcript
content required for this report was missing.
