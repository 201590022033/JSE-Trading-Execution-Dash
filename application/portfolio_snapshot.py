"""Private, read-only broker portfolio snapshot shared by dashboard and report."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_PATH = ROOT / "runtime" / "portfolio" / "snapshot.json"
OST_SNAPSHOT_PATH = ROOT / "runtime" / "portfolio" / "ost-snapshot.json"
SCHEMA_VERSION = 1
FRESH_SECONDS = 300
VIEWPOINT_SOURCE = "Standard Bank ViewPoint"
OST_SOURCE = "Standard Bank OST"

ACCOUNT_FIELDS = (
    "total_portfolio_value", "account_balance", "account_equity", "cash_balance",
    "available_funds", "buying_power", "margin_used", "available_margin",
    "initial_margin_requirement", "unrealised_pnl", "realised_pnl", "daily_pnl",
    "total_pnl", "jset_cash_balance", "derivatives_initial_margin",
    "daily_derivatives_pnl", "total_cash", "available_trading_funds",
    "available_before_auto_close_out",
)
POSITION_FIELDS = (
    "position_id", "account_id", "instrument_id", "instrument_name",
    "instrument_type", "contract_id", "contract_expiry", "direction",
    "quantity", "entry_price", "current_price", "market_value", "notional_exposure",
    "unrealised_pnl", "realised_pnl", "currency", "price_unit", "opened_at",
    "status", "margin_allocated", "valuation_at", "retrieved_at",
    "pending_quantity", "unit_cost", "total_cost", "previous_close_or_mtm",
    "current_or_bid_price", "current_value", "daily_price_change",
    "daily_change_percent", "daily_pnl", "total_price_change",
    "total_change_percent", "total_pnl", "initial_margin",
    "portfolio_weight_percent", "expiry_label", "current_price_basis",
)
ORDER_FIELDS = (
    "order_id", "account_id", "instrument_id", "instrument_name", "order_type",
    "direction", "quantity", "trigger_price", "limit_price", "status",
    "updated_at", "position_id",
)
SECTIONS = ("accounts", "positions", "working_orders")


def normalize_account_identity(value):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(value))).casefold()


def portfolio_account_key(value):
    return "SB-" + sha256(normalize_account_identity(value).encode("utf-8")).hexdigest()[:16]


def ost_account_key(number):
    """Use the original OST numeric identity, preserving leading zeroes."""
    return "OST-" + sha256(number.encode("utf-8")).hexdigest()[:16]


def ost_account_matches(target, account_id, label):
    """Bind a configured number.label to both parts of OST's number - label."""
    if not isinstance(target, str) or not target or not isinstance(label, str):
        return False
    if not isinstance(account_id, str) or not re.fullmatch(r"OST-[0-9a-f]{16}", account_id):
        return False
    number, separator, suffix = target.partition(".")
    if separator and number.isdecimal():
        if not suffix or account_id != ost_account_key(number):
            return False
        target = suffix
    return normalize_account_identity(label) == normalize_account_identity(target)


def _verified_ost_snapshot(snapshot, target):
    accounts = snapshot["accounts"]["rows"]
    account_id = snapshot.get("account_id")
    return (snapshot.get("account_verified") is True and len(accounts) == 1
            and ost_account_matches(target, account_id, accounts[0].get("account_label"))
            and all(row.get("account_id") == account_id
                    for section in SECTIONS for row in snapshot[section]["rows"]))


def _portfolio_target_settings(snapshot_path):
    path = Path(snapshot_path).with_name("target.json")
    try:
        settings = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return None, None
    except (OSError, UnicodeError, ValueError) as exc:
        raise ValueError("PORTFOLIO_TARGET_INVALID") from exc
    value = settings.get("portfolio_id") if isinstance(settings, dict) else None
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{2,79}", value):
        raise ValueError("PORTFOLIO_TARGET_INVALID")
    return value, settings


def portfolio_target(snapshot_path):
    """Read the locally configured, exact broker portfolio ID without logging it."""
    return _portfolio_target_settings(snapshot_path)[0]


