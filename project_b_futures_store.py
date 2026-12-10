"""Isolated, append-only persistence for verified Project B futures captures.

Reads are strictly read-only. The only write entry point is the explicit
ingestion function used by the local CLI or an authorized development task.
This store is separate from swing data and synthetic Project B positions.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
from zoneinfo import ZoneInfo

from flask import current_app, has_app_context


SAST = ZoneInfo("Africa/Johannesburg")
SUPPORTED_SOURCE_INTERVALS = frozenset({5, 30})


class ProjectBFuturesStoreError(RuntimeError):
    """Stored futures evidence failed identity or integrity validation."""


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _zulu(value):
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("A futures bar timestamp must include a timezone.")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


class ProjectBFuturesStore:
    """Store raw verified captures and normalized source rows in isolated SQLite."""

    def __init__(self, path=None):
        configured = path
        if configured is None and has_app_context():
            configured = current_app.config.get("PROJECT_B_FUTURES_STORE_PATH")
        self.path = Path(configured) if configured else (
            Path(__file__).resolve().parent / "runtime" / "project-b-audit" / "project_b_futures.sqlite3"
        )

    def _connect(self, *, write=False):
        if write:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            connection = sqlite3.connect(self.path, timeout=10, isolation_level=None)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys=ON")
            return connection
        if not self.path.is_file():
            return None
        connection = sqlite3.connect(f"file:{self.path.as_posix()}?mode=ro", uri=True, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA query_only=ON")
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    @staticmethod
    def _ensure_schema(connection):
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS futures_source_captures (
                source_sha256 TEXT PRIMARY KEY,
                instrument_id TEXT NOT NULL,
                contract_id TEXT NOT NULL,
                expiry_date TEXT,
                source_id TEXT NOT NULL,
                interval_minutes INTEGER NOT NULL,
                byte_count INTEGER NOT NULL,
                source_rows INTEGER NOT NULL,
                eligible_rows INTEGER NOT NULL,
                market_data_status TEXT NOT NULL,
                audit_recovered_at TEXT,
                source_file_created_at TEXT,
                source_file_last_write_at TEXT,
                ingested_at_utc TEXT NOT NULL,
                raw_csv BLOB NOT NULL,
                provenance_json TEXT NOT NULL,
                source_metadata_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS futures_source_bars (
                source_sha256 TEXT NOT NULL REFERENCES futures_source_captures(source_sha256),
                source_row_number INTEGER NOT NULL,
                instrument_id TEXT NOT NULL,
                contract_id TEXT NOT NULL,
                expiry_date TEXT,
                interval_minutes INTEGER NOT NULL,
                interval_start_utc TEXT NOT NULL,
                interval_end_utc TEXT NOT NULL,
                open_source_units TEXT NOT NULL,
                high_source_units TEXT NOT NULL,
                low_source_units TEXT NOT NULL,
                close_source_units TEXT NOT NULL,
                volume_source_units TEXT NOT NULL,
                eligible_for_replay INTEGER NOT NULL CHECK (eligible_for_replay IN (0, 1)),
                completion_state TEXT NOT NULL,
                raw_row_json TEXT NOT NULL,
                PRIMARY KEY (source_sha256, source_row_number)
            );
            CREATE INDEX IF NOT EXISTS idx_futures_bars_contract_time
                ON futures_source_bars(instrument_id, contract_id, interval_start_utc);
            CREATE INDEX IF NOT EXISTS idx_futures_capture_identity
                ON futures_source_captures(instrument_id, contract_id, ingested_at_utc);
            PRAGMA user_version=1;
        """)

    def ingest_capture(self, *, raw_bytes, provenance, metadata, rows):
        """Explicit append-only write. Re-imports of identical bytes are idempotent.

        Changed source bytes produce a different SHA-256 and are kept as a
        separate capture, retaining same-time rows as source revisions.
        """
        raw_bytes = bytes(raw_bytes)
        digest = hashlib.sha256(raw_bytes).hexdigest()
        if metadata.get("sha256") != digest or metadata.get("byte_count") != len(raw_bytes):
            raise ValueError("Capture metadata does not match the supplied source bytes.")
        required = ("instrument_id", "contract_id", "source_id", "interval_minutes", "market_data_status")
        if any(not metadata.get(key) for key in required):
            raise ValueError("Futures capture identity or interval metadata is incomplete.")
        if (isinstance(metadata["interval_minutes"], bool)
                or not isinstance(metadata["interval_minutes"], int)
                or metadata["interval_minutes"] not in SUPPORTED_SOURCE_INTERVALS):
            raise ValueError("Futures capture interval is unsupported.")
        rows = tuple(rows)
        if len(rows) != int(metadata.get("source_rows", -1)):
            raise ValueError("Parsed row count does not match the capture metadata.")
        if sum(bool(row.get("eligible")) for row in rows) != int(metadata.get("eligible_rows", -1)):
            raise ValueError("Eligible futures row count does not match the capture metadata.")
        previous_start = None
        for row in rows:
            start, end = row["start"], row["end"]
            interval_minutes = int(metadata["interval_minutes"])
            utc_start = start.astimezone(timezone.utc) if start.utcoffset() is not None else None
            if (utc_start is None or end.utcoffset() is None
                    or end <= start or (end - start).total_seconds() != int(metadata["interval_minutes"]) * 60
                    or utc_start.minute % interval_minutes or utc_start.second or utc_start.microsecond
                    or previous_start is not None and start <= previous_start):
                raise ValueError("Futures rows must have ordered, complete, timezone-aware intervals.")
            previous_start = start
        if provenance.get("sha256") not in (None, digest):
            raise ValueError("Source provenance hash conflicts with the supplied bytes.")
        for key in ("instrument_id", "contract_id", "interval_minutes"):
            if provenance.get(key) is not None and provenance[key] != metadata[key]:
                raise ValueError(f"Source provenance {key} conflicts with the capture identity.")

        source_metadata = {
            key: metadata.get(key) for key in (
                "data_state", "instrument_id", "contract_id", "expiry_date", "source_id",
                "interval_minutes",
                "source_timezone", "display_timezone", "source_timestamp_semantics",
                "availability_semantics", "volume_semantics", "price_units", "market_data_status",
                "session_calendar_version", "data_grade", "execution_ready", "source_rows",
                "eligible_rows", "outside_session_rows", "incomplete_rows", "zero_volume_rows",
                "eligibility_cutoff_utc", "eligibility_clock_basis", "same_session_gaps",
            )
        }
        ingested_at = _utc_now()
        connection = self._connect(write=True)
        try:
            self._ensure_schema(connection)
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                "SELECT raw_csv, instrument_id, contract_id, expiry_date, source_id, "
                "interval_minutes, market_data_status, ingested_at_utc "
                "FROM futures_source_captures WHERE source_sha256=?",
                (digest,),
            ).fetchone()
            if existing:
                if (bytes(existing["raw_csv"]) != raw_bytes
                        or existing["instrument_id"] != metadata["instrument_id"]
                        or existing["contract_id"] != metadata["contract_id"]
                        or existing["expiry_date"] != metadata.get("expiry_date")
                        or existing["source_id"] != metadata["source_id"]
                        or existing["interval_minutes"] != int(metadata["interval_minutes"])
                        or existing["market_data_status"] != metadata["market_data_status"]):
                    raise ProjectBFuturesStoreError("A source hash is already stored with conflicting content or identity.")
                count = connection.execute(
                    "SELECT COUNT(*) FROM futures_source_bars WHERE source_sha256=?", (digest,)
                ).fetchone()[0]
                connection.execute("COMMIT")
                return {"source_sha256": digest, "duplicate": True, "source_rows": count,
                        "ingested_at_utc": existing["ingested_at_utc"]}

            connection.execute("""
                INSERT INTO futures_source_captures (
                    source_sha256, instrument_id, contract_id, expiry_date, source_id,
                    interval_minutes, byte_count, source_rows, eligible_rows, market_data_status,
                    audit_recovered_at, source_file_created_at, source_file_last_write_at,
                    ingested_at_utc, raw_csv, provenance_json, source_metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                digest, metadata["instrument_id"], metadata["contract_id"], metadata.get("expiry_date"),
                metadata["source_id"], int(metadata["interval_minutes"]), len(raw_bytes), len(rows),
                int(metadata.get("eligible_rows", 0)), metadata["market_data_status"],
                provenance.get("recovered_into_audit_workspace_at"), provenance.get("source_file_created_at"),
                provenance.get("source_file_last_write_at"), ingested_at, sqlite3.Binary(raw_bytes),
                _canonical(provenance), _canonical(source_metadata),
            ))
            for row in rows:
                prices = row["prices"]
                connection.execute("""
                    INSERT INTO futures_source_bars (
                        source_sha256, source_row_number, instrument_id, contract_id, expiry_date,
                        interval_minutes, interval_start_utc, interval_end_utc,
                        open_source_units, high_source_units, low_source_units, close_source_units,
                        volume_source_units, eligible_for_replay, completion_state, raw_row_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    digest, int(row["source_row_number"]), metadata["instrument_id"], metadata["contract_id"],
                    metadata.get("expiry_date"), int(metadata["interval_minutes"]), _zulu(row["start"]),
                    _zulu(row["end"]), str(prices["open"]), str(prices["high"]), str(prices["low"]),
                    str(prices["close"]), str(row["volume"]), int(bool(row["eligible"])),
                    ("INCOMPLETE_AT_ACQUISITION" if row.get("incomplete_at_acquisition") else
                     "HISTORICAL_EXPORT_ROW; original publication clock unverified"), _canonical(row["raw"]),
                ))
            connection.execute("COMMIT")
        except Exception:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        finally:
            connection.close()
        return {"source_sha256": digest, "duplicate": False, "source_rows": len(rows),
                "eligible_rows": int(metadata.get("eligible_rows", 0)), "ingested_at_utc": ingested_at}

    def latest_capture(self, instrument_id, contract_id, *, interval_minutes=None):
        """Read one explicit contract; never roll into another expiry implicitly."""
        if not isinstance(contract_id, str) or not contract_id.strip():
            raise ValueError("An explicit futures contract ID is required.")
        if interval_minutes is not None and interval_minutes not in SUPPORTED_SOURCE_INTERVALS:
            raise ValueError("Unsupported retained futures source interval.")
        connection = self._connect(write=False)
        if connection is None:
            return None
        try:
            row = connection.execute("""
                SELECT captures.* FROM futures_source_captures AS captures
                JOIN (
                    SELECT source_sha256, MAX(interval_end_utc) AS latest_eligible_end
                    FROM futures_source_bars WHERE eligible_for_replay=1
                    GROUP BY source_sha256
                ) AS eligible ON eligible.source_sha256=captures.source_sha256
                WHERE captures.instrument_id=? AND captures.contract_id=?
                  AND (? IS NULL OR captures.interval_minutes=?)
                ORDER BY eligible.latest_eligible_end DESC,
                         captures.ingested_at_utc DESC, captures.source_sha256 DESC
                LIMIT 1
            """, (instrument_id, contract_id, interval_minutes,
                  interval_minutes)).fetchone()
            if row is None:
                return None
            raw = bytes(row["raw_csv"])
            digest = hashlib.sha256(raw).hexdigest()
            if digest != row["source_sha256"] or len(raw) != row["byte_count"]:
                raise ProjectBFuturesStoreError("Stored futures capture failed its SHA-256 or byte-count check.")
            try:
                provenance = json.loads(row["provenance_json"])
                metadata = json.loads(row["source_metadata_json"])
            except (TypeError, json.JSONDecodeError) as exc:
                raise ProjectBFuturesStoreError("Stored futures provenance is invalid.") from exc
            if (metadata.get("instrument_id") != instrument_id
                    or metadata.get("contract_id") != row["contract_id"]
                    or metadata.get("expiry_date") != row["expiry_date"]
                    or metadata.get("source_id") != row["source_id"]
                    or metadata.get("interval_minutes", row["interval_minutes"])
                    != row["interval_minutes"]):
                raise ProjectBFuturesStoreError("Stored futures capture identity is inconsistent.")
            stored_bars = connection.execute("""
                SELECT source_row_number, instrument_id, contract_id, expiry_date,
                       interval_minutes, interval_start_utc, interval_end_utc,
                       open_source_units, high_source_units, low_source_units,
                       close_source_units, volume_source_units, eligible_for_replay
                FROM futures_source_bars WHERE source_sha256=? ORDER BY source_row_number
            """, (digest,)).fetchall()
            eligible_count = sum(int(bar["eligible_for_replay"]) for bar in stored_bars)
            if len(stored_bars) != row["source_rows"] or eligible_count != row["eligible_rows"]:
                raise ProjectBFuturesStoreError("Stored normalized futures rows do not reconcile to the capture receipt.")
            if any(bar["instrument_id"] != instrument_id or bar["contract_id"] != row["contract_id"]
                   or bar["expiry_date"] != row["expiry_date"]
                   or bar["interval_minutes"] != row["interval_minutes"] for bar in stored_bars):
                raise ProjectBFuturesStoreError("Stored normalized futures rows have mixed source identities.")
            ingested = datetime.fromisoformat(row["ingested_at_utc"].replace("Z", "+00:00"))
            return {
                "raw_bytes": raw,
                "provenance": provenance,
                "metadata": metadata,
                "source_sha256": digest,
                "ingested_at_utc": row["ingested_at_utc"],
                "ingested_at_sast": ingested.astimezone(SAST).isoformat(timespec="microseconds"),
                "source_rows": row["source_rows"],
                "eligible_rows": row["eligible_rows"],
                "normalized_rows": [dict(bar) for bar in stored_bars],
            }
        finally:
            connection.close()

    def retained_captures(self, instrument_id, contract_id):
        """Read every retained version for one exact instrument and contract."""
        if not isinstance(contract_id, str) or not contract_id.strip():
            raise ValueError("An explicit futures contract ID is required.")
        connection = self._connect(write=False)
        if connection is None:
            return ()
        try:
            captures = connection.execute("""
                SELECT * FROM futures_source_captures
                WHERE instrument_id=? AND contract_id=?
                ORDER BY ingested_at_utc, source_sha256
            """, (instrument_id, contract_id)).fetchall()
            result = []
            for row in captures:
                raw = bytes(row["raw_csv"])
                digest = hashlib.sha256(raw).hexdigest()
                if digest != row["source_sha256"] or len(raw) != row["byte_count"]:
                    raise ProjectBFuturesStoreError(
                        "A retained futures capture failed its SHA-256 or byte-count check.")
                try:
                    provenance = json.loads(row["provenance_json"])
                    metadata = json.loads(row["source_metadata_json"])
                except (TypeError, json.JSONDecodeError) as exc:
                    raise ProjectBFuturesStoreError(
                        "A retained futures capture has invalid provenance.") from exc
                if not isinstance(provenance, dict) or not isinstance(metadata, dict):
                    raise ProjectBFuturesStoreError(
                        "A retained futures capture has invalid provenance.")
                if (metadata.get("instrument_id") != instrument_id
                        or metadata.get("contract_id") != row["contract_id"]
                        or metadata.get("expiry_date") != row["expiry_date"]
                        or metadata.get("source_id") != row["source_id"]
                        or row["interval_minutes"] not in SUPPORTED_SOURCE_INTERVALS
                        or metadata.get("interval_minutes", row["interval_minutes"])
                        != row["interval_minutes"]):
                    raise ProjectBFuturesStoreError(
                        "A retained futures capture has inconsistent identity.")
                stored_bars = connection.execute("""
                    SELECT source_row_number, instrument_id, contract_id, expiry_date,
                           interval_minutes, interval_start_utc, interval_end_utc,
                           open_source_units, high_source_units, low_source_units,
                           close_source_units, volume_source_units, eligible_for_replay
                    FROM futures_source_bars WHERE source_sha256=? ORDER BY source_row_number
                """, (digest,)).fetchall()
                eligible_count = sum(int(bar["eligible_for_replay"]) for bar in stored_bars)
                if len(stored_bars) != row["source_rows"] or eligible_count != row["eligible_rows"]:
                    raise ProjectBFuturesStoreError(
                        "Retained normalized rows do not reconcile to their source receipt.")
                if any(bar["instrument_id"] != instrument_id
                       or bar["contract_id"] != row["contract_id"]
                       or bar["expiry_date"] != row["expiry_date"]
                       or bar["interval_minutes"] != row["interval_minutes"]
                       for bar in stored_bars):
                    raise ProjectBFuturesStoreError(
                        "Retained normalized futures rows have mixed source identities.")
                ingested = datetime.fromisoformat(row["ingested_at_utc"].replace("Z", "+00:00"))
                result.append({
                    "raw_bytes": raw,
                    "provenance": provenance,
                    "metadata": metadata,
                    "source_sha256": digest,
                    "ingested_at_utc": row["ingested_at_utc"],
                    "ingested_at_sast": ingested.astimezone(SAST).isoformat(timespec="microseconds"),
                    "source_rows": row["source_rows"],
                    "eligible_rows": row["eligible_rows"],
                    "normalized_rows": [dict(bar) for bar in stored_bars],
                })
            return tuple(result)
        finally:
            connection.close()

    def capture_summary(self, source_sha256):
        """Read-only integrity summary useful for audit verification."""
        connection = self._connect(write=False)
        if connection is None:
            return None
        try:
            capture = connection.execute(
                "SELECT * FROM futures_source_captures WHERE source_sha256=?", (source_sha256,)
            ).fetchone()
            if capture is None:
                return None
            counts = connection.execute("""
                SELECT COUNT(*) AS row_count,
                       SUM(eligible_for_replay) AS eligible_rows,
                       SUM(CASE WHEN eligible_for_replay=0 THEN 1 ELSE 0 END) AS excluded_rows
                FROM futures_source_bars WHERE source_sha256=?
            """, (source_sha256,)).fetchone()
            return {
                "source_sha256": capture["source_sha256"],
                "instrument_id": capture["instrument_id"],
                "contract_id": capture["contract_id"],
                "expiry_date": capture["expiry_date"],
                "byte_count": capture["byte_count"],
                "source_rows": counts["row_count"],
                "eligible_rows": counts["eligible_rows"] or 0,
                "excluded_rows": counts["excluded_rows"] or 0,
                "market_data_status": capture["market_data_status"],
                "audit_recovered_at": capture["audit_recovered_at"],
                "ingested_at_utc": capture["ingested_at_utc"],
                "source_metadata": json.loads(capture["source_metadata_json"]),
            }
        finally:
            connection.close()


