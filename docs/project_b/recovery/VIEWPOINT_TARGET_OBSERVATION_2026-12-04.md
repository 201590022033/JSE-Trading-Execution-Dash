> **Owner correction, 5 December 2026:** Any instruction below requiring separate written futures export/storage permission, a permission flag, or a permission reference is superseded by [the M3 export-gate correction](PROJECT_B_M3_EXPORT_GATE_CORRECTION_2026-12-05.md). Historical observations and original clocks remain evidence; use the corrected Monday plan for action.

# ViewPoint worksheet and chart target observation

**Recorded:** 4 December 2026, 19:17:24 SAST. This is the documentation clock, not a market-data or browser-event timestamp.  
**Method:** authorized read-only Windows accessibility inspection of the already open Edge ViewPoint window. The owner selected each worksheet after native computer input returned `GetCursorPos failed: Access is denied (0x80070005)`. No second login, chart change, download, order or broker account action occurred. The full accessibility tree was not saved because it contained unrelated private account/contact information; the relevant identifiers below are transcribed from the UI observation in this conversation.

| Worksheet label observed | Visible chart widget ID | Visible instrument | Chart interval observed | Interpretation |
| --- | --- | --- | --- | --- |
| `COLLECTOR` | `Chart_48` | `GFI.JSE` | Five-minute candle chart | Existing equity collector target; pin this chart, subject to a controlled browser-owner test. |
| `SHARES` | `Chart_46` | `IMP.JSE` | Thirty-minute candle chart with RSI | Separate analysis chart; do not redirect the five-minute collector here. |
| `ALMI` | `Chart_67` | `ALSIMN-DEC26.EDM` | Five-minute candle chart | Dedicated futures chart. Displayed code is distinct from retained `ALSI-DEC26.EDM` CSV. Exact expiry date, raw CSV semantics and current source delay remain unverified. |

`Worksheet 2` was also present as a fourth tab. The ViewPoint tab list has parent ID `worksheetTabs`; each chart container exposed its `Chart_N` ID and a scoped Table View control. The observation does not establish a stable Playwright selector for each worksheet tab, the account-specific export/storage permission, or automatic cross-process collection. The chart range visible for `ALSIMN-DEC26.EDM` ended at 17:00 SAST; at this after-hours observation it cannot establish live versus delayed delivery.

The OST page in the same Edge window showed its session-expired notice while the ViewPoint header showed Online and exposed these charts. This supports the separation between OST web-session expiry and the retained ViewPoint window; it does not prove continuous export capability. A separate read-only check at 19:20 SAST found the operational collector heartbeat updating and the collector and monitor processes present. Their running code was not restarted or changed.

The old handoff's proposed `SHARES` collector route was an assumption and is superseded. The isolated coordinator now expects `COLLECTOR` for equity and `ALMI` for futures. No runtime target manifest was created; permission and the role/ID locator still need a live Playwright validation. `ALSIMN-DEC26.EDM` is recorded as a directly observed chart symbol, **not** enabled for ingestion. The JSE's [instrument reference guide](https://www.jse.co.za/content/Guidance%20Notes/ITaC%20Instrument%20Reference%20Data%20Quick%20Reference%20Guide.pdf) describes ALMI as the mini ALSI contract family; that general guide does not prove this account's expiry, multiplier, entitlement or data-use terms.

Standard Bank's [site conditions](https://onlinesharetrading.standardbank.co.za/pages/OST/site-usage.html) say live feeds are delayed by at least fifteen minutes unless stated otherwise and reserve separate conditions for each service. Iress' [service terms](https://www.iress.com/resources/legal/terms-and-conditions-for-the-supply-of-software-and-services/) recognize that third-party data terms may impose additional access or distribution restrictions. Neither public page is an account-specific grant for automated futures capture or local storage. The `automated_storage_permission` gate remains false/unconfigured.

