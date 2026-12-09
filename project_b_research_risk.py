"""Whole-contract sizing for explicitly unverified research scenarios."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_FLOOR


@dataclass(frozen=True)
class ResearchContractAssumptions:
    contract_id: str
    expiry_date: date
    currency: str
    point_value_per_point: Decimal
    tick_size_points: Decimal
    margin_per_contract: Decimal
    assumption_label: str


def _decimal(data, key, *, minimum, strictly_positive=False):
    value = data.get(key)
    if value is None or value == "":
        return None
    if len(str(value)) > 64:
        raise ValueError(f"{key} exceeds the supported input length.")
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{key} must be a decimal number.") from None
    if not parsed.is_finite() or parsed < minimum or (
        strictly_positive and parsed == 0
    ):
        qualifier = "positive" if strictly_positive else "nonnegative"
        raise ValueError(f"{key} must be finite and {qualifier}.")
    magnitude = parsed.copy_abs()
    if magnitude > Decimal("1e12") or (
        parsed != 0 and magnitude < Decimal("1e-12")
    ):
        raise ValueError(f"{key} is outside the supported research-scenario range.")
    return parsed


def calculate_research_position_size(data):
    """Return a scenario-only whole-contract estimate; never broker-ready sizing."""
    required_text = ("contract_id", "expiry_date", "assumption_label")
    missing = [key for key in required_text if not str(data.get(key, "")).strip()]
    numeric_keys = (
        "capital_zar", "risk_percent", "point_value_zar_per_point",
        "tick_size_points", "margin_zar_per_contract", "stop_distance_points",
        "round_trip_cost_zar_per_contract", "slippage_ticks",
        "daily_risk_limit_zar", "daily_risk_used_zar",
    )
    missing.extend(key for key in numeric_keys if data.get(key) in (None, ""))
    if missing:
        return {
            "status": "UNAVAILABLE",
            "research_scenario_only": True,
            "broker_terms_verified": False,
            "missing_inputs": sorted(set(missing)),
            "reason": "Complete the labelled research assumptions; no size was calculated.",
        }

    contract_id = str(data["contract_id"]).strip()
    assumption_label = str(data["assumption_label"]).strip()
    if len(contract_id) > 80 or len(assumption_label) > 120:
        raise ValueError("Contract identity or assumption label exceeds its length limit.")
    if str(data.get("currency", "ZAR")).strip().upper() != "ZAR":
        raise ValueError("This calculator accepts ZAR-denominated research scenarios only.")
    expiry_text = str(data["expiry_date"]).strip()
    try:
        expiry = date.fromisoformat(expiry_text)
    except ValueError:
        raise ValueError("expiry_date must use YYYY-MM-DD.") from None
    if expiry.isoformat() != expiry_text:
        raise ValueError("expiry_date must use YYYY-MM-DD.")

    capital = _decimal(data, "capital_zar", minimum=Decimal("0"), strictly_positive=True)
    risk_percent = _decimal(data, "risk_percent", minimum=Decimal("0"), strictly_positive=True)
    point_value = _decimal(
        data, "point_value_zar_per_point", minimum=Decimal("0"), strictly_positive=True,
    )
    tick_size = _decimal(
        data, "tick_size_points", minimum=Decimal("0"), strictly_positive=True,
    )
    margin = _decimal(
        data, "margin_zar_per_contract", minimum=Decimal("0"), strictly_positive=True,
    )
    stop_distance = _decimal(
        data, "stop_distance_points", minimum=Decimal("0"), strictly_positive=True,
    )
    round_trip_cost = _decimal(
        data, "round_trip_cost_zar_per_contract", minimum=Decimal("0"),
    )
    slippage_ticks = _decimal(data, "slippage_ticks", minimum=Decimal("0"))
    daily_limit = _decimal(
        data, "daily_risk_limit_zar", minimum=Decimal("0"), strictly_positive=True,
    )
    daily_used = _decimal(data, "daily_risk_used_zar", minimum=Decimal("0"))
    if risk_percent > Decimal("5"):
        raise ValueError("risk_percent must not exceed 5.")
    if slippage_ticks != slippage_ticks.to_integral_value():
        raise ValueError("slippage_ticks must be a whole nonnegative tick count.")

    assumptions = ResearchContractAssumptions(
        contract_id=contract_id,
        expiry_date=expiry,
        currency="ZAR",
        point_value_per_point=point_value,
        tick_size_points=tick_size,
        margin_per_contract=margin,
        assumption_label=assumption_label,
    )
    rounded_stop = (
        (stop_distance / assumptions.tick_size_points)
        .to_integral_value(rounding=ROUND_CEILING)
        * assumptions.tick_size_points
    )
    slippage_cost = (
        slippage_ticks * assumptions.tick_size_points
        * assumptions.point_value_per_point
    )
    risk_per_contract = (
        rounded_stop * assumptions.point_value_per_point
        + round_trip_cost
        + slippage_cost
    )
    position_budget = capital * risk_percent / Decimal("100")
    daily_remaining = max(Decimal("0"), daily_limit - daily_used)
    if risk_per_contract <= 0:
        raise ValueError("The estimated risk per contract must be positive.")
    by_position_risk = int(
        (position_budget / risk_per_contract).to_integral_value(rounding=ROUND_FLOOR)
    )
    by_daily_risk = int(
        (daily_remaining / risk_per_contract).to_integral_value(rounding=ROUND_FLOOR)
    )
    by_margin = int(
        (capital / assumptions.margin_per_contract).to_integral_value(rounding=ROUND_FLOOR)
    )
    limits = {
        "position_risk": by_position_risk,
        "remaining_daily_risk": by_daily_risk,
        "available_capital_margin": by_margin,
    }
    contracts = min(limits.values())
    binding_limits = sorted(key for key, value in limits.items() if value == contracts)
    margin_used = assumptions.margin_per_contract * contracts
    planned_risk = risk_per_contract * contracts
    status = "CALCULATED_RESEARCH_SCENARIO" if contracts else "BLOCKED_RESEARCH_SCENARIO"
    return {
        "status": status,
        "research_scenario_only": True,
        "broker_terms_verified": False,
        "contract": {
            "contract_id": assumptions.contract_id,
            "expiry_date": assumptions.expiry_date.isoformat(),
            "currency": assumptions.currency,
            "assumption_label": assumptions.assumption_label,
            "terms_status": "USER_SUPPLIED_UNVERIFIED_RESEARCH_ASSUMPTION",
        },
        "whole_contract_count": contracts,
        "risk_budget_zar": str(position_budget),
        "input_stop_distance_points": str(stop_distance),
        "tick_rounded_stop_distance_points": str(rounded_stop),
        "risk_per_contract_zar": str(risk_per_contract),
        "round_trip_cost_zar_per_contract": str(round_trip_cost),
        "slippage_ticks": str(slippage_ticks),
        "slippage_cost_zar_per_contract": str(slippage_cost),
        "planned_risk_zar": str(planned_risk),
        "daily_risk_limit_zar": str(daily_limit),
        "daily_risk_used_zar": str(daily_used),
        "daily_risk_remaining_before_zar": str(daily_remaining),
        "daily_risk_remaining_after_zar": str(daily_remaining - planned_risk),
        "margin_used_zar": str(margin_used),
        "capital_remaining_after_margin_zar": str(capital - margin_used),
        "contract_count_limits": limits,
        "binding_limits": binding_limits,
        "reason": (
            "All terms are unverified user assumptions. Daily loss used is manually supplied; "
            "this scenario is not linked to an account, broker, live price, or paper journal."
        ),
    }


def calculate_reconciled_fill_risk(position, data):
    """Compare planned and owner-entered fill risk using explicit research assumptions."""
    if not isinstance(data, dict):
        raise ValueError("A labelled research-assumption object is required.")
    required_text = ("contract_id", "expiry_date", "assumption_label")
    missing = [key for key in required_text if not str(data.get(key, "")).strip()]
    numeric_keys = (
        "capital_zar", "risk_percent", "point_value_zar_per_point",
        "tick_size_points", "margin_zar_per_contract",
        "round_trip_cost_zar_per_contract", "slippage_ticks",
        "daily_risk_limit_zar", "daily_risk_used_zar",
    )
    missing.extend(key for key in numeric_keys if data.get(key) in (None, ""))
    if not position.get("intended_stop_loss"):
        missing.append("intended_stop_loss")
    if missing:
        return {
            "status": "UNAVAILABLE",
            "research_scenario_only": True,
            "broker_terms_verified": False,
            "missing_inputs": sorted(set(missing)),
            "reason": "Complete the labelled assumptions and intended stop; no account-risk result was calculated.",
        }

    contract_id = str(data["contract_id"]).strip()
    label = str(data["assumption_label"]).strip()
    if contract_id != position.get("contract_id"):
        raise ValueError("The assumption contract must exactly match the recorded fill contract.")
    if len(label) > 120 or len(contract_id) > 80:
        raise ValueError("Contract identity or assumption label exceeds its length limit.")
    expiry_text = str(data["expiry_date"]).strip()
    try:
        expiry = date.fromisoformat(expiry_text)
    except ValueError:
        raise ValueError("expiry_date must use YYYY-MM-DD.") from None
    if expiry.isoformat() != expiry_text or expiry_text != position.get("contract_expiry"):
        raise ValueError("expiry_date must match the selected exact contract identity.")
    if str(data.get("currency", "ZAR")).strip().upper() != "ZAR":
        raise ValueError("This calculator accepts ZAR-denominated research scenarios only.")

    capital = _decimal(data, "capital_zar", minimum=Decimal("0"), strictly_positive=True)
    risk_percent = _decimal(data, "risk_percent", minimum=Decimal("0"), strictly_positive=True)
    point_value = _decimal(
        data, "point_value_zar_per_point", minimum=Decimal("0"), strictly_positive=True,
    )
    tick_size = _decimal(
        data, "tick_size_points", minimum=Decimal("0"), strictly_positive=True,
    )
    margin = _decimal(
        data, "margin_zar_per_contract", minimum=Decimal("0"), strictly_positive=True,
    )
    round_trip_cost = _decimal(data, "round_trip_cost_zar_per_contract", minimum=Decimal("0"))
    slippage_ticks = _decimal(data, "slippage_ticks", minimum=Decimal("0"))
    daily_limit = _decimal(
        data, "daily_risk_limit_zar", minimum=Decimal("0"), strictly_positive=True,
    )
    daily_used = _decimal(data, "daily_risk_used_zar", minimum=Decimal("0"))
    if risk_percent > Decimal("5"):
        raise ValueError("risk_percent must not exceed 5.")
    if slippage_ticks != slippage_ticks.to_integral_value():
        raise ValueError("slippage_ticks must be a whole nonnegative tick count.")

    contract = ResearchContractAssumptions(
        contract_id=contract_id,
        expiry_date=expiry,
        currency="ZAR",
        point_value_per_point=point_value,
        tick_size_points=tick_size,
        margin_per_contract=margin,
        assumption_label=label,
    )
    direction = Decimal("1") if position["side"] == "LONG" else Decimal("-1")
    quantity = Decimal(str(position["quantity"]))
    intended_entry = Decimal(position["intended_entry_price"])
    actual_entry = Decimal(position["executed_entry_price"])
    stop = Decimal(position["intended_stop_loss"])
    intended_distance = direction * (intended_entry - stop)
    actual_distance = direction * (actual_entry - stop)
    if intended_distance <= 0 or actual_distance <= 0:
        return {
            "status": "UNAVAILABLE",
            "research_scenario_only": True,
            "broker_terms_verified": False,
            "missing_inputs": [],
            "reason": "The intended stop is not on the loss side of both intended and actual entry prices.",
            "stop_state": "STOP_RELATION_INVALID_OR_CROSSED",
        }

    intended_rounded = (
        (intended_distance / contract.tick_size_points)
        .to_integral_value(rounding=ROUND_CEILING)
        * contract.tick_size_points
    )
    actual_rounded = (
        (actual_distance / contract.tick_size_points)
        .to_integral_value(rounding=ROUND_CEILING)
        * contract.tick_size_points
    )
    assumed_slippage_per_contract = (
        slippage_ticks * contract.tick_size_points * contract.point_value_per_point
    )
    intended_risk_per_contract = (
        intended_rounded * contract.point_value_per_point
        + round_trip_cost + assumed_slippage_per_contract
    )
    actual_risk_per_contract = (
        actual_rounded * contract.point_value_per_point
        + round_trip_cost + assumed_slippage_per_contract
    )
    intended_risk = intended_risk_per_contract * quantity
    actual_risk = actual_risk_per_contract * quantity
    adverse_entry_slippage = direction * (actual_entry - intended_entry)
    actual_costs = position.get("actual_transaction_costs_zar")
    daily_remaining = max(Decimal("0"), daily_limit - daily_used)
    margin_estimate = contract.margin_per_contract * quantity
    exposure_estimate = actual_entry * contract.point_value_per_point * quantity
    return {
        "status": "CALCULATED_RESEARCH_ESTIMATE",
        "research_scenario_only": True,
        "broker_terms_verified": False,
        "contract": {
            "contract_id": contract.contract_id,
            "expiry_date": contract.expiry_date.isoformat(),
            "currency": contract.currency,
            "assumption_label": contract.assumption_label,
            "terms_status": "USER_SUPPLIED_UNVERIFIED_RESEARCH_ASSUMPTION",
        },
        "assumptions": {
            "point_value_zar_per_point": str(contract.point_value_per_point),
            "tick_size_points": str(contract.tick_size_points),
            "margin_zar_per_contract": str(contract.margin_per_contract),
            "round_trip_cost_zar_per_contract": str(round_trip_cost),
            "slippage_ticks": str(slippage_ticks),
            "daily_risk_limit_zar": str(daily_limit),
            "daily_risk_used_zar": str(daily_used),
        },
        "quantity": int(quantity),
        "entry_slippage_points": str(actual_entry - intended_entry),
        "adverse_entry_slippage_points": str(adverse_entry_slippage),
        "adverse_entry_slippage_estimate_zar": str(
            adverse_entry_slippage * contract.point_value_per_point * quantity
        ),
        "intended_stop_distance_points": str(intended_distance),
        "actual_stop_distance_points": str(actual_distance),
        "tick_rounded_intended_stop_distance_points": str(intended_rounded),
        "tick_rounded_actual_stop_distance_points": str(actual_rounded),
        "intended_initial_risk_estimate_zar": str(intended_risk),
        "actual_initial_risk_estimate_zar": str(actual_risk),
        "actual_entry_transaction_costs_zar": actual_costs,
        "estimated_round_trip_cost_zar": str(round_trip_cost * quantity),
        "assumed_slippage_cost_zar": str(assumed_slippage_per_contract * quantity),
        "estimated_margin_usage_zar": str(margin_estimate),
        "modeled_notional_exposure_zar": str(exposure_estimate),
        "daily_risk_limit_zar": str(daily_limit),
        "daily_risk_used_zar": str(daily_used),
        "daily_risk_remaining_before_zar": str(daily_remaining),
        "daily_risk_remaining_after_actual_fill_zar": str(daily_remaining - actual_risk),
        "position_risk_budget_zar": str(capital * risk_percent / Decimal("100")),
        "actual_risk_exceeds_position_budget": (
            actual_risk > capital * risk_percent / Decimal("100")
        ),
        "reason": (
            "All contract terms are user-supplied research assumptions. Actual fill values are "
            "owner-entered, not independently broker-verified; this is not account risk or a live price."
        ),
    }
