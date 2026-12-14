"""Submit and inspect a bounded OST read through the serialized browser owner."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
from uuid import uuid4

from application.opportunities.ost_data import atomic_json
from application.portfolio_snapshot import parse_instant
from .viewpoint_export_coord import (
    MANUAL_PORTFOLIO_REASON, PORTFOLIO_QUEUE_LIMIT_SECONDS,
    manual_portfolio_expired, pending_portfolio_requests, read_portfolio_command,
)
from .viewpoint_maintenance import request_admission_lock
from .viewpoint_supervisor import MAX_START_ATTEMPTS_PER_DAY, failed_collector_recovery_status


PORTFOLIO_RETRY_SECONDS = 30
_MAINTENANCE_PHASES = {
    "REQUESTED", "RESTARTING", "FAILED_RECOVERY_REQUESTED", "FAILED_RECOVERY_STARTED",
}
_VERIFIED_SESSIONS = {
    "PANEL_VERIFIED": "VIEWPOINT_PANEL_VERIFIED_AT_STARTUP",
    "OST_SESSION_VERIFIED": "OST_SESSION_VERIFIED_AT_STARTUP",
}


def _queue(root):
    return Path(root) / "runtime/local-swing-data/strategy-radar/viewpoint-requests"


def _read_result(path):
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def _receipt(state, result, *, request_id):
    sections = ("accounts", "positions", "working_orders")
    reason = result.get("reason")
    if not isinstance(reason, str) or not re.fullmatch("[A-Z0-9_]{1,64}", reason):
        reason = None
    if state == "AVAILABLE":
        outcome = "PARTIAL" if any(result.get(section) in {"PARTIAL", "UNAVAILABLE"}
                                   for section in sections) else "CAPTURED"
    else:
        outcome = "PARTIAL" if state == "PARTIAL" else "FAILED"
    return {"state": outcome, "request_id": request_id, "reason": reason}


def portfolio_refresh_status(root, request_id, *, now=None):
    if not re.fullmatch("[0-9a-f]{32}", request_id):
        return {"state": "NOT_FOUND"}
    queue = _queue(root)
    request = queue / f"{request_id}.json"
    auto = _read_result(queue / "portfolio-auto-status.json") or {}
    if auto.get("last_request_id") == request_id:
        sections = auto.get("last_sections")
        result = dict(sections) if isinstance(sections, dict) else {}
        result["reason"] = auto.get("last_error")
        return _receipt(auto.get("last_result"), result, request_id=request_id)
    command = read_portfolio_command(request)
    if command is None:
        return {"state": "NOT_FOUND"}
    result = _read_result(request.with_suffix(".result"))
    if result is not None:
        return _receipt(result.get("state"), result, request_id=request_id)
    now = now or datetime.now(timezone.utc)
    scheduled = parse_instant(command.get("scheduled_at"))
    if (scheduled is None or not timedelta(0) <= now - scheduled
            < timedelta(seconds=PORTFOLIO_QUEUE_LIMIT_SECONDS)):
        return {"state": "EXPIRED", "request_id": request_id}
    return {"state": "QUEUED", "request_id": request_id}


def portfolio_collector_status(root, *, now=None):
    """Expose the same prerequisites for dashboard status and queue admission."""
    now = now or datetime.now(timezone.utc)
    collector = failed_collector_recovery_status(root, now=now)
    deadline = parse_instant(collector.get("edge_attach_deadline_utc"))
    if deadline is not None:
        if deadline <= now:
            return {"state": "EDGE_CONNECTION_TIMED_OUT"}
        if collector.get("edge_attach_owner") != "RUNNING":
            return {"state": "COLLECTOR_UNAVAILABLE"}
        return {"state": "COLLECTOR_STARTING", "deadline_utc": deadline.isoformat()}
    status = {"state": _collector_state(collector)}
    attempts = collector.get("automatic_attempts_today")
    if (collector.get("state") == "EXITED" and type(attempts) is int
            and attempts >= MAX_START_ATTEMPTS_PER_DAY):
        status["automatic_limit_reached"] = True
    return status


def _collector_state(collector):
    authentication = collector.get("broker_authentication_state")
    if authentication in {"AUTHENTICATION_REQUIRED", "AUTHENTICATION_PENDING"}:
        return "AUTHENTICATION_REQUIRED"
    if collector.get("state") == "STARTING":
        return "COLLECTOR_STARTING"
    if collector.get("state") in {"CDP_CONTEXT_SPLIT", "CDP_BROKER_TAB_AMBIGUOUS"}:
        return "BROKER_TABS_AMBIGUOUS"
    if collector.get("state") in {"CDP_BROKER_TAB_NOT_FOUND", "BROKER_TAB_PENDING"}:
        return "BROKER_TAB_PENDING"
    if collector.get("exit_reason") == "ATTACHED_BROKER_CONTEXT_LOST" and collector.get(
            "maintenance_phase") not in _MAINTENANCE_PHASES:
        return "BROKER_CONTEXT_LOST"
    if collector.get("maintenance_phase") in _MAINTENANCE_PHASES:
        return "COLLECTOR_MAINTENANCE"
    expected_auth = _VERIFIED_SESSIONS.get(collector.get("state"))
    if expected_auth and collector.get("heartbeat") == "FRESH" and authentication == expected_auth:
        return "READY"
    if collector.get("last_supervisor_state") == "CDP_BROWSER_UNAVAILABLE":
        return "EDGE_CONNECTION_UNAVAILABLE"
    if collector.get("error_type") == "CDP_ATTACH_TIMEOUT":
        return "EDGE_CONNECTION_TIMED_OUT"
    if collector.get("exit_reason") in {"CDP_CONTEXT_SPLIT", "CDP_BROKER_TAB_AMBIGUOUS"}:
        return "BROKER_TABS_AMBIGUOUS"
    if collector.get("exit_reason") == "CDP_BROKER_TAB_NOT_FOUND":
        return "BROKER_TAB_UNAVAILABLE"
    return "COLLECTOR_UNAVAILABLE"


def request_portfolio_refresh(root, *, now=None):
    queue = _queue(root)
    now = now or datetime.now(timezone.utc)
    if not queue.is_dir():
        return {"state": "COLLECTOR_UNAVAILABLE"}
    try:
        with request_admission_lock(queue.parent):
            state = portfolio_collector_status(root, now=now)["state"]
            if state != "READY":
                return {"state": state}
            pending = next(pending_portfolio_requests(queue, now), None)
            if pending is not None:
                path, command = pending
                if parse_instant(command.get("scheduled_at")) is None:
                    return {"state": "COLLECTOR_BUSY"}
                return {"state": "QUEUED", "request_id": path.stem, "coalesced": True}

            previous = []
            for path in queue.glob("*.json"):
                command = read_portfolio_command(path)
                if command and command.get("priority_reason") == MANUAL_PORTFOLIO_REASON:
                    scheduled = parse_instant(command.get("scheduled_at"))
                    if scheduled is not None and timedelta(0) <= now - scheduled < timedelta(
                            seconds=PORTFOLIO_RETRY_SECONDS):
                        return {"state": "RATE_LIMITED", "retry_after": PORTFOLIO_RETRY_SECONDS}
                    if path.with_suffix(".result").is_file() or manual_portfolio_expired(command, now):
                        previous.append(path)
            request_id = uuid4().hex
            atomic_json(queue / f"{request_id}.json", {
                "kind": "portfolio", "priority_reason": MANUAL_PORTFOLIO_REASON,
                "scheduled_at": now.isoformat(),
            })
            for path in previous:
                try:
                    path.unlink(missing_ok=True)
                    path.with_suffix(".result").unlink(missing_ok=True)
                except OSError:
                    pass  # An old receipt does not change the new admission result.
            return {"state": "QUEUED", "request_id": request_id, "coalesced": False}
    except (OSError, TypeError, ValueError, TimeoutError):
        return {"state": "COLLECTOR_BUSY"}
