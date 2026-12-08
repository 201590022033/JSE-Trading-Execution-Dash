"""Dated public reference terms for Project B research, never account authority."""

REFERENCE_CHECKED_AT = "2026-12-08"

_OST_FUTURES_URL = (
    "https://onlinesharetrading.standardbank.co.za/standimg/OST/futures.html"
)
_OST_FEES_URL = (
    "https://onlinesharetrading.standardbank.co.za/standimg/OST/fees-and-costs.html"
)
_JSE_CONTRACTS_URL = "https://www.jse.co.za/media/document/contractspecifications"
_JSE_EQUITY_DERIVATIVES_URL = (
    "https://www.jse.co.za/trade/derivitive-market/equity-derivatives"
)
_JSE_2026_PRICE_LIST_URL = (
    "https://www.jse.co.za/media/document/"
    "2026-jse-price-list-issuers-services-and-trading/"
    "2026-jse-price-list-issuers-0"
)
_SARS_VAT_URL = "https://www.sars.gov.za/tax-rates/other-taxes/"


_BASE_TERMS = {
    "currency": "ZAR",
    "unit": "index points",
    "checked_at": REFERENCE_CHECKED_AT,
    "contract_specification_source": {
        "name": "JSE Contract Specifications",
        "url": _JSE_CONTRACTS_URL,
        "status": "CURRENT_FILE_NOT_VERIFIED; HISTORICAL_TICK_SOURCES_CONFLICT",
    },
    "expiry_rule": {
        "value": "Third Thursday of March, June, September and December",
        "source": "JSE Equity Derivatives public product information",
        "source_url": _JSE_EQUITY_DERIVATIVES_URL,
        "checked_at": REFERENCE_CHECKED_AT,
        "status": "PUBLIC_RULE; CONTRACT_LISTING_AND_ACCOUNT_ROLLOVER_NOT_VERIFIED",
    },
    "rollover": {
        "value": "OST public product page says client positions roll on close-out morning",
        "source": "Standard Bank OST Futures",
        "source_url": _OST_FUTURES_URL,
        "checked_at": REFERENCE_CHECKED_AT,
        "status": "PUBLIC_BROKER_POLICY; NOT_CONFIRMED_FOR_THIS_ACCOUNT",
    },
    "tick_size_points": {
        "value": None,
        "unit": "index points",
        "source_url": _JSE_CONTRACTS_URL,
        "checked_at": REFERENCE_CHECKED_AT,
        "status": "UNAVAILABLE; HISTORICAL_ALMI_REFERENCES_CONFLICT",
    },
    "tick_value_zar": {
        "value": None,
        "unit": "ZAR per tick per contract",
        "source_url": _JSE_CONTRACTS_URL,
        "checked_at": REFERENCE_CHECKED_AT,
        "status": "UNAVAILABLE_WITHOUT_VERIFIED_TICK_SIZE",
    },
    "initial_margin_zar_per_contract": {
        "value": None,
        "public_display_reference": None,
        "unit": "ZAR per contract",
        "source": "Standard Bank OST Futures",
        "source_url": _OST_FUTURES_URL,
        "checked_at": REFERENCE_CHECKED_AT,
        "effective_at": None,
        "status": "UNDATED_PUBLIC_REFERENCE_ONLY; MARGIN_CHANGES_WITH_SAFEX",
        "usable_for_actual_account_sizing": False,
    },
    "brokerage_zar_per_contract_per_side": {
        "value": "12.50",
        "unit": "ZAR per contract per side, excluding VAT",
        "source": "Standard Bank OST Fees and Costs",
        "source_url": _OST_FEES_URL,
        "checked_at": REFERENCE_CHECKED_AT,
        "effective_at": None,
        "status": "PUBLIC_TARIFF_REFERENCE; ACCOUNT_APPLICABILITY_UNVERIFIED",
    },
    "vat_rate": {
        "value": "0.15",
        "unit": "fraction of taxable brokerage",
        "source": "SARS standard VAT rate; OST labels index-futures brokerage plus VAT",
        "source_url": _SARS_VAT_URL,
        "checked_at": REFERENCE_CHECKED_AT,
        "status": "PUBLIC_GENERAL_RATE; APPLIED_ONLY_TO_PUBLIC_BROKERAGE_SUBTOTAL",
    },
    "exchange_fee_zar_per_contract_per_side": {
        "value": None,
        "source": "JSE 2026 price list",
        "source_url": _JSE_2026_PRICE_LIST_URL,
        "checked_at": REFERENCE_CHECKED_AT,
        "status": "CURRENT_SCHEDULE_FOUND; INDEX_FUTURES_CLIENT_RATE_NOT_MAPPED",
    },
    "clearing_fee_zar_per_contract_per_side": {
        "value": None,
        "source": "JSE Clear 2026 Price List",
        "source_url": "https://www.jse.co.za/services/other-services/services-documentation/price-lists",
        "checked_at": REFERENCE_CHECKED_AT,
        "status": "CLIENT_RATE_NOT_SEPARATELY_VERIFIED",
    },
    "other_taxes_or_levies_zar_per_contract_per_side": {
        "value": None,
        "source": "JSE and OST public fee schedules",
        "source_url": _JSE_2026_PRICE_LIST_URL,
        "checked_at": REFERENCE_CHECKED_AT,
        "status": "NO_APPLICABLE_INDEX_FUTURES_RATE_VERIFIED",
    },
    "slippage_ticks": {
        "value": None,
        "source": "Owner-configured research assumption",
        "source_url": None,
        "checked_at": REFERENCE_CHECKED_AT,
        "status": "MUST_BE_SUPPLIED_PER_RESEARCH_SCENARIO",
    },
    "spread": {
        "value": None,
        "source": "No verified current bid/ask or account schedule",
        "source_url": None,
        "checked_at": REFERENCE_CHECKED_AT,
        "status": "UNAVAILABLE; DO_NOT_DEFAULT",
    },
}


