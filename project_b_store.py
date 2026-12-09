"""Isolated SQLite persistence for Project B replay and owner-entered records."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
from uuid import uuid4

from flask import current_app


class ProjectBStoreConflict(ValueError):
    """An idempotency key was reused for different replay evidence."""


class ProjectBWorkflowConflict(ValueError):
    """A requested replay transition is out of sequence."""


def _utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _sha256(value):
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


_WORKFLOW_STATES = {
    "NEW_SIGNAL": {"ACTIVE"},
    "ENTRY": {"SATISFIED", "INVALIDATED", "CLEAR"},
    "STOP_PROXIMITY": {"NEAR", "CLEAR"},
    "TARGET_PROXIMITY": {"NEAR", "CLEAR"},
    "ADVISORY_STOP": {"UPDATED"},
    "MARKET_DATA": {"STALE", "FRESH"},
    "PORTFOLIO_DATA": {"STALE", "FRESH"},
    "RISK_LIMIT": {"BLOCKED", "WITHIN_LIMIT"},
}
_WORKFLOW_CATEGORIES = {
    ("NEW_SIGNAL", "ACTIVE"): "NEW_DIRECTIONAL_SIGNAL",
    ("ENTRY", "SATISFIED"): "ENTRY_CONDITIONS_SATISFIED",
    ("ENTRY", "INVALIDATED"): "ENTRY_CONDITIONS_INVALIDATED",
    ("ENTRY", "CLEAR"): "ENTRY_CONDITION_STATUS_CLEARED",
    ("STOP_PROXIMITY", "NEAR"): "STOP_PROXIMITY",
    ("STOP_PROXIMITY", "CLEAR"): "STOP_PROXIMITY_CLEARED",
    ("TARGET_PROXIMITY", "NEAR"): "TARGET_PROXIMITY",
    ("TARGET_PROXIMITY", "CLEAR"): "TARGET_PROXIMITY_CLEARED",
    ("ADVISORY_STOP", "UPDATED"): "ADVISORY_TRAILING_STOP_UPDATED",
    ("MARKET_DATA", "STALE"): "STALE_MARKET_DATA",
    ("MARKET_DATA", "FRESH"): "MARKET_DATA_FRESH",
    ("PORTFOLIO_DATA", "STALE"): "STALE_PORTFOLIO_DATA",
    ("PORTFOLIO_DATA", "FRESH"): "PORTFOLIO_DATA_FRESH",
    ("RISK_LIMIT", "BLOCKED"): "RESEARCH_RISK_LIMIT_WARNING",
    ("RISK_LIMIT", "WITHIN_LIMIT"): "RESEARCH_RISK_LIMIT_CLEAR",
}


def _normalize_workflow_condition(data):
    if not isinstance(data, dict):
        raise ValueError("A local workflow condition is required.")
    condition_type = str(data.get("condition_type", "")).strip().upper()
    state = str(data.get("state", "")).strip().upper()
    if condition_type not in _WORKFLOW_STATES or state not in _WORKFLOW_STATES[condition_type]:
        raise ValueError("Unsupported local workflow condition or state.")
    required = ("condition_id", "contract_id", "instrument_id", "source_label")
    values = {}
    limits = {
        "condition_id": 180, "contract_id": 80,
        "instrument_id": 80, "source_label": 120,
    }
    for key in required:
        value = str(data.get(key, "")).strip()
        if not value or len(value) > limits[key]:
            raise ValueError(f"{key} must be present and within its length limit.")
        values[key] = value
    source_timestamp = str(data.get("source_timestamp", "")).strip()
    if len(source_timestamp) > 80:
        raise ValueError("source_timestamp exceeds its length limit.")
    try:
        parsed_timestamp = datetime.fromisoformat(
            source_timestamp.replace("Z", "+00:00"),
        )
    except ValueError:
        raise ValueError("source_timestamp must be an ISO-8601 timestamp.") from None
    if parsed_timestamp.tzinfo is None:
        raise ValueError("source_timestamp must include a timezone.")
    condition_value = str(data.get("condition_value", "")).strip()
    if len(condition_value) > 120:
        raise ValueError("condition_value exceeds its length limit.")
    details = data.get("details") or {}
    if not isinstance(details, dict) or len(_canonical(details)) > 2000:
        raise ValueError("details must be an object no larger than 2000 characters.")
    for key in ("hypothesis_id", "position_id", "direction"):
        if data.get(key) is not None and len(str(data[key])) > 160:
            raise ValueError(f"{key} exceeds its length limit.")
    return {
        **values,
        "condition_type": condition_type,
        "state": state,
        "source_timestamp": parsed_timestamp.astimezone(timezone.utc).isoformat()
        .replace("+00:00", "Z"),
        "condition_value": condition_value,
        "details": details,
        "hypothesis_id": data.get("hypothesis_id"),
        "position_id": data.get("position_id"),
        "direction": data.get("direction"),
        "category": _WORKFLOW_CATEGORIES[(condition_type, state)],
        "delivery": "IN_APP_ONLY",
        "external_notification_sent": False,
        "broker_action": False,
    }


class ProjectBStore:
    """Small append-only store, independent from application and research databases."""

    def __init__(self, path=None):
        configured = path or current_app.config.get("PROJECT_B_STORE_PATH")
        self.path = Path(configured) if configured else (
            Path(current_app.root_path) / "runtime" / "project-b-audit" / "project_b_recovery.sqlite3"
        )

    def _connect(self, *, write=False):
        if write:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            connection = sqlite3.connect(self.path, timeout=10, isolation_level=None)
            connection.execute("PRAGMA foreign_keys=ON")
            return connection
        if not self.path.exists():
            return None
        connection = sqlite3.connect(f"file:{self.path.as_posix()}?mode=ro", uri=True, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA query_only=ON")
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    @staticmethod
    def _ensure_schema(connection):
        connection.executescript("""
            BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS project_b_positions (
                replay_id TEXT PRIMARY KEY,
                trade_id TEXT NOT NULL,
                recorded_at TEXT NOT NULL,
                reviewed_at TEXT,
                payload_json TEXT NOT NULL,
                payload_sha256 TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS project_b_reports (
                replay_id TEXT PRIMARY KEY REFERENCES project_b_positions(replay_id),
                trade_id TEXT NOT NULL,
                recorded_at TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                payload_sha256 TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS project_b_replay_alerts (
                replay_id TEXT PRIMARY KEY,
                recorded_at TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                payload_sha256 TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS project_b_portfolio_alerts (
                alert_id TEXT PRIMARY KEY,
                recorded_at TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                payload_sha256 TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS project_b_workflow_alerts (
                alert_id TEXT PRIMARY KEY,
                condition_key TEXT NOT NULL,
                recorded_at TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                payload_sha256 TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS project_b_workflow_alerts_by_time
                ON project_b_workflow_alerts(recorded_at DESC);
            CREATE TABLE IF NOT EXISTS project_b_workflow_condition_state (
                condition_key TEXT PRIMARY KEY,
                updated_at TEXT NOT NULL,
                state_signature TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                latest_alert_id TEXT
            );
            CREATE TABLE IF NOT EXISTS project_b_reconciliation_reviews (
                review_id TEXT PRIMARY KEY,
                subject_type TEXT NOT NULL,
                subject_id TEXT NOT NULL,
                recorded_at TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                payload_sha256 TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS project_b_manual_positions (
                position_id TEXT PRIMARY KEY,
                recorded_at TEXT NOT NULL,
                account_ref TEXT,
                contract_id TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                payload_sha256 TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS project_b_manual_fills (
                fill_id TEXT PRIMARY KEY,
                position_id TEXT NOT NULL REFERENCES project_b_manual_positions(position_id),
                fill_type TEXT NOT NULL CHECK(fill_type IN ('ENTRY', 'CLOSING')),
                account_ref TEXT,
                broker_fill_reference TEXT,
                execution_timestamp TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity > 0),
                payload_json TEXT NOT NULL,
                payload_sha256 TEXT NOT NULL
            );
            CREATE UNIQUE INDEX IF NOT EXISTS project_b_manual_broker_fill_reference
                ON project_b_manual_fills(COALESCE(account_ref, ''), broker_fill_reference)
                WHERE broker_fill_reference IS NOT NULL AND broker_fill_reference != '';
            CREATE INDEX IF NOT EXISTS project_b_manual_fills_by_position
                ON project_b_manual_fills(position_id, execution_timestamp, fill_id);
            CREATE TABLE IF NOT EXISTS project_b_manual_stop_advisories (
                advisory_id TEXT PRIMARY KEY,
                position_id TEXT NOT NULL REFERENCES project_b_manual_positions(position_id),
                recorded_at TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                payload_sha256 TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS project_b_manual_stops_by_position
                ON project_b_manual_stop_advisories(position_id, recorded_at, advisory_id);
            CREATE TABLE IF NOT EXISTS project_b_manual_risk_scenarios (
                scenario_id TEXT PRIMARY KEY,
                position_id TEXT NOT NULL REFERENCES project_b_manual_positions(position_id),
                recorded_at TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                payload_sha256 TEXT NOT NULL,
                UNIQUE(position_id, payload_sha256)
            );
            COMMIT;
        """)

    def position(self, replay_id):
        connection = self._connect()
        if connection is None:
            return None
        try:
            try:
                row = connection.execute(
                    "SELECT replay_id,trade_id,recorded_at,reviewed_at,payload_json,payload_sha256 "
                    "FROM project_b_positions WHERE replay_id=?", (replay_id,)
                ).fetchone()
            except sqlite3.OperationalError as exc:
                if "no such table: project_b_positions" not in str(exc):
                    raise
                initialized_tables = connection.execute(
                    "SELECT 1 FROM sqlite_master "
                    "WHERE type='table' AND name GLOB 'project_b_*' LIMIT 1"
                ).fetchone()
                if initialized_tables is not None:
                    raise
                return None
            if row is None:
                return None
            packet = json.loads(row["payload_json"])
            return {
                "replay_id": row["replay_id"], "trade_id": row["trade_id"],
                "recorded_at": row["recorded_at"], "reviewed_at": row["reviewed_at"],
                "payload_sha256": row["payload_sha256"], "lifecycle": packet.get("lifecycle"),
            }
        finally:
            connection.close()

    def save_position(self, packet):
        lifecycle = packet.get("lifecycle") or {}
        if packet.get("fixture", {}).get("data_grade") != "SYNTHETIC_REPLAY_FIXTURE" or not lifecycle.get("trade_id"):
            raise ProjectBWorkflowConflict("Only a completed synthetic replay position can be saved.")
        replay_id = packet["replay_id"]
        payload = _canonical(packet)
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        recorded_at = _utc_now()
        connection = self._connect(write=True)
        try:
            self._ensure_schema(connection)
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT trade_id,recorded_at,payload_sha256 FROM project_b_positions WHERE replay_id=?",
                (replay_id,),
            ).fetchone()
            if row:
                if row[0] != lifecycle["trade_id"] or row[2] != digest:
                    raise ProjectBStoreConflict("This replay identity is already stored with different evidence.")
                connection.execute("COMMIT")
                return {"replay_id": replay_id, "trade_id": row[0], "recorded_at": row[1],
                        "payload_sha256": row[2], "duplicate": True}
            connection.execute(
                "INSERT INTO project_b_positions(replay_id,trade_id,recorded_at,payload_json,payload_sha256) "
                "VALUES(?,?,?,?,?)", (replay_id, lifecycle["trade_id"], recorded_at, payload, digest)
            )
            connection.execute("COMMIT")
            return {"replay_id": replay_id, "trade_id": lifecycle["trade_id"],
                    "recorded_at": recorded_at, "payload_sha256": digest, "duplicate": False}
        except Exception:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        finally:
            connection.close()

    def acknowledge_review(self, replay_id):
        connection = self._connect(write=True)
        try:
            self._ensure_schema(connection)
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT trade_id,recorded_at,reviewed_at,payload_sha256 "
                "FROM project_b_positions WHERE replay_id=?", (replay_id,)
            ).fetchone()
            if row is None:
                raise ProjectBWorkflowConflict("Save the simulated position before reviewing it.")
            reviewed_at = row[2] or _utc_now()
            connection.execute(
                "UPDATE project_b_positions SET reviewed_at=? WHERE replay_id=? AND reviewed_at IS NULL",
                (reviewed_at, replay_id),
            )
            connection.execute("COMMIT")
            return {"replay_id": replay_id, "trade_id": row[0], "recorded_at": row[1],
                    "reviewed_at": reviewed_at, "payload_sha256": row[3], "duplicate": row[2] is not None}
        except Exception:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        finally:
            connection.close()

    def save_report(self, packet):
        replay_id = packet["replay_id"]
        lifecycle = packet.get("lifecycle") or {}
        payload = _canonical(packet)
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        recorded_at = _utc_now()
        connection = self._connect(write=True)
        try:
            self._ensure_schema(connection)
            connection.execute("BEGIN IMMEDIATE")
            position = connection.execute(
                "SELECT trade_id,reviewed_at,payload_sha256 FROM project_b_positions WHERE replay_id=?",
                (replay_id,),
            ).fetchone()
            if position is None or position[1] is None:
                raise ProjectBWorkflowConflict("Review the saved simulation before recording its report.")
            if position[0] != lifecycle.get("trade_id") or position[2] != digest:
                raise ProjectBStoreConflict("The report does not match the saved position evidence.")
            existing = connection.execute(
                "SELECT trade_id,recorded_at,payload_sha256 FROM project_b_reports WHERE replay_id=?",
                (replay_id,),
            ).fetchone()
            if existing:
                if existing[0] != lifecycle["trade_id"] or existing[2] != digest:
                    raise ProjectBStoreConflict("This replay identity already has a different report.")
                connection.execute("COMMIT")
                return {"replay_id": replay_id, "trade_id": existing[0], "recorded_at": existing[1],
                        "payload_sha256": existing[2], "duplicate": True}
            connection.execute(
                "INSERT INTO project_b_reports(replay_id,trade_id,recorded_at,payload_json,payload_sha256) "
                "VALUES(?,?,?,?,?)", (replay_id, lifecycle["trade_id"], recorded_at, payload, digest)
            )
            connection.execute("COMMIT")
            return {"replay_id": replay_id, "trade_id": lifecycle["trade_id"],
                    "recorded_at": recorded_at, "payload_sha256": digest, "duplicate": False}
        except Exception:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        finally:
            connection.close()

    def reports(self):
        connection = self._connect()
        if connection is None:
            return []
        try:
            try:
                rows = connection.execute(
                    "SELECT replay_id,trade_id,recorded_at,payload_json,payload_sha256 "
                    "FROM project_b_reports ORDER BY recorded_at DESC"
                ).fetchall()
            except sqlite3.OperationalError as exc:
                if "no such table: project_b_reports" not in str(exc):
                    raise
                initialized_tables = connection.execute(
                    "SELECT 1 FROM sqlite_master "
                    "WHERE type='table' AND name GLOB 'project_b_*' LIMIT 1"
                ).fetchone()
                if initialized_tables is not None:
                    raise
                return []
            result = []
            for row in rows:
                packet = json.loads(row["payload_json"])
                lifecycle = packet.get("lifecycle") or {}
                result.append({
                    "replay_id": row["replay_id"], "trade_id": row["trade_id"],
                    "recorded_at": row["recorded_at"], "payload_sha256": row["payload_sha256"],
                    "instrument_id": packet.get("fixture", {}).get("instrument_id"),
                    "hypothesis": packet.get("hypothesis", {}).get("name"),
                    "side": lifecycle.get("side"), "status": lifecycle.get("status"),
                    "exit_reason": lifecycle.get("exit_reason"), "synthetic_only": True,
                })
            return result
        finally:
            connection.close()

    def record_replay_alert(self, packet):
        fixture = packet.get("fixture") or {}
        hypothesis = packet.get("hypothesis") or {}
        signal = hypothesis.get("signal") or {}
        if fixture.get("data_grade") != "SYNTHETIC_REPLAY_FIXTURE" or fixture.get("data_state") != "SYNTHETIC_REPLAY_ONLY":
            raise ProjectBWorkflowConflict("Only explicitly labelled synthetic replay signals can create this in-app notice.")
        if not signal.get("available") or signal.get("side") not in {"LONG", "SHORT"}:
            raise ProjectBWorkflowConflict("No directional candidate exists for this replay; no notice was recorded.")
        payload = {
            "state": "SYNTHETIC_REPLAY_ONLY",
            "delivery": "IN_APP_ONLY",
            "external_notification_sent": False,
            "broker_action": False,
            "replay_id": packet["replay_id"],
            "instrument_id": fixture.get("instrument_id"),
            "source_id": fixture.get("source_id"),
            "hypothesis_id": hypothesis.get("id"),
            "hypothesis_name": hypothesis.get("name"),
            "signal_side": signal["side"],
            "signal_event_time": signal.get("event_time"),
            "signal_decision_time": signal.get("decision_time"),
            "input_record_ids": list(signal.get("input_record_ids") or []),
        }
        encoded = _canonical(payload)
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        recorded_at = _utc_now()
        connection = self._connect(write=True)
        try:
            self._ensure_schema(connection)
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT recorded_at,payload_sha256 FROM project_b_replay_alerts WHERE replay_id=?",
                (packet["replay_id"],),
            ).fetchone()
            if row:
                if row[1] != digest:
                    raise ProjectBStoreConflict("This replay identity already has different alert evidence.")
                connection.execute("COMMIT")
                return {"replay_id": packet["replay_id"], "recorded_at": row[0],
                        "payload_sha256": row[1], "duplicate": True, "payload": payload}
            connection.execute(
                "INSERT INTO project_b_replay_alerts(replay_id,recorded_at,payload_json,payload_sha256) "
                "VALUES(?,?,?,?)", (packet["replay_id"], recorded_at, encoded, digest)
            )
            connection.execute("COMMIT")
            return {"replay_id": packet["replay_id"], "recorded_at": recorded_at,
                    "payload_sha256": digest, "duplicate": False, "payload": payload}
        except Exception:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        finally:
            connection.close()

    def alerts(self):
        connection = self._connect()
        if connection is None:
            return []
        try:
            exists = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='project_b_replay_alerts'"
            ).fetchone()
            if exists is None:
                return []
            rows = connection.execute(
                "SELECT replay_id,recorded_at,payload_json,payload_sha256 "
                "FROM project_b_replay_alerts ORDER BY recorded_at DESC"
            ).fetchall()
            return [{
                "replay_id": row["replay_id"],
                "recorded_at": row["recorded_at"],
                "payload": json.loads(row["payload_json"]),
                "payload_sha256": row["payload_sha256"],
            } for row in rows]
        finally:
            connection.close()

    def record_portfolio_alerts(self, alerts):
        """Append distinct local reconciliation alerts; never notify externally."""
        receipts = []
        if not alerts:
            return receipts
        connection = self._connect(write=True)
        try:
            self._ensure_schema(connection)
            connection.execute("BEGIN IMMEDIATE")
            for alert in alerts:
                payload = dict(alert)
                encoded = _canonical(payload)
                digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
                alert_id = digest
                recorded_at = _utc_now()
                existing = connection.execute(
                    "SELECT recorded_at,payload_sha256 FROM project_b_portfolio_alerts "
                    "WHERE alert_id=?", (alert_id,),
                ).fetchone()
                duplicate = existing is not None
                if existing is None:
                    connection.execute(
                        "INSERT INTO project_b_portfolio_alerts"
                        "(alert_id,recorded_at,payload_json,payload_sha256) VALUES(?,?,?,?)",
                        (alert_id, recorded_at, encoded, digest),
                    )
                else:
                    recorded_at = existing[0]
                receipts.append({
                    "alert_id": alert_id,
                    "recorded_at": recorded_at,
                    "payload_sha256": digest,
                    "duplicate": duplicate,
                    "payload": payload,
                })
            connection.execute("COMMIT")
            return receipts
        except Exception:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        finally:
            connection.close()

    def portfolio_alerts(self):
        connection = self._connect()
        if connection is None:
            return []
        try:
            exists = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='project_b_portfolio_alerts'"
            ).fetchone()
            if exists is None:
                return []
            rows = connection.execute(
                "SELECT alert_id,recorded_at,payload_json,payload_sha256 "
                "FROM project_b_portfolio_alerts ORDER BY recorded_at DESC"
            ).fetchall()
            return [{
                "alert_id": row["alert_id"],
                "recorded_at": row["recorded_at"],
                "payload": json.loads(row["payload_json"]),
                "payload_sha256": row["payload_sha256"],
            } for row in rows]
        finally:
            connection.close()

    def record_workflow_condition(self, data):
        payload = _normalize_workflow_condition(data)
        condition_key = _sha256({
            "condition_type": payload["condition_type"],
            "contract_id": payload["contract_id"],
            "condition_id": payload["condition_id"],
        })
        state_signature = (
            payload["state"] + "\0" + payload["condition_value"]
        )
        recorded_at = _utc_now()
        emitted = payload["state"] not in {
            "CLEAR", "FRESH", "WITHIN_LIMIT",
        }
        connection = self._connect(write=True)
        try:
            self._ensure_schema(connection)
            connection.execute("BEGIN IMMEDIATE")
            current = connection.execute(
                "SELECT state_signature,latest_alert_id FROM "
                "project_b_workflow_condition_state WHERE condition_key=?",
                (condition_key,),
            ).fetchone()
            if current is not None and current[0] == state_signature:
                connection.execute("COMMIT")
                return {
                    "condition_key": condition_key,
                    "category": payload["category"],
                    "state": payload["state"],
                    "active": emitted,
                    "duplicate": True,
                    "alert_id": current[1],
                    "payload": payload,
                }

            alert_id = None
            duplicate_alert = False
            if emitted:
                alert_id = _sha256({
                    "condition_key": condition_key,
                    "state_signature": state_signature,
                    "source_timestamp": payload["source_timestamp"],
                    "details": payload["details"],
                })
                encoded = _canonical(payload)
                insertion = connection.execute(
                    "INSERT OR IGNORE INTO project_b_workflow_alerts "
                    "(alert_id,condition_key,recorded_at,payload_json,payload_sha256) "
                    "VALUES(?,?,?,?,?)",
                    (alert_id, condition_key, recorded_at, encoded, _sha256(payload)),
                )
                duplicate_alert = insertion.rowcount == 0
            encoded = _canonical(payload)
            connection.execute(
                "INSERT INTO project_b_workflow_condition_state "
                "(condition_key,updated_at,state_signature,payload_json,latest_alert_id) "
                "VALUES(?,?,?,?,?) ON CONFLICT(condition_key) DO UPDATE SET "
                "updated_at=excluded.updated_at,state_signature=excluded.state_signature,"
                "payload_json=excluded.payload_json,latest_alert_id=excluded.latest_alert_id",
                (condition_key, recorded_at, state_signature, encoded, alert_id),
            )
            connection.execute("COMMIT")
            return {
                "condition_key": condition_key,
                "category": payload["category"],
                "state": payload["state"],
                "active": emitted,
                "duplicate": duplicate_alert,
                "alert_id": alert_id,
                "payload": payload,
            }
        except Exception:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        finally:
            connection.close()

    def workflow_alerts(self):
        connection = self._connect()
        if connection is None:
            return []
        try:
            exists = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' "
                "AND name='project_b_workflow_alerts'"
            ).fetchone()
            if exists is None:
                return []
            rows = connection.execute(
                "SELECT alert_id,recorded_at,payload_json,payload_sha256 "
                "FROM project_b_workflow_alerts ORDER BY recorded_at DESC LIMIT 100"
            ).fetchall()
            return [{
                "alert_id": row["alert_id"],
                "recorded_at": row["recorded_at"],
                "payload": json.loads(row["payload_json"]),
                "payload_sha256": row["payload_sha256"],
            } for row in rows]
        finally:
            connection.close()

    def workflow_conditions(self):
        connection = self._connect()
        if connection is None:
            return []
        try:
            exists = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' "
                "AND name='project_b_workflow_condition_state'"
            ).fetchone()
            if exists is None:
                return []
            rows = connection.execute(
                "SELECT condition_key,updated_at,payload_json,latest_alert_id "
                "FROM project_b_workflow_condition_state ORDER BY updated_at DESC LIMIT 100"
            ).fetchall()
            return [{
                "condition_key": row["condition_key"],
                "updated_at": row["updated_at"],
                "latest_alert_id": row["latest_alert_id"],
                "payload": json.loads(row["payload_json"]),
            } for row in rows]
        finally:
            connection.close()

    def record_reconciliation_review(self, data):
        from project_b_manual_positions import normalize_reconciliation_review

        payload = normalize_reconciliation_review(data)
        encoded = _canonical(payload)
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        review_id = _sha256({
            "subject_type": payload["subject_type"],
            "subject_id": payload["subject_id"],
            "alert_ids": payload["alert_ids"],
            "notes": payload["notes"],
        })
        connection = self._connect(write=True)
        try:
            self._ensure_schema(connection)
            connection.execute("BEGIN IMMEDIATE")
            for alert_id in payload["alert_ids"]:
                row = connection.execute(
                    "SELECT payload_json FROM project_b_portfolio_alerts WHERE alert_id=?",
                    (alert_id,),
                ).fetchone()
                if row is None:
                    raise ProjectBStoreConflict(
                        "A selected reconciliation alert is no longer available; no review was recorded."
                    )
                alert = json.loads(row[0])
                if str(alert.get("subject_id")) != payload["subject_id"]:
                    raise ProjectBStoreConflict(
                        "The selected alert belongs to a different subject; no review was recorded."
                    )
            if payload["subject_type"] == "OWNER_POSITION":
                owner = connection.execute(
                    "SELECT 1 FROM project_b_manual_positions WHERE position_id=?",
                    (payload["subject_id"],),
                ).fetchone()
                if owner is None:
                    raise ProjectBStoreConflict(
                        "The owner-entered position does not exist; no review was recorded."
                    )
            existing = connection.execute(
                "SELECT recorded_at,payload_json,payload_sha256 FROM project_b_reconciliation_reviews "
                "WHERE review_id=?", (review_id,),
            ).fetchone()
            duplicate = existing is not None
            if existing:
                recorded_at = existing[0]
                payload = json.loads(existing[1])
                digest = existing[2]
                encoded = existing[1]
            else:
                recorded_at = payload["recorded_at"]
            if existing is None:
                connection.execute(
                    "INSERT INTO project_b_reconciliation_reviews"
                    "(review_id,subject_type,subject_id,recorded_at,payload_json,payload_sha256) "
                    "VALUES(?,?,?,?,?,?)",
                    (review_id, payload["subject_type"], payload["subject_id"],
                     recorded_at, encoded, digest),
                )
            connection.execute("COMMIT")
            return {
                "review_id": review_id,
                "subject_type": payload["subject_type"],
                "subject_id": payload["subject_id"],
                "recorded_at": recorded_at,
                "payload_sha256": digest,
                "duplicate": duplicate,
                "payload": payload,
            }
        except Exception:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        finally:
            connection.close()

    def reconciliation_reviews(self, subject_ids=()):
        connection = self._connect()
        if connection is None or not subject_ids:
            if connection is not None:
                connection.close()
            return []
        try:
            placeholders = ",".join("?" for _ in subject_ids)
            rows = connection.execute(
                "SELECT review_id,subject_type,subject_id,recorded_at,payload_json,payload_sha256 "
                f"FROM project_b_reconciliation_reviews WHERE subject_id IN ({placeholders}) "
                "ORDER BY recorded_at,review_id",
                tuple(subject_ids),
            ).fetchall()
            return [{
                "review_id": row["review_id"],
                "subject_type": row["subject_type"],
                "subject_id": row["subject_id"],
                "recorded_at": row["recorded_at"],
                "payload": json.loads(row["payload_json"]),
                "payload_sha256": row["payload_sha256"],
            } for row in rows]
        finally:
            connection.close()

    def _manual_position_from_connection(self, connection, position_id):
        row = connection.execute(
            "SELECT position_id,recorded_at,payload_json,payload_sha256 "
            "FROM project_b_manual_positions WHERE position_id=?",
            (position_id,),
        ).fetchone()
        if row is None:
            return None
        position = json.loads(row["payload_json"] if isinstance(row, sqlite3.Row) else row[2])
        fills = connection.execute(
            "SELECT fill_id,payload_json,payload_sha256 FROM project_b_manual_fills "
            "WHERE position_id=? ORDER BY execution_timestamp,fill_id",
            (position_id,),
        ).fetchall()
        advisories = connection.execute(
            "SELECT advisory_id,recorded_at,payload_json,payload_sha256 "
            "FROM project_b_manual_stop_advisories WHERE position_id=? "
            "ORDER BY recorded_at,advisory_id",
            (position_id,),
        ).fetchall()
        risks = connection.execute(
            "SELECT scenario_id,recorded_at,payload_json,payload_sha256 "
            "FROM project_b_manual_risk_scenarios WHERE position_id=? "
            "ORDER BY recorded_at,scenario_id",
            (position_id,),
        ).fetchall()
        fill_events = []
        for item in fills:
            payload = json.loads(item["payload_json"] if isinstance(item, sqlite3.Row) else item[1])
            payload.update(
                fill_id=item["fill_id"] if isinstance(item, sqlite3.Row) else item[0],
                payload_sha256=item["payload_sha256"] if isinstance(item, sqlite3.Row) else item[2],
            )
            fill_events.append(payload)
        stop_events = []
        for item in advisories:
            payload = json.loads(item["payload_json"] if isinstance(item, sqlite3.Row) else item[2])
            payload.update(
                advisory_id=item["advisory_id"] if isinstance(item, sqlite3.Row) else item[0],
                recorded_at=item["recorded_at"] if isinstance(item, sqlite3.Row) else item[1],
                payload_sha256=item["payload_sha256"] if isinstance(item, sqlite3.Row) else item[3],
            )
            stop_events.append(payload)
        risk_events = []
        for item in risks:
            payload = json.loads(item["payload_json"] if isinstance(item, sqlite3.Row) else item[2])
            payload.update(
                scenario_id=item["scenario_id"] if isinstance(item, sqlite3.Row) else item[0],
                recorded_at=item["recorded_at"] if isinstance(item, sqlite3.Row) else item[1],
                payload_sha256=item["payload_sha256"] if isinstance(item, sqlite3.Row) else item[3],
            )
            risk_events.append(payload)
        from project_b_manual_positions import summarize_owner_position

        result = summarize_owner_position(position, fill_events, stop_events, risk_events)
        result.update(
            position_id=row["position_id"] if isinstance(row, sqlite3.Row) else row[0],
            recorded_at=row["recorded_at"] if isinstance(row, sqlite3.Row) else row[1],
            payload_sha256=row["payload_sha256"] if isinstance(row, sqlite3.Row) else row[3],
        )
        return result

    def manual_positions(self):
        connection = self._connect()
        if connection is None:
            return []
        try:
            exists = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='project_b_manual_positions'"
            ).fetchone()
            if exists is None:
                return []
            rows = connection.execute(
                "SELECT position_id FROM project_b_manual_positions ORDER BY recorded_at DESC,position_id"
            ).fetchall()
            return [
                self._manual_position_from_connection(connection, row["position_id"])
                for row in rows
            ]
        finally:
            connection.close()

    def manual_position(self, position_id):
        connection = self._connect()
        if connection is None:
            return None
        try:
            exists = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='project_b_manual_positions'"
            ).fetchone()
            if exists is None:
                return None
            return self._manual_position_from_connection(connection, position_id)
        finally:
            connection.close()

    def record_owner_entry(self, data):
        from project_b_manual_positions import normalize_owner_entry

        position = normalize_owner_entry(data)
        entry_fill = {
            "fill_type": "ENTRY",
            "quantity": position["quantity"],
            "price": position["executed_entry_price"],
            "execution_timestamp": position["execution_timestamp"],
            "broker_fill_reference": position["broker_fill_reference"],
            "actual_transaction_costs_zar": position["actual_transaction_costs_zar"],
            "notes": position["notes"],
            "source_class": "OWNER_ENTERED",
            "broker_confirmation": "NOT_INDEPENDENTLY_VERIFIED",
        }
        identity = {
            key: position[key] for key in (
                "account_ref", "contract_id", "side", "quantity",
                "executed_entry_price", "execution_timestamp", "broker_fill_reference",
            )
        }
        fill_id = _sha256({"kind": "ENTRY", **identity})
        position_payload = _canonical(position)
        position_digest = hashlib.sha256(position_payload.encode("utf-8")).hexdigest()
        fill_payload = _canonical(entry_fill)
        fill_digest = hashlib.sha256(fill_payload.encode("utf-8")).hexdigest()
        recorded_at = _utc_now()
        position_id = str(uuid4())
        connection = self._connect(write=True)
        try:
            self._ensure_schema(connection)
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                "SELECT position_id,payload_sha256 FROM project_b_manual_fills WHERE fill_id=?",
                (fill_id,),
            ).fetchone()
            if existing:
                existing_position = connection.execute(
                    "SELECT payload_sha256 FROM project_b_manual_positions WHERE position_id=?",
                    (existing[0],),
                ).fetchone()
                if existing_position is None or existing_position[0] != position_digest:
                    raise ProjectBStoreConflict(
                        "This apparent entry fill already exists with different details; no position was changed."
                    )
                saved_position = self._manual_position_from_connection(connection, existing[0])
                connection.execute("COMMIT")
                return {
                    "position_id": existing[0],
                    "recorded_at": saved_position["recorded_at"],
                    "duplicate": True,
                    "source_class": "OWNER_ENTERED",
                    "broker_confirmation": "NOT_INDEPENDENTLY_VERIFIED",
                    "position": saved_position,
                }
            if position["broker_fill_reference"]:
                reference = connection.execute(
                    "SELECT fill_id FROM project_b_manual_fills "
                    "WHERE COALESCE(account_ref,'')=COALESCE(?,'') AND broker_fill_reference=?",
                    (position["account_ref"], position["broker_fill_reference"]),
                ).fetchone()
                if reference:
                    raise ProjectBStoreConflict(
                        "This broker fill reference is already attached to another owner-entered fill."
                    )
            connection.execute(
                "INSERT INTO project_b_manual_positions "
                "(position_id,recorded_at,account_ref,contract_id,payload_json,payload_sha256) "
                "VALUES(?,?,?,?,?,?)",
                (
                    position_id, recorded_at, position["account_ref"],
                    position["contract_id"], position_payload, position_digest,
                ),
            )
            connection.execute(
                "INSERT INTO project_b_manual_fills "
                "(fill_id,position_id,fill_type,account_ref,broker_fill_reference,"
                "execution_timestamp,quantity,payload_json,payload_sha256) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (
                    fill_id, position_id, "ENTRY", position["account_ref"],
                    position["broker_fill_reference"], position["execution_timestamp"],
                    position["quantity"], fill_payload, fill_digest,
                ),
            )
            saved_position = self._manual_position_from_connection(connection, position_id)
            connection.execute("COMMIT")
            return {
                "position_id": position_id,
                "recorded_at": recorded_at,
                "duplicate": False,
                "source_class": "OWNER_ENTERED",
                "broker_confirmation": "NOT_INDEPENDENTLY_VERIFIED",
                "position": saved_position,
            }
        except Exception:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        finally:
            connection.close()

    def record_manual_closing_fill(self, position_id, data):
        from project_b_manual_positions import normalize_closing_fill

        connection = self._connect(write=True)
        try:
            self._ensure_schema(connection)
            connection.execute("BEGIN IMMEDIATE")
            current = self._manual_position_from_connection(connection, position_id)
            if current is None:
                raise ProjectBWorkflowConflict("No owner-entered position exists for this closing fill.")
            fill = normalize_closing_fill(data, current, check_sequence=False)
            identity = {
                key: fill[key] for key in (
                    "quantity", "price", "execution_timestamp", "broker_fill_reference",
                )
            }
            fill_id = _sha256({"kind": "CLOSING", "position_id": position_id, **identity})
            fill_payload = _canonical(fill)
            fill_digest = hashlib.sha256(fill_payload.encode("utf-8")).hexdigest()
            existing = connection.execute(
                "SELECT payload_sha256 FROM project_b_manual_fills WHERE fill_id=?",
                (fill_id,),
            ).fetchone()
            if existing:
                if existing[0] != fill_digest:
                    raise ProjectBStoreConflict(
                        "This closing-fill identity already exists with different details; no position was changed."
                    )
                saved_position = self._manual_position_from_connection(connection, position_id)
                connection.execute("COMMIT")
                return {
                    "position_id": position_id,
                    "fill_id": fill_id,
                    "duplicate": True,
                    "position": saved_position,
                }
            if fill["broker_fill_reference"]:
                reference = connection.execute(
                    "SELECT fill_id FROM project_b_manual_fills "
                    "WHERE COALESCE(account_ref,'')=COALESCE(?,'') AND broker_fill_reference=?",
                    (current["account_ref"], fill["broker_fill_reference"]),
                ).fetchone()
                if reference:
                    raise ProjectBStoreConflict(
                        "This broker fill reference is already attached to another owner-entered fill."
                    )
            fill = normalize_closing_fill(data, current, check_sequence=True)
            fill_payload = _canonical(fill)
            fill_digest = hashlib.sha256(fill_payload.encode("utf-8")).hexdigest()
            connection.execute(
                "INSERT INTO project_b_manual_fills "
                "(fill_id,position_id,fill_type,account_ref,broker_fill_reference,"
                "execution_timestamp,quantity,payload_json,payload_sha256) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (
                    fill_id, position_id, "CLOSING", current["account_ref"],
                    fill["broker_fill_reference"], fill["execution_timestamp"],
                    fill["quantity"], fill_payload, fill_digest,
                ),
            )
            saved_position = self._manual_position_from_connection(connection, position_id)
            connection.execute("COMMIT")
            return {
                "position_id": position_id,
                "fill_id": fill_id,
                "duplicate": False,
                "position": saved_position,
            }
        except Exception:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        finally:
            connection.close()

    def record_advisory_stop(self, position_id, data):
        from project_b_manual_positions import normalize_advisory_stop

        connection = self._connect(write=True)
        try:
            self._ensure_schema(connection)
            connection.execute("BEGIN IMMEDIATE")
            current = self._manual_position_from_connection(connection, position_id)
            if current is None:
                raise ProjectBWorkflowConflict("No owner-entered position exists for this advisory stop.")
            payload = normalize_advisory_stop(data, current)
            encoded = _canonical(payload)
            digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
            advisory_id = str(uuid4())
            connection.execute(
                "INSERT INTO project_b_manual_stop_advisories "
                "(advisory_id,position_id,recorded_at,payload_json,payload_sha256) "
                "VALUES(?,?,?,?,?)",
                (advisory_id, position_id, payload["recorded_at"], encoded, digest),
            )
            saved_position = self._manual_position_from_connection(connection, position_id)
            connection.execute("COMMIT")
            return {
                "position_id": position_id,
                "advisory_id": advisory_id,
                "duplicate": False,
                "broker_order_changed": False,
                "position": saved_position,
            }
        except Exception:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        finally:
            connection.close()

    def record_manual_risk_scenario(self, position_id, data):
        from project_b_research_risk import calculate_reconciled_fill_risk

        connection = self._connect(write=True)
        try:
            self._ensure_schema(connection)
            connection.execute("BEGIN IMMEDIATE")
            position = self._manual_position_from_connection(connection, position_id)
            if position is None:
                raise ProjectBWorkflowConflict("No owner-entered position exists for this risk scenario.")
            result = calculate_reconciled_fill_risk(position, data)
            if result["status"] == "UNAVAILABLE":
                connection.execute("COMMIT")
                return {"position_id": position_id, "saved": False, "result": result}
            payload = {
                "scenario_inputs": data,
                "result": result,
                "source_class": "OWNER_SUPPLIED_RESEARCH_ASSUMPTIONS",
                "broker_terms_verified": False,
            }
            encoded = _canonical(payload)
            digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
            existing = connection.execute(
                "SELECT scenario_id,recorded_at FROM project_b_manual_risk_scenarios "
                "WHERE position_id=? AND payload_sha256=?",
                (position_id, digest),
            ).fetchone()
            if existing:
                connection.execute("COMMIT")
                return {
                    "position_id": position_id,
                    "scenario_id": existing[0],
                    "recorded_at": existing[1],
                    "duplicate": True,
                    "saved": True,
                    "result": result,
                }
            scenario_id = str(uuid4())
            recorded_at = _utc_now()
            connection.execute(
                "INSERT INTO project_b_manual_risk_scenarios "
                "(scenario_id,position_id,recorded_at,payload_json,payload_sha256) "
                "VALUES(?,?,?,?,?)",
                (scenario_id, position_id, recorded_at, encoded, digest),
            )
            connection.execute("COMMIT")
            return {
                "position_id": position_id,
                "scenario_id": scenario_id,
                "recorded_at": recorded_at,
                "duplicate": False,
                "saved": True,
                "result": result,
            }
        except Exception:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        finally:
            connection.close()
