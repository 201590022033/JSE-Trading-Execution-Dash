# Project B assisted execution

Open Dashboard > More research tools > ALMI paper fills. Enter simulated opening and closing prices, direction and whole contracts. The DEC-26 worksheet uses the observed OST multiplier of R1 per point and provisional R12.50 ex VAT brokerage per contract per side. It shows gross P&L and round-trip brokerage. Net P&L awaits complete costs. A preview can be saved and reopened in the same browser using the paper journal. The paper session loss alert uses a user-entered threshold and counts today's paper gross less provisional brokerage only. VAT, spread, slippage and exchange charges remain unknown, so the alert is an estimate. Clearing browser storage removes these records and settings.

M3 follow-up enforces exact whole contract positions. M4 confirmation checks expiry and session under the current ALMI_DEC26 / ALSI_DEC26 naming convention. Impulse lineage now includes the previous close used in the ATR calculation.

M3 still needs formal acceptance, current terms and verified account costs. M4 needs permitted historical inputs and an out-of-sample run. See docs/m4/M4_EXECUTION.md for the Wednesday recheck and the data inquiry. M5 remains partial with broker fill reconciliation and session risk alerts outstanding.

Validation covered the worksheet GET, long and short paper round trips and fractional contract rejection in an isolated Flask client. Eleven existing Project B unit tests passed.