def contract_reference(contract_id):
    """Return exact known-family public terms with account/live use disabled."""
    if not isinstance(contract_id, str):
        return None
    identity = contract_id.strip().upper()
    if identity == "ALSI-DEC26.EDM":
        family = "ALSI"
        point_value = "10"
        public_margin = "25500"
    elif identity == "ALSIMN-DEC26.EDM":
        family = "ALMI"
        point_value = "1"
        public_margin = "2550"
    else:
        return None

    terms = {
        key: dict(value) if isinstance(value, dict) else value
        for key, value in _BASE_TERMS.items()
    }
    terms.update({
        "instrument_id": identity,
        "contract_family": family,
        "contract_multiplier_zar_per_index_point": {
            "value": point_value,
            "unit": "ZAR per index point per contract",
            "source": "Standard Bank OST Futures",
            "source_url": _OST_FUTURES_URL,
            "checked_at": REFERENCE_CHECKED_AT,
            "effective_at": None,
            "status": "PUBLIC_REFERENCE_ONLY; NOT_ACCOUNT_VERIFIED",
        },
        "initial_margin_zar_per_contract": {
            **terms["initial_margin_zar_per_contract"],
            "public_display_reference": public_margin,
        },
        "expiry_date": {
            "value": "2026-12-17",
            "source": "Retained ViewPoint DEC26 contract identity; third-Thursday rule is public",
            "source_url": _JSE_EQUITY_DERIVATIVES_URL,
            "observed_at": "2026-12-04",
            "status": "EXACT_HISTORICAL_CONTRACT_ONLY",
        },
        "execution_use": "DISABLED",
        "actual_account_sizing_use": "DISABLED",
        "source_class": "DATED_PUBLIC_AND_RETAINED_RESEARCH_REFERENCES",
    })
    return terms