def ost_portfolio_target(snapshot_path):
    """Read the target and optional private pin from the same configuration."""
    target, settings = _portfolio_target_settings(snapshot_path)
    if settings is None:
        return None, None
    pin = settings.get("ost_label_sha256")
    if pin is not None and (not isinstance(pin, str) or not re.fullmatch(r"[0-9a-f]{64}", pin)):
        raise ValueError("PORTFOLIO_TARGET_INVALID")
    return target, pin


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


def validate_snapshot(value, *, expected_source=VIEWPOINT_SOURCE):
    if not isinstance(value, dict) or value.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("Unsupported portfolio snapshot schema")
    if value.get("source") != expected_source:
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
        result[section] = {**item, "rows": cleaned}
    return result


def empty_snapshot(now=None, reason="PORTFOLIO_NOT_COLLECTED", *, source=VIEWPOINT_SOURCE):
    now = now or datetime.now(timezone.utc)
    stamp = now.astimezone(timezone.utc).isoformat()
    return {
        "schema_version": SCHEMA_VERSION,
        "source": source,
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


def _snapshot_account_id(snapshot):
    explicit = snapshot.get("account_id")
    if isinstance(explicit, str) and explicit:
        return explicit
    account_ids = {row["account_id"] for row in snapshot.get("accounts", {}).get("rows", [])
                   if isinstance(row.get("account_id"), str) and row["account_id"]}
    return next(iter(account_ids)) if len(account_ids) == 1 else None


def merge_observation(previous, observed, *, attempted_at=None,
                      source=VIEWPOINT_SOURCE):
    """Replace the verified sections and retain only same-account historical rows."""
    previous = validate_snapshot(previous, expected_source=source)
    if not isinstance(observed, dict):
        raise ValueError("Portfolio observation must be an object")
    observed_at = parse_instant(observed.get("retrieved_at"))
    if observed_at is None:
        raise ValueError("Portfolio observation needs a retrieval timestamp")
    attempted = (attempted_at or observed_at).astimezone(timezone.utc).isoformat()
    account_id = _snapshot_account_id(observed)
    verified = observed.get("account_verified") is True
    if verified and (not account_id or any(
        row.get("account_id") != account_id
        for section in SECTIONS for row in observed.get(section, {}).get("rows", [])
    )):
        raise ValueError("PORTFOLIO_ACCOUNT_NOT_VERIFIED")
    same_account = (account_id is not None and account_id == _snapshot_account_id(previous)
                    and (not verified or previous.get("account_verified") is True))
    result = dict(previous if same_account else empty_snapshot(observed_at, source=source))
    result.update(
        schema_version=SCHEMA_VERSION,
        source=source,
        retrieved_at=observed_at.isoformat(),
        last_attempted_at=attempted,
        connection_state=observed.get("connection_state", "UNAVAILABLE"),
        reason=observed.get("reason"),
    )
    if account_id is not None:
        result.update(account_id=account_id, account_verified=verified)
    updated_any = False
    for section in SECTIONS:
        current = observed.get(section) or {}
        state = current.get("state")
        current_rows = current.get("rows", [])
        prior = result[section]
        if state == "AVAILABLE" or (state == "PARTIAL" and current_rows and not verified):
            result[section] = {
                "state": state,
                "reason": current.get("reason"),
                "retrieved_at": observed_at.isoformat(),
                "last_successful_at": observed_at.isoformat(),
                "rows": current_rows,
            }
            updated_any = True
        else:
            retained_rows = prior["rows"]
            if section == "accounts" and verified and not retained_rows and current_rows:
                # The exact account can be shown while its balances await a
                # complete observation. Other incomplete data stays unpublished.
                identity_fields = {"account_id", "account_label", "account_type", "currency"}
                retained_rows = [{key: value for key, value in row.items()
                                  if key in identity_fields} for row in current_rows]
            result[section] = {
                **prior, "state": "PARTIAL" if state == "PARTIAL" else "UNAVAILABLE",
                "reason": current.get("reason") or "NOT_COLLECTED",
                "rows": retained_rows,
            }
    if updated_any:
        result["last_successful_at"] = observed_at.isoformat()
        result["freshness"] = freshness(result)
    else:
        result["freshness"] = "STALE" if result.get("last_successful_at") else "UNAVAILABLE"
    return validate_snapshot(result, expected_source=source)


class PortfolioSnapshotStore:
    def __init__(self, path=None, *, source=VIEWPOINT_SOURCE, target_path=None):
        self.path = Path(path) if path is not None else SNAPSHOT_PATH
        self.source = source
        self.target_path = Path(target_path) if target_path is not None else None

    def read(self):
        snapshot, reason = self._read_saved()
        return snapshot if snapshot is not None else empty_snapshot(reason=reason, source=self.source)

    def _read_saved(self):
        """Distinguish an actual collector receipt from a seed for the next write."""
        try:
            value = json.loads(self.path.read_text(encoding="utf-8"))
            snapshot = validate_snapshot(value, expected_source=self.source)
        except FileNotFoundError:
            return None, "PORTFOLIO_NOT_COLLECTED"
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
            return None, "SNAPSHOT_INVALID"
        try:
            target = portfolio_target(self.target_path or self.path)
        except ValueError:
            return None, "PORTFOLIO_TARGET_INVALID"
        has_data = (snapshot.get("last_successful_at") or
                    any(snapshot[section]["rows"] for section in SECTIONS))
        if self.source == VIEWPOINT_SOURCE and target and has_data:
            account_id = portfolio_account_key(target)
            if (snapshot.get("account_verified") is not True
                    or snapshot.get("account_id") != account_id
                    or any(row.get("account_id") != account_id
                           for section in SECTIONS for row in snapshot[section]["rows"])):
                return None, "PORTFOLIO_ACCOUNT_NOT_VERIFIED"
        elif self.source == OST_SOURCE and has_data:
            if not _verified_ost_snapshot(snapshot, target):
                reason = ("PORTFOLIO_TARGET_NOT_CONFIGURED" if target is None
                          else "PORTFOLIO_ACCOUNT_NOT_VERIFIED")
                return None, reason
        return snapshot, None

    def write(self, snapshot):
        value = validate_snapshot(snapshot, expected_source=self.source)
        if self.source == OST_SOURCE:
            has_data = (value.get("last_successful_at") or
                        any(value[section]["rows"] for section in SECTIONS))
            if has_data:
                expected = portfolio_target(self.target_path or self.path)
                if not _verified_ost_snapshot(value, expected):
                    raise ValueError("PORTFOLIO_ACCOUNT_NOT_VERIFIED")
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
        value, reason = self._read_saved()
        if value is None:
            value = empty_snapshot(reason=reason, source=self.source)
            value.update(last_attempted_at=None, retrieved_at=None)
        elif value.get("reason") == "PORTFOLIO_NOT_COLLECTED" and not value.get("last_successful_at"):
            value.update(last_attempted_at=None, retrieved_at=None)
        now = now or datetime.now(timezone.utc)
        value["freshness"] = (
            "STALE" if value.get("last_successful_at") and value.get("connection_state") != "AVAILABLE"
            else freshness(value, now)
        )
        for section in SECTIONS:
            item = value.get(section, {})
            item["freshness"] = (
                "STALE" if item.get("last_successful_at") and item.get("state") != "AVAILABLE"
                else freshness({"last_successful_at": item.get("last_successful_at")}, now)
            )
        # Re-reading a static Portfolio page advances the collection clock only.
        # A dated valuation from that same table bounds both balances and positions.
        if self.source == OST_SOURCE and value["accounts"]["rows"]:
            valuation = value["accounts"]["rows"][0].get("valuation_at")
            if valuation is not None:
                valuation_state = freshness({"last_successful_at": valuation}, now)
                for item in (value, value["accounts"], value["positions"]):
                    if item["freshness"] == "FRESH":
                        item["freshness"] = valuation_state
        return value
