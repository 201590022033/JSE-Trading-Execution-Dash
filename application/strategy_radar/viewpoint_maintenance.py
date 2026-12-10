"""Shared, atomic maintenance handshake for the single ViewPoint owner."""
import json
from pathlib import Path

from application.opportunities.ost_data import atomic_json


MARKER_NAME = "viewpoint-maintenance.json"
SCHEMA = "viewpoint-maintenance-v1"
PHASES = {
    "REQUESTED",
    "RESTARTING",
    "COMPLETED",
    "AUTHENTICATION_REQUIRED",
    "START_FAILED",
    "FAILED_RECOVERY_REQUESTED",
    "FAILED_RECOVERY_STARTED",
    "FAILED_RECOVERY_FAILED",
    "FAILED_RECOVERY_VERIFIED",
}


def read_maintenance_marker(folder):
    path = Path(folder) / MARKER_NAME
    if not path.is_file():
        return None
    value = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(value, dict) or value.get("schema") != SCHEMA
            or value.get("phase") not in PHASES):
        raise ValueError("ViewPoint maintenance marker is invalid")
    return value


def write_maintenance_marker(folder, value):
    if (not isinstance(value, dict) or value.get("schema") != SCHEMA
            or value.get("phase") not in PHASES):
        raise ValueError("ViewPoint maintenance marker is invalid")
    atomic_json(Path(folder) / MARKER_NAME, value)


def request_admission_lock(folder):
    from .viewpoint_export_coord import export_lock

    return export_lock(Path(folder) / "viewpoint-request-admission.lock",
                       timeout_seconds=2)
