"""Isolated SQLite persistence for synthetic Project B replay positions/reports."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3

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
        """)

    def position(self, replay_id):
        connection = self._connect()
        if connection is None:
            return None
        try:
            row = connection.execute(
                "SELECT replay_id,trade_id,recorded_at,reviewed_at,payload_json,payload_sha256 "
                "FROM project_b_positions WHERE replay_id=?", (replay_id,)
            ).fetchone()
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
            rows = connection.execute(
                "SELECT replay_id,trade_id,recorded_at,payload_json,payload_sha256 "
                "FROM project_b_reports ORDER BY recorded_at DESC"
            ).fetchall()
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
