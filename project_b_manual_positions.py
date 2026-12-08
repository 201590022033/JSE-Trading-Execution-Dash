"""Validation and derived views for owner-entered Project B fills."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import json

from project_b_hypotheses import HYPOTHESES
from project_b_viewpoint_replay import VERIFIED_CAPTURE_CONTRACTS


MAX_QUANTITY = 100000
MAX_PRICE = Decimal("10000000")
MAX_AMOUNT = Decimal("1000000000")
EXIT_REASONS = {
    "MANUAL",
    "STOP_EXECUTED_MANUALLY",
    "TARGET_EXECUTED_MANUALLY",
    "OTHER",
}


def _decimal(value, name, *, minimum=Decimal("0"), positive=False, maximum=MAX_AMOUNT):
    if value in (None, ""):
        return None
    if len(str(value)) > 64:
        raise ValueError(f"{name} exceeds the supported input length.")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{name} must be a decimal number.") from None
    if (not result.is_finite() or result < minimum
            or positive and result == 0 or result > maximum):
        qualifier = "positive" if positive else "nonnegative"
        raise ValueError(f"{name} must be finite and {qualifier} within the supported range.")
    if result != 0 and result.copy_abs() < Decimal("1e-12"):
        raise ValueError(f"{name} is below the supported precision.")
    return result


def _optional_text(data, key, *, maximum, required=False):
    value = data.get(key)
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ValueError(f"{key} must be text.")
    value = value.strip()
    if required and not value:
        raise ValueError(f"{key} is required.")
    if len(value) > maximum:
        raise ValueError(f"{key} exceeds {maximum} characters.")
    return value or None


def _instant(value, field, *, allow_future=False):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be an ISO-8601 timestamp with a timezone.")
    text = value.strip()
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"{field} must be an ISO-8601 timestamp with a timezone.") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone.")
    normalized = parsed.astimezone(timezone.utc)
    if not allow_future and normalized > datetime.now(timezone.utc):
        raise ValueError(f"{field} cannot be in the future.")
    return normalized.isoformat(timespec="microseconds").replace("+00:00", "Z")


def _quantity(value, field="quantity"):
    if isinstance(value, bool):
        raise ValueError(f"{field} must be a whole contract count.")
    text = str(value).strip()
    if not text.isdigit():
        raise ValueError(f"{field} must be a whole contract count.")
    result = int(text)
    if not 1 <= result <= MAX_QUANTITY:
        raise ValueError(f"{field} must be from 1 to {MAX_QUANTITY} whole contracts.")
    return result


def _positive_price(data, key, *, required):
    value = _decimal(
        data.get(key), key, minimum=Decimal("0"), positive=True, maximum=MAX_PRICE,
    )
    if required and value is None:
        raise ValueError(f"{key} is required.")
    return str(value) if value is not None else None


def normalize_owner_entry(data):
    if not isinstance(data, dict):
        raise ValueError("An owner-entered fill object is required.")
    instrument_id = _optional_text(data, "instrument_id", maximum=80, required=True)
    contract_id = _optional_text(data, "contract_id", maximum=80, required=True)
    contract = VERIFIED_CAPTURE_CONTRACTS.get(contract_id)
    if contract is None or instrument_id != contract.instrument_id:
        raise ValueError("Select an exact supported instrument and contract identity.")

    side = str(data.get("side", "")).strip().upper()
    if side not in {"LONG", "SHORT"}:
        raise ValueError("side must be LONG or SHORT.")
    intended_entry = _positive_price(data, "intended_entry_price", required=True)
    executed_entry = _positive_price(data, "executed_entry_price", required=True)
    intended_stop = _positive_price(data, "intended_stop_loss", required=False)
    target = _positive_price(data, "target_price", required=False)
    intended_value = Decimal(intended_entry)
    if intended_stop is not None:
        stop_value = Decimal(intended_stop)
        if (side == "LONG" and stop_value >= intended_value) or (
            side == "SHORT" and stop_value <= intended_value
        ):
            raise ValueError("intended_stop_loss must be beyond the intended entry in the loss direction.")
    if target is not None:
        target_value = Decimal(target)
        if (side == "LONG" and target_value <= intended_value) or (
            side == "SHORT" and target_value >= intended_value
        ):
            raise ValueError("target_price must be beyond the intended entry in the profit direction.")

    hypothesis_id = _optional_text(data, "hypothesis_id", maximum=80)
    if hypothesis_id and hypothesis_id not in HYPOTHESES:
        raise ValueError("hypothesis_id must identify an existing frozen Project B hypothesis.")
    costs = _decimal(data.get("actual_transaction_costs_zar"), "actual_transaction_costs_zar")
    return {
        "instrument_id": instrument_id,
        "contract_id": contract_id,
        "contract_expiry": contract.expiry_date,
        "account_ref": _optional_text(data, "account_ref", maximum=120),
        "side": side,
        "quantity": _quantity(data.get("quantity")),
        "intended_entry_price": intended_entry,
        "executed_entry_price": executed_entry,
        "execution_timestamp": _instant(data.get("execution_timestamp"), "execution_timestamp"),
        "broker_fill_reference": _optional_text(data, "broker_fill_reference", maximum=160),
        "hypothesis_id": hypothesis_id,
        "signal_reference": _optional_text(data, "signal_reference", maximum=160),
        "intended_stop_loss": intended_stop,
        "target_price": target,
        "actual_transaction_costs_zar": str(costs) if costs is not None else None,
        "notes": _optional_text(data, "notes", maximum=2000),
        "source_class": "OWNER_ENTERED",
        "broker_confirmation": "NOT_INDEPENDENTLY_VERIFIED",
    }


def normalize_closing_fill(data, position, *, check_sequence=True):
    if not isinstance(data, dict):
        raise ValueError("A closing-fill object is required.")
    remaining = int(position["remaining_quantity"])
    quantity = _quantity(data.get("quantity"), "quantity")
    if check_sequence and quantity > remaining:
        raise ValueError("A closing fill cannot exceed the remaining open contract quantity.")
    execution_timestamp = _instant(data.get("execution_timestamp"), "execution_timestamp")
    if check_sequence and execution_timestamp < position["execution_timestamp"]:
        raise ValueError("A closing fill cannot predate its entry fill.")
    last_close = position.get("last_closing_timestamp")
    if check_sequence and last_close and execution_timestamp < last_close:
        raise ValueError("Closing fills must be recorded in execution-time order.")
    reason = str(data.get("exit_reason", "MANUAL")).strip().upper()
    if reason not in EXIT_REASONS:
        raise ValueError("exit_reason must be a supported manual exit reason.")
    costs = _decimal(data.get("actual_transaction_costs_zar"), "actual_transaction_costs_zar")
    return {
        "fill_type": "CLOSING",
        "quantity": quantity,
        "price": _positive_price(data, "executed_exit_price", required=True),
        "execution_timestamp": execution_timestamp,
        "broker_fill_reference": _optional_text(data, "broker_fill_reference", maximum=160),
        "actual_transaction_costs_zar": str(costs) if costs is not None else None,
        "exit_reason": reason,
        "notes": _optional_text(data, "notes", maximum=2000),
        "source_class": "OWNER_ENTERED",
        "broker_confirmation": "NOT_INDEPENDENTLY_VERIFIED",
    }


def normalize_advisory_stop(data, position):
    if not isinstance(data, dict):
        raise ValueError("An advisory stop update is required.")
    if position["status"] != "OPEN":
        raise ValueError("An advisory stop cannot be added to a closed position.")
    stop = _positive_price(data, "stop_price", required=True)
    previous = position.get("latest_advisory_stop") or position.get("intended_stop_loss")
    if previous is not None:
        old_value = Decimal(previous)
        new_value = Decimal(stop)
        improves = new_value > old_value if position["side"] == "LONG" else new_value < old_value
        if not improves:
            raise ValueError("An advisory trailing stop must move only in the risk-reducing direction.")
    return {
        "stop_price": stop,
        "recorded_at": datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z"),
        "notes": _optional_text(data, "notes", maximum=1000),
        "source_class": "OWNER_ADVISORY_ONLY",
        "broker_order_changed": False,
    }


def normalize_reconciliation_review(data):
    if not isinstance(data, dict):
        raise ValueError("A local reconciliation review is required.")
    subject_type = str(data.get("subject_type", "")).strip().upper()
    if subject_type not in {"OWNER_POSITION", "BROKER_POSITION"}:
        raise ValueError("subject_type must be OWNER_POSITION or BROKER_POSITION.")
    subject_id = _optional_text(data, "subject_id", maximum=160, required=True)
    notes = _optional_text(data, "notes", maximum=1200, required=True)
    alert_ids = data.get("alert_ids")
    if (not isinstance(alert_ids, list) or not alert_ids or len(alert_ids) > 20
            or any(
                not isinstance(item, str) or len(item) != 64
                or any(char not in "0123456789abcdef" for char in item)
                for item in alert_ids
            )):
        raise ValueError("Select one or more current local alert identifiers.")
    return {
        "subject_type": subject_type,
        "subject_id": subject_id,
        "alert_ids": sorted(set(alert_ids)),
        "notes": notes,
        "recorded_at": datetime.now(timezone.utc).isoformat(
            timespec="microseconds",
        ).replace("+00:00", "Z"),
        "source_class": "OWNER_ENTERED_LOCAL_REVIEW",
        "acknowledgement_only": True,
        "broker_action": False,
    }


def summarize_owner_position(position, fills, advisories, risk_profiles, *, now=None):
    entry_fill = next(item for item in fills if item["fill_type"] == "ENTRY")
    closing_fills = [item for item in fills if item["fill_type"] == "CLOSING"]
    closed_quantity = sum(int(item["quantity"]) for item in closing_fills)
    remaining = int(position["quantity"]) - closed_quantity
    status = "CLOSED" if remaining == 0 else "OPEN"
    latest_advisory = advisories[-1] if advisories else None
    end_time = (
        closing_fills[-1]["execution_timestamp"] if status == "CLOSED"
        else (now or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat(
            timespec="microseconds").replace("+00:00", "Z")
    )
    start = datetime.fromisoformat(position["execution_timestamp"].replace("Z", "+00:00"))
    end = datetime.fromisoformat(end_time.replace("Z", "+00:00"))
    duration_seconds = max(0, int((end - start).total_seconds()))
    latest_risk_event = risk_profiles[-1] if risk_profiles else None
    latest_risk = (
        latest_risk_event.get("result", latest_risk_event)
        if latest_risk_event else None
    )
    result = {
        **position,
        "entry_fill": entry_fill,
        "closing_fills": closing_fills,
        "fills": fills,
        "advisory_stop_updates": advisories,
        "latest_advisory_stop": latest_advisory["stop_price"] if latest_advisory else None,
        "remaining_quantity": remaining,
        "closed_quantity": closed_quantity,
        "status": status,
        "duration_seconds": duration_seconds,
        "duration_basis": "OWNER_ENTERED_EXECUTION_TIMESTAMPS",
        "risk_estimate": latest_risk,
        "risk_scenario_recorded_at": (
            latest_risk_event.get("recorded_at") if latest_risk_event else None
        ),
        "unrealised_pnl_zar": None,
        "unrealised_pnl_status": "UNAVAILABLE_NO_FRESH_AUTHENTICATED_PRICE",
        "current_market_price": None,
        "current_market_price_status": "NOT_AVAILABLE_FROM_AUTHENTICATED_LIVE_SOURCE",
    }
    if closing_fills:
        result["last_closing_timestamp"] = closing_fills[-1]["execution_timestamp"]
        result["last_exit_reason"] = closing_fills[-1].get("exit_reason")
    if status == "CLOSED":
        final_fill = closing_fills[-1]
        result["final_journal_entry"] = {
            "state": "OWNER_ENTERED_FINAL_JOURNAL",
            "exit_reason": final_fill["exit_reason"],
            "entry_execution_timestamp": position["execution_timestamp"],
            "final_execution_timestamp": final_fill["execution_timestamp"],
            "initial_quantity": position["quantity"],
            "final_exit_notes": final_fill.get("notes"),
            "source_class": "OWNER_ENTERED",
            "broker_confirmation": "NOT_INDEPENDENTLY_VERIFIED",
        }
    else:
        result["last_closing_timestamp"] = (
            closing_fills[-1]["execution_timestamp"] if closing_fills else None
        )
        result["last_exit_reason"] = closing_fills[-1].get("exit_reason") if closing_fills else None
        result["final_journal_entry"] = None

    point_value = None
    if latest_risk:
        point_value = latest_risk.get("assumptions", {}).get("point_value_zar_per_point")
    if point_value is not None and closing_fills:
        direction = Decimal("1") if position["side"] == "LONG" else Decimal("-1")
        entry_price = Decimal(position["executed_entry_price"])
        gross = sum(
            direction * (Decimal(item["price"]) - entry_price)
            * Decimal(point_value) * int(item["quantity"])
            for item in closing_fills
        )
        result["realised_gross_pnl_zar"] = str(gross)
        result["realised_pnl_basis"] = "UNVERIFIED_RESEARCH_POINT_VALUE_ESTIMATE"
        costs = [item.get("actual_transaction_costs_zar") for item in fills]
        if all(value is not None for value in costs):
            result["realised_net_pnl_zar"] = str(
                gross - sum(Decimal(value) for value in costs)
            )
            result["realised_net_pnl_status"] = "OWNER_ENTERED_COSTS_AND_UNVERIFIED_RESEARCH_POINT_VALUE"
        else:
            result["realised_net_pnl_zar"] = None
            result["realised_net_pnl_status"] = "UNAVAILABLE_ACTUAL_COSTS_INCOMPLETE"
    else:
        result["realised_gross_pnl_zar"] = None
        result["realised_net_pnl_zar"] = None
        result["realised_pnl_status"] = (
            "UNAVAILABLE_NO_RESEARCH_POINT_VALUE" if closing_fills else "NO_CLOSING_FILLS"
        )
    return result


def compare_owner_positions_with_broker(
    owner_positions, broker_positions, broker_working_orders=(),
):
    """Compare retained snapshot rows without importing, overwriting, or mutation."""
    comparisons = []
    for broker in broker_positions:
        broker_position_id = broker.get("position_id")
        id_candidates = [
            owner for owner in owner_positions
            if broker_position_id and owner.get("position_id") == broker_position_id
        ]
        match = id_candidates[0] if len(id_candidates) == 1 else None
        match_basis = "POSITION_ID" if match else None
        candidates = []
        if match is None and not id_candidates:
            account_id = broker.get("account_id")
            contract_id = broker.get("contract_id")
            direction = _normalized_direction(broker.get("direction"))
            opened_at = broker.get("opened_at")
            candidates = [
                owner for owner in owner_positions
                if account_id is not None
                and owner.get("account_ref") is not None
                and str(owner["account_ref"]) == str(account_id)
                and contract_id is not None
                and owner.get("contract_id") == contract_id
                and _normalized_direction(owner.get("side")) == direction
            ]
            if opened_at:
                try:
                    broker_time = _instant(opened_at, "opened_at", allow_future=True)
                    exact_times = [
                        owner for owner in candidates
                        if owner.get("execution_timestamp") == broker_time
                    ]
                    if exact_times:
                        candidates = exact_times
                    elif len(candidates) > 1:
                        candidates = []
                except ValueError:
                    candidates = []
            if len(candidates) == 1:
                match = candidates[0]
                match_basis = (
                    "ACCOUNT_CONTRACT_SIDE_AND_OPEN_TIME"
                    if opened_at and match.get("execution_timestamp") == broker_time
                    else "ACCOUNT_CONTRACT_AND_SIDE"
                )
            elif len(candidates) > 1:
                comparisons.append({
                    "status": "AMBIGUOUS",
                    "broker_position_id": broker_position_id,
                    "candidate_owner_position_ids": [
                        owner.get("position_id") for owner in candidates
                    ],
                    "broker_position": dict(broker),
                    "duplicate_prevented": True,
                    "automatic_import": False,
                    "automatic_overwrite": False,
                })
                continue
            elif opened_at:
                try:
                    broker_time = _instant(opened_at, "opened_at", allow_future=True)
                    soft_candidates = []
                    for owner in owner_positions:
                        if owner.get("execution_timestamp") != broker_time:
                            continue
                        same_account = (
                            account_id is not None and owner.get("account_ref") is not None
                            and str(owner["account_ref"]) == str(account_id)
                        )
                        same_contract = (
                            contract_id is not None
                            and owner.get("contract_id") == contract_id
                        )
                        if same_account or same_contract:
                            soft_candidates.append(owner)
                    if len(soft_candidates) == 1:
                        match = soft_candidates[0]
                        match_basis = "OPEN_TIME_WITH_IDENTITY_CONFLICT_CHECK"
                    elif len(soft_candidates) > 1:
                        comparisons.append({
                            "status": "AMBIGUOUS",
                            "broker_position_id": broker_position_id,
                            "candidate_owner_position_ids": [
                                owner.get("position_id") for owner in soft_candidates
                            ],
                            "broker_position": dict(broker),
                            "duplicate_prevented": True,
                            "automatic_import": False,
                            "automatic_overwrite": False,
                        })
                        continue
                except ValueError:
                    pass
        elif len(id_candidates) > 1:
            comparisons.append({
                "status": "AMBIGUOUS",
                "broker_position_id": broker_position_id,
                "candidate_owner_position_ids": [
                    owner.get("position_id") for owner in id_candidates
                ],
                "broker_position": dict(broker),
                "duplicate_prevented": True,
                "automatic_import": False,
                "automatic_overwrite": False,
            })
            continue
        if match is None:
            comparisons.append({
                "status": "UNMATCHED",
                "broker_position_id": broker_position_id,
                "candidate_owner_position_ids": [],
                "broker_position": dict(broker),
                "duplicate_prevented": False,
                "automatic_import": False,
                "automatic_overwrite": False,
            })
            continue
        fields = {}
        missing_fields = []
        if broker.get("contract_id") is None:
            missing_fields.append("contract_id")
        elif broker.get("contract_id") != match.get("contract_id"):
            fields["contract_id"] = "CONFLICT"
        if broker.get("direction") is None:
            missing_fields.append("direction")
        elif _normalized_direction(broker.get("direction")) != _normalized_direction(match.get("side")):
            fields["direction"] = "CONFLICT"
        if broker.get("account_id") is None or match.get("account_ref") is None:
            missing_fields.append("account_id")
        elif str(broker["account_id"]) != str(match["account_ref"]):
            fields["account_id"] = "CONFLICT"
        if broker.get("opened_at") is not None and match.get("execution_timestamp") is not None:
            try:
                if _instant(
                    broker["opened_at"], "opened_at", allow_future=True,
                ) != match["execution_timestamp"]:
                    fields["opened_at"] = "CONFLICT"
            except ValueError:
                fields["opened_at"] = "UNCOMPARABLE"
        elif broker.get("opened_at") is None and match_basis != "POSITION_ID":
            missing_fields.append("opened_at")
        broker_quantity = broker.get("quantity")
        expected_quantity = match.get("remaining_quantity", match.get("quantity"))
        if broker_quantity is None:
            missing_fields.append("quantity")
        elif not _numeric_equal(broker_quantity, expected_quantity):
            fields["quantity"] = "CONFLICT"
        broker_entry = broker.get("entry_price")
        if broker_entry is None:
            missing_fields.append("entry_price")
        elif match.get("executed_entry_price") is not None:
            try:
                if Decimal(str(broker_entry)) != Decimal(str(match["executed_entry_price"])):
                    fields["entry_price"] = "CONFLICT"
            except InvalidOperation:
                fields["entry_price"] = "UNCOMPARABLE"
        status = "CONFLICT" if fields else "PARTIAL_MATCH" if missing_fields else "MATCHED"
        broker_position_key = broker.get("position_id")
        related_orders = [
            {
                key: order.get(key) for key in (
                    "order_id", "account_id", "instrument_id", "order_type",
                    "direction", "quantity", "trigger_price", "limit_price",
                    "status", "updated_at", "position_id",
                )
            }
            for order in broker_working_orders
            if (
                broker_position_key and order.get("position_id") == broker_position_key
            ) or (
                broker_position_key is None
                and broker.get("account_id")
                and order.get("account_id") == broker.get("account_id")
                and order.get("instrument_id") in {
                    broker.get("instrument_id"), broker.get("contract_id"),
                }
            )
        ]
        comparisons.append({
            "status": status,
            "match_basis": match_basis,
            "owner_position_id": match["position_id"],
            "broker_position_id": broker_position_id,
            "conflicting_fields": fields,
            "unverified_fields": sorted(set(missing_fields)),
            "owner_position": dict(match),
            "broker_position": dict(broker),
            "broker_reported": {
                key: broker.get(key) for key in (
                    "quantity", "entry_price", "current_price", "unrealised_pnl",
                    "realised_pnl", "notional_exposure", "margin_allocated",
                    "status", "valuation_at", "retrieved_at",
                )
            },
            "broker_working_orders": related_orders,
            "duplicate_prevented": True,
            "automatic_import": False,
            "automatic_overwrite": False,
        })
    return comparisons


def _normalized_direction(value):
    normalized = str(value or "").strip().upper()
    if normalized in {"LONG", "BUY", "BOUGHT"}:
        return "LONG"
    if normalized in {"SHORT", "SELL", "SOLD"}:
        return "SHORT"
    return normalized


def _numeric_equal(left, right):
    if left is None or right is None:
        return False
    try:
        return Decimal(str(left)) == Decimal(str(right))
    except InvalidOperation:
        return False


def _snapshot_section_status(snapshot, section_name, now=None):
    from application.portfolio_snapshot import freshness

    section = snapshot.get(section_name) or {}
    state = section.get("state", "UNAVAILABLE")
    successful_at = section.get("last_successful_at")
    if successful_at is None and state != "UNAVAILABLE":
        successful_at = snapshot.get("last_successful_at")
    age_state = freshness({"last_successful_at": successful_at}, now)
    explicit_freshness = section.get("freshness")
    if explicit_freshness in {"FRESH", "STALE"}:
        age_state = explicit_freshness
    if state == "UNAVAILABLE":
        status = "STALE" if successful_at is not None else "UNAVAILABLE"
    elif age_state == "STALE":
        status = "STALE"
    elif age_state == "UNAVAILABLE":
        status = "UNAVAILABLE"
    elif state == "PARTIAL":
        status = "PARTIAL"
    else:
        status = "FRESH"
    return {
        "state": state,
        "freshness": status,
        "reason": section.get("reason"),
        "retrieved_at": section.get("retrieved_at") or snapshot.get("retrieved_at"),
        "last_successful_at": successful_at,
        "complete": status == "FRESH" and state == "AVAILABLE",
    }


def _order_closes_position(order, side):
    direction = str(order.get("direction") or "").strip().upper()
    return (
        _normalized_direction(direction) == ("SHORT" if side == "LONG" else "LONG")
        or direction == ("SELL" if side == "LONG" else "BUY")
    )


def _protective_order_kind(order, side):
    order_type = str(order.get("order_type") or "").strip().upper()
    if "STOP" in order_type:
        return "stop"
    if any(token in order_type for token in ("TARGET", "TAKE PROFIT", "TAKE_PROFIT")):
        return "target"
    if "LIMIT" in order_type and _order_closes_position(order, side):
        return "target"
    return None


def _protective_level(owner, orders, kind, section_status):
    intended_key = "intended_stop_loss" if kind == "stop" else "target_price"
    intended = owner.get(intended_key)
    advisory = owner.get("latest_advisory_stop") if kind == "stop" else None
    matching = [
        order for order in orders
        if _protective_order_kind(order, owner["side"]) == kind
    ]
    base = {
        "kind": kind,
        "owner_intended_price": intended,
        "owner_advisory_price": advisory,
        "broker_reported_orders": matching,
        "broker_reported_prices": [],
        "broker_reported_quantities": [order.get("quantity") for order in matching],
        "matches_intended": None,
        "matches_advisory": None,
        "quantity_matches_remaining": None,
        "advisory_is_broker_order": False,
    }
    if owner.get("status") == "CLOSED":
        base["status"] = "NOT_APPLICABLE_CLOSED"
        return base
    if intended is None and not matching:
        base["status"] = "NOT_CONFIGURED"
        return base
    if section_status["freshness"] == "UNAVAILABLE":
        base["status"] = "UNAVAILABLE"
        return base
    if section_status["freshness"] == "STALE":
        base["status"] = "STALE"
    elif section_status["freshness"] == "PARTIAL":
        base["status"] = "UNCOLLECTED_OR_PARTIAL"
    elif not matching:
        base["status"] = "MISSING_CONFIRMED" if intended is not None else "NO_OWNER_LEVEL"
        return base
    else:
        prices = [
            order.get("trigger_price") if kind == "stop"
            else order.get("limit_price") or order.get("trigger_price")
            for order in matching
        ]
        base["broker_reported_prices"] = prices
        if len(matching) > 1:
            base["status"] = "AMBIGUOUS_BROKER_ORDERS"
        elif prices[0] is None:
            base["status"] = "PRICE_UNAVAILABLE"
        elif intended is None:
            base["status"] = "BROKER_REPORTED_NO_OWNER_LEVEL"
        else:
            price_matches = _numeric_equal(prices[0], intended)
            quantity = matching[0].get("quantity")
            quantity_matches = (
                None if quantity is None
                else _numeric_equal(quantity, owner.get("remaining_quantity"))
            )
            base["quantity_matches_remaining"] = quantity_matches
            base["status"] = (
                "MATCHED" if price_matches and quantity_matches is not False
                else "CONFLICT"
            )
        base["matches_intended"] = _numeric_equal(prices[0], intended) if intended is not None else None
        base["matches_advisory"] = _numeric_equal(prices[0], advisory) if advisory is not None else None
        base["advisory_is_broker_order"] = False
    if section_status["freshness"] in {"STALE", "PARTIAL"} and matching:
        base["status"] = "STALE" if section_status["freshness"] == "STALE" else "UNCOLLECTED_OR_PARTIAL"
    return base


def _position_alerts(comparisons, position_status, order_status):
    alerts = []

    def add(category, subject_id, message, details):
        alerts.append({
            "category": category,
            "subject_id": str(subject_id or "portfolio"),
            "message": message,
            "details": details,
            "source": "LOCAL_PORTFOLIO_RECONCILIATION",
            "external_delivery": False,
            "broker_action": False,
        })

    if position_status["freshness"] == "STALE":
        add("STALE_POSITION_SNAPSHOT", "positions",
            "Broker position information is stale; absence is not evidence of closure.",
            {"section": "positions"})
    elif position_status["freshness"] == "UNAVAILABLE":
        add("POSITION_COLLECTION_UNAVAILABLE", "positions",
            "Broker position collection is unavailable; no closure is inferred.",
            {"reason": position_status.get("reason")})
    if order_status["freshness"] == "STALE":
        add("STALE_WORKING_ORDER_SNAPSHOT", "working_orders",
            "Broker working-order information is stale; missing protection cannot be confirmed.",
            {"section": "working_orders"})
    elif order_status["freshness"] in {"UNAVAILABLE", "PARTIAL"}:
        add("WORKING_ORDER_COLLECTION_INCOMPLETE", "working_orders",
            "Working-order collection is unavailable or partial; no absence is confirmed.",
            {"state": order_status.get("state"), "reason": order_status.get("reason")})

    for row in comparisons:
        owner_id = (
            row.get("owner_position_id")
            or row.get("broker_position_id")
            or (row.get("broker_position") or {}).get("position_id")
        )
        if row["status"] == "AMBIGUOUS":
            add("AMBIGUOUS_POSITION_MATCH", owner_id,
                "Multiple candidate positions prevent a safe reconciliation.",
                {"candidate_owner_position_ids": row.get("candidate_owner_position_ids", [])})
        if position_status["freshness"] in {"FRESH", "PARTIAL"}:
            for field in row.get("conflicting_fields", {}):
                categories = {
                    "quantity": "POSITION_QUANTITY_CONFLICT",
                    "entry_price": "POSITION_ENTRY_PRICE_CONFLICT",
                    "contract_id": "POSITION_CONTRACT_CONFLICT",
                    "account_id": "POSITION_ACCOUNT_CONFLICT",
                    "direction": "POSITION_DIRECTION_CONFLICT",
                }
                add(categories.get(field, "POSITION_IDENTITY_CONFLICT"), owner_id,
                    f"Broker-reported {field.replace('_', ' ')} differs from the owner-entered record.",
                    {"field": field, "broker_position_id": row.get("broker_position_id")})
        if row["status"] == "UNMATCHED" and position_status["complete"]:
            add("BROKER_POSITION_WITHOUT_OWNER_RECORD", row.get("broker_position_id"),
                "A broker-reported position has no unambiguous owner-entered record.",
                {"broker_position_id": row.get("broker_position_id")})
        for level in row.get("protective_levels", {}).values():
            if level.get("status") == "MISSING_CONFIRMED":
                add("CONFIRMED_MISSING_PROTECTIVE_ORDER", owner_id,
                    f"No broker-reported {level['kind']} order was found in the complete fresh collection.",
                    {"kind": level["kind"], "intended_price": level.get("owner_intended_price")})
            elif level.get("status") == "CONFLICT":
                add("PROTECTIVE_ORDER_CONFLICT", owner_id,
                    f"The broker-reported {level['kind']} order differs from the intended level.",
                    {"kind": level["kind"], "broker_reported_prices": level.get("broker_reported_prices"),
                     "broker_reported_quantities": level.get("broker_reported_quantities"),
                     "quantity_matches_remaining": level.get("quantity_matches_remaining"),
                     "intended_price": level.get("owner_intended_price"),
                     "remaining_quantity": (row.get("owner_position") or {}).get("remaining_quantity")})
        if row.get("status") == "OWNER_NOT_IN_COMPLETE_SNAPSHOT":
            add("OWNER_POSITION_NOT_IN_COMPLETE_SNAPSHOT", owner_id,
                "Owner-entered position is absent from the complete fresh broker position collection; it is not automatically closed.",
                {"owner_status": (row.get("owner_position") or {}).get("status")})
        if (position_status["complete"]
                and row.get("status") in {"BROKER_ONLY", "BROKER_REPORTED_UNASSOCIATED"}):
            add("BROKER_POSITION_WITHOUT_OWNER_RECORD", owner_id,
                "A broker-reported position has no unambiguous owner-entered record.",
                {"broker_position_id": row.get("broker_position_id")})
        broker = row.get("broker_position") or row.get("broker_reported") or {}
        if (row.get("owner_position") and position_status["freshness"] == "FRESH"
                and row["owner_position"].get("status") == "OPEN"
                and broker.get("current_price") is not None):
            owner = row["owner_position"]
            try:
                price = Decimal(str(broker["current_price"]))
            except InvalidOperation:
                add("BROKER_PRICE_UNCOMPARABLE", owner.get("position_id"),
                    "Fresh broker-reported price is not numeric; stop/target proximity was not calculated.",
                    {"execution_confirmed": False})
                continue
            if not price.is_finite():
                add("BROKER_PRICE_UNCOMPARABLE", owner.get("position_id"),
                    "Fresh broker-reported price is not finite; stop/target proximity was not calculated.",
                    {"execution_confirmed": False})
                continue
            direction = _normalized_direction(owner.get("side"))
            levels = [
                ("stop", owner.get("latest_advisory_stop") or owner.get("intended_stop_loss")),
                ("target", owner.get("target_price")),
            ]
            for kind, level in levels:
                if level is None:
                    continue
                price_value = Decimal(str(level))
                reached = (
                    price <= price_value if kind == "stop" and direction == "LONG"
                    else price >= price_value if kind == "stop"
                    else price >= price_value if direction == "LONG"
                    else price <= price_value
                )
                if reached:
                    add("PRICE_AT_OR_BEYOND_ADVISORY_LEVEL", owner.get("position_id"),
                        f"Fresh broker-reported price is at or beyond the {kind} level; this does not confirm order execution.",
                        {"kind": kind, "level_price": str(price_value),
                         "execution_confirmed": False})
    unique = {}
    for alert in alerts:
        key = (
            alert["category"], alert["subject_id"],
            json.dumps(alert["details"], sort_keys=True, separators=(",", ":")),
        )
        unique[key] = alert
    return list(unique.values())


def reconcile_portfolio_snapshot(owner_positions, snapshot, *, now=None):
    """Return a read-only, freshness-aware comparison with a PortfolioSnapshotStore view."""
    accounts_status = _snapshot_section_status(snapshot, "accounts", now)
    positions_status = _snapshot_section_status(snapshot, "positions", now)
    orders_status = _snapshot_section_status(snapshot, "working_orders", now)
    broker_account_ids = {
        str(row.get("account_id")) for row in snapshot.get("accounts", {}).get("rows", [])
        if row.get("account_id") is not None
    }
    broker_positions = snapshot.get("positions", {}).get("rows", [])
    broker_orders = snapshot.get("working_orders", {}).get("rows", [])
    raw_comparisons = compare_owner_positions_with_broker(
        owner_positions, broker_positions, broker_orders,
    )
    by_owner = {}
    for item in raw_comparisons:
        if item.get("owner_position_id"):
            by_owner.setdefault(item["owner_position_id"], []).append(item)
        for candidate in item.get("candidate_owner_position_ids", []):
            by_owner.setdefault(candidate, []).append(item)

    owner_rows = []
    for owner in owner_positions:
        matched_items = by_owner.get(owner.get("position_id"), [])
        if len(matched_items) > 1:
            status = "AMBIGUOUS"
            comparison = None
        elif matched_items and matched_items[0]["status"] == "AMBIGUOUS":
            status = "AMBIGUOUS"
            comparison = None
        elif matched_items:
            comparison = matched_items[0]
            status = comparison["status"]
        else:
            comparison = None
            if positions_status["complete"]:
                status = (
                    "OWNER_CLOSED_NOT_BROKER_CONFIRMED"
                    if owner.get("status") == "CLOSED"
                    else "OWNER_NOT_IN_COMPLETE_SNAPSHOT"
                )
            else:
                status = (
                    "NOT_VERIFIED_STALE"
                    if positions_status["freshness"] == "STALE"
                    else "NOT_VERIFIED_UNAVAILABLE"
                    if positions_status["freshness"] == "UNAVAILABLE"
                    else "NOT_VERIFIED_INCOMPLETE_COLLECTION"
                )
        broker = comparison.get("broker_position") if comparison else None
        if broker and status != "AMBIGUOUS":
            if positions_status["freshness"] == "STALE":
                status = "STALE_" + status
            elif positions_status["freshness"] == "UNAVAILABLE":
                status = "UNAVAILABLE_LAST_KNOWN_" + status
        elif (broker and positions_status["freshness"] == "PARTIAL"
              and status == "MATCHED"):
            status = "MATCHED_IN_PARTIAL_COLLECTION"

        associated_orders = []
        order_association_status = orders_status["freshness"]
        if comparison and broker:
            position_id = broker.get("position_id")
            exact = [
                order for order in broker_orders
                if position_id and order.get("position_id") == position_id
            ]
            if exact:
                associated_orders = exact
                order_association_status = "ASSOCIATED_BY_POSITION_ID"
            else:
                account = broker.get("account_id") or owner.get("account_ref")
                instruments = {
                    owner.get("instrument_id"), owner.get("contract_id"),
                    broker.get("instrument_id"), broker.get("contract_id"),
                }
                candidates = [
                    order for order in broker_orders
                    if account and str(order.get("account_id")) == str(account)
                    and order.get("instrument_id") in instruments
                ]
                if len(candidates) and len([
                    item for item in broker_positions
                    if (item.get("account_id") or owner.get("account_ref")) == account
                    and item.get("instrument_id") in instruments
                ]) == 1:
                    associated_orders = candidates
                    order_association_status = "ASSOCIATED_BY_ACCOUNT_AND_INSTRUMENT"
                elif candidates:
                    order_association_status = "AMBIGUOUS"
        elif owner.get("account_ref"):
            candidates = [
                order for order in broker_orders
                if str(order.get("account_id")) == str(owner["account_ref"])
                and order.get("instrument_id") in {
                    owner.get("instrument_id"), owner.get("contract_id"),
                }
            ]
            if len(candidates) and len([
                item for item in owner_positions
                if item.get("account_ref") == owner.get("account_ref")
                and item.get("contract_id") == owner.get("contract_id")
            ]) == 1:
                associated_orders = candidates
                order_association_status = "ASSOCIATED_BY_ACCOUNT_AND_CONTRACT"
            elif candidates:
                order_association_status = "AMBIGUOUS"

        account_scope_verified = bool(
            owner.get("account_ref")
            and str(owner["account_ref"]) in broker_account_ids
            and accounts_status["freshness"] == "FRESH"
        ) or bool(
            broker and broker.get("account_id") is not None
            and owner.get("account_ref") is not None
            and str(broker["account_id"]) == str(owner["account_ref"])
        )
        protective_levels = {
            kind: _protective_level(owner, associated_orders, kind, orders_status)
            for kind in ("stop", "target")
        }
        for level in protective_levels.values():
            if level["status"] == "MISSING_CONFIRMED":
                if not account_scope_verified:
                    level["status"] = "ACCOUNT_SCOPE_UNVERIFIED"
                elif order_association_status == "AMBIGUOUS":
                    level["status"] = "AMBIGUOUS_ASSOCIATION"
        broker_reported = None
        if broker:
            broker_reported = {
                key: broker.get(key) for key in (
                    "position_id", "account_id", "instrument_id", "contract_id",
                    "direction", "quantity", "entry_price", "current_price",
                    "unrealised_pnl", "realised_pnl", "notional_exposure",
                    "margin_allocated", "valuation_at", "retrieved_at",
                )
            }
            broker_reported["price_and_pnl_freshness"] = positions_status["freshness"]
            broker_reported["source"] = snapshot.get("source")
        owner_rows.append({
            "owner_position_id": owner.get("position_id"),
            "status": status,
            "owner_position": owner,
            "match_basis": comparison.get("match_basis") if comparison else None,
            "conflicting_fields": comparison.get("conflicting_fields", {}) if comparison else {},
            "unverified_fields": comparison.get("unverified_fields", []) if comparison else [],
            "broker_position_id": comparison.get("broker_position_id") if comparison else None,
            "broker_reported": broker_reported,
            "working_orders": associated_orders,
            "working_order_association": order_association_status,
            "protective_levels": protective_levels,
            "account_scope_verified": account_scope_verified,
            "automatic_import": False,
            "automatic_overwrite": False,
        })

    broker_rows = []
    for item in raw_comparisons:
        broker = item.get("broker_position") or {}
        if item["status"] == "UNMATCHED":
            status = (
                "BROKER_ONLY"
                if positions_status["complete"]
                else (
                    "STALE_BROKER_REPORTED_UNASSOCIATED"
                    if positions_status["freshness"] == "STALE"
                    else "BROKER_REPORTED_UNASSOCIATED"
                )
            )
        else:
            status = (
                f"{positions_status['freshness']}_" + item["status"]
                if positions_status["freshness"] in {"STALE", "UNAVAILABLE"}
                and item["status"] != "AMBIGUOUS"
                else item["status"]
            )
        broker_rows.append({
            "status": status,
            "broker_position": broker,
            "owner_position_id": item.get("owner_position_id"),
            "candidate_owner_position_ids": item.get("candidate_owner_position_ids", []),
            "conflicting_fields": item.get("conflicting_fields", {}),
            "unverified_fields": item.get("unverified_fields", []),
            "match_basis": item.get("match_basis"),
            "automatic_import": False,
            "automatic_overwrite": False,
        })

    result = {
        "source": snapshot.get("source"),
        "snapshot_state": snapshot.get("connection_state", "UNAVAILABLE"),
        "retrieved_at": snapshot.get("retrieved_at"),
        "last_successful_at": snapshot.get("last_successful_at"),
        "freshness": snapshot.get("freshness", "UNAVAILABLE"),
        "accounts_collection": accounts_status,
        "positions_collection": positions_status,
        "working_orders_collection": orders_status,
        "owner_positions": owner_rows,
        "broker_positions": broker_rows,
        "broker_working_orders": broker_orders,
        "broker_action_available": False,
    }
    result["alerts"] = _position_alerts(
        owner_rows, positions_status, orders_status,
    ) + _position_alerts(broker_rows, positions_status, orders_status)
    return result
