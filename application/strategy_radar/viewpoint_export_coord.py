"""Small, process-safe request protocol for one ViewPoint browser owner.

The browser owner is the existing collector process. Clients only enqueue work;
they must never open a second persistent Edge context for this profile.
"""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import csv
import io
import json
import re
from datetime import datetime, time, timedelta, timezone
from time import monotonic, sleep

from scripts.local_runtime import process_lock

# Keep chart-bar resolution separate from how often the collector asks for a
# fresh export. Five-minute CSVs are retained native evidence. Thirty minutes
# is the owner's current ViewPoint observation and is the configured default
# export/cycle while a native 30-minute receipt is pending.
FUTURES_INSTRUMENT_POLICIES = {
    "ALSI-DEC26.EDM": {
        "allowed_native_intervals": frozenset({5, 30}),
        "interval_evidence": {
            5: "RETAINED_NATIVE_CSV",
            30: "OWNER_OBSERVED_PENDING_NATIVE_RECEIPT",
        },
        "source_interval_minutes": 30,
        "acquisition_cadence_minutes": 30,
    },
    "ALSIMN-DEC26.EDM": {
        "allowed_native_intervals": frozenset({5, 30}),
        "interval_evidence": {
            5: "RETAINED_NATIVE_CSV",
            30: "OWNER_OBSERVED_PENDING_NATIVE_RECEIPT",
        },
        "source_interval_minutes": 30,
        "acquisition_cadence_minutes": 30,
    },
}
FUTURES_IDS = set(FUTURES_INSTRUMENT_POLICIES)  # Exact observed chart codes.
FUTURES_SOURCE_INTERVAL_MINUTES = 30  # Backward-compatible configured default.
SUPPORTED_FUTURES_INTERVALS = frozenset().union(*(
    policy["allowed_native_intervals"]
    for policy in FUTURES_INSTRUMENT_POLICIES.values()
))
AUTO_FUTURES_ORDER = ("ALSI-DEC26.EDM", "ALSIMN-DEC26.EDM")
KINDS = {"equity", "futures", "portfolio"}
REQUEST_ORDER = ("equity", "futures", "portfolio")
MAX_EXPORT_BYTES = 8 * 1024 * 1024
FUTURES_HEADERS = ["Date", "Open", "High", "Low", "Close", "% Change",
                   "% Change vs Average", "Volume"]
MANUAL_PORTFOLIO_REASON = "MANUAL_REFRESH"
PORTFOLIO_QUEUE_LIMIT_SECONDS = 180


def futures_source_interval(contract_id):
    """Return the configured native CSV interval for one exact contract."""
    policy = FUTURES_INSTRUMENT_POLICIES.get(contract_id)
    if policy is None:
        raise ValueError("Unverified futures contract")
    return policy["source_interval_minutes"]


def futures_acquisition_cadence(contract_id):
    """Return export cadence, independent of the native bar interval."""
    policy = FUTURES_INSTRUMENT_POLICIES.get(contract_id)
    if policy is None:
        raise ValueError("Unverified futures contract")
    return policy["acquisition_cadence_minutes"]


def automatic_futures_slot(now_utc, contract_id=None):
    """One pre-open catch-up export, then one request per acquisition cycle.

    The 20-second grace avoids requesting a bar at its exact close. Unknown
    market calendars do not create an automatic export schedule.
    """
    from .intraday_store import SAST, _session
    now = now_utc.astimezone(timezone.utc)
    local = now.astimezone(SAST)
    session_day = _session(local.date())
    if not session_day:
        return None
    local_time = local.time().replace(tzinfo=None)
    if local_time < time(8, 30):
        return 'closed:' + local.date().isoformat()
    if local_time > time(17, 30, 20):
        return None
    completed_start = (now - timedelta(seconds=20)).replace(
        second=0, microsecond=0)
    interval_minutes = (futures_acquisition_cadence(contract_id)
                        if contract_id is not None
                        else FUTURES_SOURCE_INTERVAL_MINUTES)
    completed_start -= timedelta(
        minutes=completed_start.minute % interval_minutes + interval_minutes)
    local_start = completed_start.astimezone(SAST)
    completed_local_time = local_start.time().replace(tzinfo=None)
    if (local_start.date() != local.date()
            or not time(8, 30) <= completed_local_time < time(17, 30)):
        return None
    return f'bar:{interval_minutes}m:' + completed_start.isoformat()


def request_kind(command):
    """Legacy watch requests remain equity requests."""
    if not isinstance(command, dict):
        raise ValueError("ViewPoint request must be an object")
    kind = command.get("kind", "equity")
    if kind not in KINDS:
        raise ValueError("Unknown ViewPoint request kind")
    if kind == "futures":
        contract_id = command.get("contract_id")
        policy = FUTURES_INSTRUMENT_POLICIES.get(contract_id)
        interval = command.get("interval_minutes")
        if (policy is None or type(interval) is not int
                or interval not in policy["allowed_native_intervals"]):
            raise ValueError("Unverified futures contract or interval")
        if "watches" in command:
            raise ValueError("Mixed equity and futures request")
    elif kind == "portfolio":
        if set(command) - {"kind", "auto", "priority_reason", "scheduled_at"}:
            raise ValueError("Portfolio requests cannot carry provider data or actions")
    elif not isinstance(command.get("watches"), list):
        raise ValueError("Equity request has no watch list")
    return kind


def manual_portfolio_expired(command, now):
    if (command.get("kind") != "portfolio"
            or command.get("priority_reason") != MANUAL_PORTFOLIO_REASON):
        return False
    from application.portfolio_snapshot import parse_instant
    requested = parse_instant(command.get("scheduled_at"))
    return (requested is None or not timedelta(0) <= now - requested
            < timedelta(seconds=PORTFOLIO_QUEUE_LIMIT_SECONDS))


