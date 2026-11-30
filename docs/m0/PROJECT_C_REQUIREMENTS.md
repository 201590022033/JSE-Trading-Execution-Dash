# Project C planning seed — notifications

Version 0.1, 30 November 2026. Captured from the owner's request to add
Project C to the JSE roadmap.

Project C records two distinct notification needs:

1. **Daily email and summary calendar:** provide one daily email summarizing
   relevant alerts and a calendar-style view of the scheduled or dated items.
   The email and calendar should make event dates, source, observation time,
   freshness and incomplete or unavailable evidence clear. Delivery timing,
   recipients, calendar destination, alert selection, timezone, and calendar
   ownership need owner decisions before implementation.
2. **Trade-fulfilment notification:** once automated trading is separately
   configured and authorized, issue an immediate notification for trade
   fulfilment. Define the qualifying order/fill states, source of truth,
   partial fills, failures, duplicate suppression and delivery acknowledgement
   before implementation. Keep this event notification separate from the
   daily research summary.

## Boundaries and sequencing

- This is planning only. It does not authorize email, calendar, broker,
  automated-trading, credential, schedule or production changes.
- Automated trading is a future prerequisite for the fulfilment notification;
  this requirement does not configure or authorize it.
- Research alerts and trade status must retain source identity and timestamps.
  Missing or delayed evidence must be shown as such rather than reported as a
  successful delivery or completed trade.
- Keep Project C cross-cutting as a planning item. M2 recorded its shared
  evidence and notification boundaries; resolve exact placement against the
  existing Project B then Project A sequence before implementation. Do not
  renumber or start existing milestones here.
- Confirm delivery requirements, privacy/recipient handling, failure and retry
  behavior, deduplication, retention, and acceptance evidence before
  implementation.