def ingest_verified_viewpoint_contract_capture(contract, *, path=None, receipt_path=None,
                                               store_path=None):
    """Verify a registered contract capture, then persist it explicitly."""
    from project_b_viewpoint_replay import _read_capture, load_viewpoint_contract_capture

    raw, digest, receipt, _ = _read_capture(path, receipt_path, contract=contract)
    metadata, _bars, _sessions = load_viewpoint_contract_capture(contract, path, receipt_path)
    if digest != metadata["sha256"]:
        raise ValueError("The parser and raw-evidence hashes do not agree.")
    rows = metadata["raw_rows"]
    for index, row in enumerate(rows, start=2):
        row["source_row_number"] = index
    return ProjectBFuturesStore(store_path).ingest_capture(
        raw_bytes=raw,
        provenance=receipt,
        metadata=metadata,
        rows=rows,
    )


def ingest_verified_viewpoint_alsi_capture(*, path=None, receipt_path=None, store_path=None):
    """Compatibility entry point for the reviewed ALSI source."""
    from project_b_viewpoint_replay import ALSI_CAPTURE_CONTRACT

    return ingest_verified_viewpoint_contract_capture(
        ALSI_CAPTURE_CONTRACT, path=path, receipt_path=receipt_path,
        store_path=store_path)