def read_portfolio_command(path):
    """Read only the existing portfolio request protocol."""
    if not re.fullmatch(r"[0-9a-f]{32}", path.stem):
        return None
    try:
        command = json.loads(path.read_text(encoding="utf-8"))
        if request_kind(command) == "portfolio":
            return command
    except (OSError, ValueError, TypeError):
        pass
    return None


def pending_portfolio_requests(queue, now):
    for path in queue.glob("*.json"):
        if path.with_suffix(".result").exists():
            continue
        command = read_portfolio_command(path)
        if command is not None and not manual_portfolio_expired(command, now):
            yield path, command


def next_request(queue, previous_kind=None, *, prefer_initial_portfolio=False):
    """Oldest waiting kind wins, alternating after each completed request.

    A continuously arriving equity stream cannot starve futures and vice versa.
    A single browser owner invokes this while holding its profile process lock.
    """
    buckets = {kind: [] for kind in REQUEST_ORDER}
    now = datetime.now(timezone.utc)
    for path in queue.glob("*.json"):
        if not re.fullmatch(r"[0-9a-f]{32}", path.stem) or path.with_suffix(".result").exists():
            continue
        try:
            command = json.loads(path.read_text(encoding="utf-8"))
            kind = request_kind(command)
            if manual_portfolio_expired(command, now):
                continue
            buckets[kind].append((path.stat().st_mtime_ns, path.name, path, command))
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            continue
    morning_priority = [
        item for item in buckets["portfolio"]
        if "MORNING_REPORT" in item[3].get("priority_reason", "")
    ]
    if morning_priority:
        _, _, path, command = min(morning_priority)
        return path, command, "portfolio"
    # A due automated balance read should finish before the first chart action.
    # Resume normal alternation after this one request.
    if prefer_initial_portfolio and previous_kind is None:
        scheduled = [item for item in buckets["portfolio"] if item[3].get("auto") is True]
        if scheduled:
            _, _, path, command = min(scheduled)
            return path, command, "portfolio"
    available = [kind for kind in REQUEST_ORDER if buckets[kind]]
    if not available:
        return None
    if len(available) > 1 and previous_kind in available:
        start = (REQUEST_ORDER.index(previous_kind) + 1) % len(REQUEST_ORDER)
        selected = next(REQUEST_ORDER[(start + offset) % len(REQUEST_ORDER)]
                        for offset in range(len(REQUEST_ORDER))
                        if REQUEST_ORDER[(start + offset) % len(REQUEST_ORDER)] in available)
    else:
        selected = min(available, key=lambda kind: min(buckets[kind])[:2])
    _, _, path, command = min(buckets[selected])
    return path, command, selected


@contextmanager
def export_lock(path, *, timeout_seconds=10):
    """Bounded OS file lock, effective across Python processes on Windows."""
    deadline = monotonic() + timeout_seconds
    while True:
        lock = process_lock(Path(path))
        try:
            lock.__enter__()
            break
        except OSError as exc:
            if monotonic() >= deadline:
                raise TimeoutError("ViewPoint export lock unavailable") from exc
            sleep(0.05)
    try:
        yield
    finally:
        lock.__exit__(None, None, None)


def validate_futures_download(raw, *, contract_id, table_symbol, acquisition_time_utc,
                              interval_minutes=5):
    """Attribute opaque browser downloads by the initiating table and content.

    A CSV cannot prove its symbol by itself: the exact table heading must be
    captured in the same browser action before the download event. No filesystem
    filename or currently focused chart is accepted as identity evidence.
    """
    if contract_id not in FUTURES_IDS or table_symbol != contract_id:
        raise ValueError("Futures table does not match the requested contract")
    if interval_minutes not in SUPPORTED_FUTURES_INTERVALS:
        raise ValueError("Unsupported native futures source interval")
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_EXPORT_BYTES:
        raise ValueError("Futures download is empty or oversized")
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline="")))
    if not rows or list(rows[0]) != FUTURES_HEADERS:
        raise ValueError("Unexpected futures CSV columns")
    from datetime import datetime, timedelta, timezone
    acquisition = datetime.fromisoformat(acquisition_time_utc.replace("Z", "+00:00"))
    if acquisition.utcoffset() is None:
        raise ValueError("Acquisition time needs a timezone")
    stamps = []
    incomplete = []
    for row in rows:
        stamp = row.get("Date", "")
        if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z", stamp):
            raise ValueError("Invalid futures bar timestamp")
        bar = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        if bar.minute % interval_minutes or bar.second or (stamps and bar <= stamps[-1]):
            raise ValueError(f"Duplicate, reversed or non-{interval_minutes}-minute bar")
        if bar + timedelta(minutes=interval_minutes) > acquisition.astimezone(timezone.utc):
            incomplete.append(bar)
        stamps.append(bar)
    if len(incomplete) > 1 or len(incomplete) == len(stamps):
        raise ValueError("Futures export has no trustworthy completed-bar tail")
    return {"contract_id": contract_id, "interval_minutes": interval_minutes,
            "sha256": sha256(raw).hexdigest(), "byte_count": len(raw),
            "source_rows": len(rows), "latest_source_start_utc": stamps[-1].isoformat(),
            "latest_completed_start_utc": stamps[-1 - len(incomplete)].isoformat(),
            "incomplete_source_starts_utc": [stamp.isoformat() for stamp in incomplete],
            "acquired_at_utc": acquisition.astimezone(timezone.utc).isoformat()}
