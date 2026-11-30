# Project B M4 data-access request draft

**Status:** Draft only; not sent.

## JSE historical ALMI/ALSI data

**To:** `mdsupport@jse.co.za`


**Subject:** Historical ALMI/ALSI data for personal intraday research

Hello,

I am evaluating JSE ALMI futures research for a local, single-user dashboard,
with ALSI as a complementary signal. The work is research-only; it will not
route broker orders or redistribute data. Before using any JSE data, I want to
confirm the data product, license and permitted use.

Could you please confirm:

1. Whether the JSE Historical Equity Derivatives Tick Data service through CME
   DataMine currently includes ALMI and ALSI, and which expiry-specific
   contracts and date ranges are available.
2. Whether the product includes trade prints and the full-depth bid/offer order
   book with event timestamps and stable instrument/expiry identifiers. If
   available, please provide its data dictionary, timezone and sequencing
   rules, and explain how contract changes and expiry are represented.
3. Whether a limited sample or complimentary extract is currently available
   for an individual strategy backtest. If not, please quote the smallest
   useful extract for ALMI and ALSI, including trades and quotes/depth, and
   state the one-time and recurring charges.
4. Whether five-minute OHLCV bars are offered directly, or must be derived from
   tick data. Please distinguish trade volume from order-book depth and provide
   the interval boundary convention if bars are available.
5. Which data agreement and user classification apply to a private individual's
   local desktop dashboard that displays charts and uses the same data in
   non-display strategy calculations. Please confirm storage, retention,
   backup and personal research rights, whether separate fees apply to display
   and non-display use, and whether express written permission is required for
   this specific local dashboard and research use under the JSE's published
   data-use restrictions.
6. Whether the data may be used to calculate and retain derived research
   results locally, and what restrictions apply to sharing screenshots or
   derived summaries.

Please also point me to the current price list, order form and technical
specification for the applicable Equity Derivatives product.

The public Historical Market Data page describes full-depth historical
Equity Derivatives data through CME DataMine, while its general disclaimer
limits site data to personal use and says written permission is required to
develop or create a product using it. I do not assume that this resolves the
license for a purchased extract; please confirm the applicable written terms.

Regards,


Deon

## OST account questions for the Wednesday review

When reviewing `My Account → Cash → Cost Structure`, record the exact displayed
rows and timestamp. Separately ask Standard Bank OST to confirm, without
submitting an application or changing the account:

- why this account reports that Index Futures trading is unavailable and the
  current status of the futures registration;
- whether R12.50 per contract ex VAT brokerage applies to this account and is
  charged on both opening and closing transactions;
- any exchange, clearing, platform or other account charges and their VAT;
- the available ALMI/ALSI ViewPoint data package, live/delayed classification,
  exportable history and reuse terms for a local research dashboard; and
- the current expiry-specific ALMI/ALSI multiplier, tick, expiry and roll terms.

Keep the R12.50 amount provisional until the account-level answer is received.
