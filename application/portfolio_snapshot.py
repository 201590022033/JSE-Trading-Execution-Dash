"""Private, read-only broker portfolio snapshot shared by dashboard and report."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_PATH = ROOT / "runtime" / "portfolio" / "snapshot.json"
SCHEMA_VERSION = 1
FRESH_SECONDS = 300

ACCOUNT_FIELDS = (
    "total_portfolio_value", "account_balance", "account_equity", "cash_balance",
    "available_funds", "buying_power", "margin_used", "available_margin",
    "initial_margin_requirement", "unrealised_pnl", "realised_pnl", "daily_pnl",
    "total_pnl",
)
POSITION_FIELDS = (
    "position_id", "account_id", "instrument_id", "instrument_name",
    "instrument_type", "contract_id", "contract_expiry", "direction",
    "quantity", "entry_price", "current_price", "market_value", "notional_exposure",
    "unrealised_pnl", "realised_pnl", "currency", "price_unit", "opened_at",
    "status", "margin_allocated", "valuation_at", "retrieved_at",
)
ORDER_FIELDS = (
    "order_id", "account_id", "instrument_id", "instrument_name", "order_type",
    "direction", "quantity", "trigger_price", "limit_price", "status",
    "updated_at", "position_id",
)
SECTIONS = ("accounts", "positions", "working_orders")


def parse_instant(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _json_value(value):
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float) and value == value and abs(value) != float("inf"):
        return value
    return None


def validate_snapshot(value):
    if not isinstance(value, dict) or value.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("Unsupported portfolio snapshot schema")
    if value.get("source") != "Standard Bank ViewPoint":
        raise ValueError("Unrecognized portfolio source")
    for field in ("retrieved_at", "last_attempted_at"):
        if parse_instant(value.get(field)) is None:
            raise ValueError("Portfolio timestamps must be timezone-aware")
    result = dict(value)
    if parse_instant(result.get("last_successful_at")) is None and result.get("last_successful_at") is not None:
        raise ValueError("Invalid last successful portfolio timestamp")
    for section in SECTIONS:
        item = result.get(section)
        if not isinstance(item, dict) or item.get("state") not in {"AVAILABLE", "PARTIAL", "UNAVAILABLE"}:
            raise ValueError("Invalid portfolio section")
        rows = item.get("rows", [])
        if not isinstance(rows, list):
            raise ValueError("Portfolio rows must be a list")
        allowed = {
            "accounts": set(ACCOUNT_FIELDS) | {
                "account_id", "account_label", "account_type", "currency",
                "valuation_at", "retrieved_at",
            },
            "positions": set(POSITION_FIELDS),
            "working_orders": set(ORDER_FIELDS),
        }[section]
        cleaned = []
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError("Portfolio row must be an object")
            cleaned.append({key: _json_value(val) for key, val in row.items() if key in allowed})
        item["rows"] = cleaned
    return result


def empty_snapshot(now=None, reason="PORTFOLIO_NOT_COLLECTED"):
    now = now or datetime.now(timezone.utc)
    stamp = now.astimezone(timezone.utc).isoformat()
    return {
        "schema_version": SCHEMA_VERSION,
        "source": "Standard Bank ViewPoint",
        "retrieved_at": stamp,
        "last_attempted_at": stamp,
        "last_successful_at": None,
        "connection_state": "UNAVAILABLE",
        "freshness": "UNAVAILABLE",
        "reason": reason,
        "accounts": {"state": "UNAVAILABLE", "reason": reason, "rows": []},
        "positions": {"state": "UNAVAILABLE", "reason": "POSITIONS_NOT_COLLECTED", "rows": []},
        "working_orders": {"state": "UNAVAILABLE", "reason": "WORKING_ORDERS_NOT_COLLECTED", "rows": []},
    }


def freshness(snapshot, now=None):
    if not isinstance(snapshot, dict):
        return "UNAVAILABLE"
    success = parse_instant(snapshot.get("last_successful_at"))
    if success is None:
        return "UNAVAILABLE"
    now = now or datetime.now(timezone.utc)
    age = now.astimezone(timezone.utc) - success
    if age < timedelta(0):
        return "UNAVAILABLE"
    return "FRESH" if age <= timedelta(seconds=FRESH_SECONDS) else "STALE"


def merge_observation(previous, observed, *, attempted_at=None):
    """Replace only sections actually read; keep other last-known rows explicit."""
    previous = validate_snapshot(previous)
    if not isinstance(observed, dict):
        raise ValueError("Portfolio observation must be an object")
    observed_at = parse_instant(observed.get("retrieved_at"))
    if observed_at is None:
        raise ValueError("Portfolio observation needs a retrieval timestamp")
    attempted = (attempted_at or observed_at).astimezone(timezone.utc).isoformat()
    result = dict(previous)
    result.update(
        schema_version=SCHEMA_VERSION,
        source="Standard Bank ViewPoint",
        retrieved_at=attempted,
        last_attempted_at=attempted,
        connection_state=observed.get("connection_state", "UNAVAILABLE"),
        reason=observed.get("reason"),
    )
    updated_any = False
    for section in SECTIONS:
        current = observed.get(section) or {}
        state = current.get("state")
        if state in {"AVAILABLE", "PARTIAL"}:
            result[section] = {
                "state": state,
                "reason": current.get("reason"),
                "retrieved_at": observed_at.isoformat(),
                "last_successful_at": observed_at.isoformat(),
                "rows": current.get("rows", []),
            }
            updated_any = True
        elif section not in result or not result[section].get("rows"):
            result[section] = {
                "state": "UNAVAILABLE", "reason": current.get("reason") or "NOT_COLLECTED",
                "retrieved_at": attempted, "last_successful_at": None, "rows": [],
            }
        else:
            result[section] = dict(result[section])
            result[section].update(state="UNAVAILABLE", reason=current.get("reason") or "NOT_COLLECTED")
    if updated_any:
        result["last_successful_at"] = observed_at.isoformat()
        result["freshness"] = freshness(result)
    else:
        result["freshness"] = "STALE" if result.get("last_successful_at") else "UNAVAILABLE"
    return validate_snapshot(result)


class PortfolioSnapshotStore:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else SNAPSHOT_PATH

    def read(self):
        try:
            value = json.loads(self.path.read_text(encoding="utf-8"))
            return validate_snapshot(value)
        except FileNotFoundError:
            return empty_snapshot()
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
            return empty_snapshot(reason="SNAPSHOT_INVALID")

    def write(self, snapshot):
        value = validate_snapshot(snapshot)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(prefix=".portfolio-", suffix=".tmp", dir=self.path.parent)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
                json.dump(value, stream, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        return value

    def record_attempt(self, *, now=None, reason):
        stamp = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat()
        previous = self.read()
        previous["last_attempted_at"] = stamp
        previous["retrieved_at"] = stamp
        previous["connection_state"] = "UNAVAILABLE"
        previous["freshness"] = "STALE" if previous.get("last_successful_at") else "UNAVAILABLE"
        previous["reason"] = reason
        for section in SECTIONS:
            item = previous.get(section, {})
            if item.get("last_successful_at") or item.get("rows"):
                item["state"] = "UNAVAILABLE"
                item["reason"] = reason
        return self.write(previous)

    def report_status(self, now=None):
        value = self.read()
        value["freshness"] = (
            "STALE" if value.get("last_successful_at") and value.get("connection_state") != "AVAILABLE"
            else freshness(value, now)
        )
        for section in SECTIONS:
            item = value.get(section, {})
            item["freshness"] = (
                "STALE" if item.get("last_successful_at") and item.get("state") == "UNAVAILABLE"
                else freshness({"last_successful_at": item.get("last_successful_at")}, now)
            )
        return value
