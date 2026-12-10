"""Read-only replay for the recovered native ViewPoint ALSI CSV capture.

This loader never contacts ViewPoint and never calls the equity-cent parser.
The source CSV remains the authoritative, untouched evidence artifact.
"""
import csv
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import io
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

from intraday_data import IntradayBar, SourcePolicy
from intraday_instruments import DataGrade
from intraday_sessions import SessionWindow, aggregate
from project_b_hypotheses import HypothesisConfig, evaluate_hypothesis


INSTRUMENT_ID = "ALSI-DEC26.EDM"
CONTRACT_ID = "ALSI-DEC26.EDM"
EXPIRY_DATE = "2026-12-17"
SOURCE_ID = "IRESS_VIEWPOINT_ALSI_NATIVE_CSV_CAPTURE"
CAPTURE_SHA256 = "44865911b1bb130ec2de4bbd8b9e0b68e171f10bd573e5bb81634cbad08d5ec4"
CAPTURE_PATH = (
    Path(__file__).resolve().parent
    / "runtime" / "project-b-audit" / "evidence" / "native-futures"
    / "2026-12-04" / "530d62e6-259e-4abf-a101-7bdaf61f2b3a"
)
CAPTURE_RECEIPT_PATH = Path(str(CAPTURE_PATH) + ".provenance.json")
SAST = ZoneInfo("Africa/Johannesburg")
UTC = timezone.utc
SESSION_CALENDAR_VERSION = "JSE_EQUITY_DERIVATIVES_HOURS_2025_DIRECTIVE"
REQUIRED_HEADERS = [
    "Date", "Open", "High", "Low", "Close", "% Change",
    "% Change vs Average", "Volume",
]


@dataclass(frozen=True)
class VerifiedFuturesCaptureContract:
    """Source-reviewed identity; a chart-only observation is not ingestible."""

    instrument_id: str
    contract_id: str
    expiry_date: str
    source_id: str
    reviewed_sha256: str

    def __post_init__(self):
        if not all((self.instrument_id, self.contract_id, self.expiry_date,
                    self.source_id, self.reviewed_sha256)):
            raise ValueError("A futures capture needs verified contract and source evidence.")
        datetime.fromisoformat(self.expiry_date)
        if not re.fullmatch(r"[0-9a-f]{64}", self.reviewed_sha256):
            raise ValueError("The reviewed source hash is invalid.")


ALSI_CAPTURE_CONTRACT = VerifiedFuturesCaptureContract(
    INSTRUMENT_ID, CONTRACT_ID, EXPIRY_DATE, SOURCE_ID, CAPTURE_SHA256)
ALMI_CAPTURE_CONTRACT = VerifiedFuturesCaptureContract(
    "ALSIMN-DEC26.EDM", "ALSIMN-DEC26.EDM", "2026-12-17",
    "IRESS_VIEWPOINT_ALMI_NATIVE_CSV_CAPTURE",
    "7fb173d5961060e0d495b86a700dab3b131d1ffe2edcdf0b87e8900c46c787f5",
)
ALMI_CAPTURE_PATH = (Path(__file__).resolve().parent / "runtime" /
                     "project-b-audit" / "source-captures" /
                     "72b3c62b1aaa44768110e61b6efe346c.csv")
# Both exact contracts have source-matched CSVs and displayed expiry evidence.
# Subsequent captures retain their own hashes and immutable receipts.
VERIFIED_CAPTURE_CONTRACTS = {
    CONTRACT_ID: ALSI_CAPTURE_CONTRACT,
    ALMI_CAPTURE_CONTRACT.contract_id: ALMI_CAPTURE_CONTRACT,
}


def _read_capture(path=None, receipt_path=None, *, raw_bytes=None, provenance=None,
                  contract=ALSI_CAPTURE_CONTRACT):
    if raw_bytes is None:
        if path is None and contract != ALSI_CAPTURE_CONTRACT:
            raise ValueError("A different futures contract needs its own reviewed capture path.")
        capture = Path(path or CAPTURE_PATH)
        receipt_file = Path(receipt_path or (Path(str(capture) + ".provenance.json")))
        if not capture.is_file() or not receipt_file.is_file():
            raise FileNotFoundError("The recovered ViewPoint capture or its audit receipt is unavailable.")
        raw = capture.read_bytes()
        try:
            receipt_bytes = receipt_file.read_bytes()
            receipt = json.loads(receipt_bytes.decode("utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError("The ViewPoint CSV audit receipt is invalid.") from exc
    else:
        raw = bytes(raw_bytes)
        receipt = provenance
        if not isinstance(receipt, dict):
            raise ValueError("The persisted ViewPoint capture has no audit receipt.")
    digest = sha256(raw).hexdigest()
    # The first ALMI export predates the registry update. The original receipt
    # is retained unchanged; bind its exact accepted hash, contract and ALMI
    # worksheet to the registered expiry in derived provenance. Later exports
    # carry the registered source and expiry directly from the collector.
    if (contract == ALMI_CAPTURE_CONTRACT
            and receipt.get("contract_id") == contract.contract_id
            and receipt.get("instrument_id") == contract.instrument_id
            and receipt.get("worksheet_name") == "ALMI"
            and receipt.get("source_id") == "IRESS_VIEWPOINT_NATIVE_CSV_UNREVIEWED"
            and receipt.get("displayed_expiry") is None):
        from application.strategy_radar.viewpoint_export_coord import validate_futures_download
        request_id = receipt.get("request_id", "")
        widget_id = receipt.get("widget_id", "")
        filename = receipt.get("suggested_filename", "")
        if (not re.fullmatch(r"[0-9a-f]{32}", request_id)
                or not re.fullmatch(r"Chart_\d+", widget_id)
                or not isinstance(filename, str)
                or (not re.fullmatch(r"[0-9a-f-]{32,36}(?:\.csv)?", filename, re.I)
                    and contract.contract_id.upper() not in filename.upper())):
            raise ValueError("The ViewPoint CSV audit receipt is invalid.")
        checked = validate_futures_download(
            raw, contract_id=contract.contract_id,
            table_symbol=contract.contract_id,
            acquisition_time_utc=receipt.get("acquired_at_utc"),
            interval_minutes=receipt.get("interval_minutes", 5))
        if (checked["sha256"] != receipt.get("sha256")
                or checked["source_rows"] != receipt.get("source_rows")
                or checked["latest_source_start_utc"] != receipt.get("latest_source_start_utc")):
            raise ValueError("The ViewPoint CSV audit receipt is invalid.")
        receipt = {
            **receipt,
            "source_id": contract.source_id,
            "displayed_expiry": contract.expiry_date,
            "accepted_original_receipt_sha256": sha256(receipt_bytes).hexdigest()
            if raw_bytes is None else receipt.get("accepted_original_receipt_sha256"),
            "acceptance_basis": "Owner-accepted ALMI contract; exact collector receipt and raw CSV revalidated",
        }
    # The original reviewed capture remains pinned. Later explicitly receipted
    # exports use their own byte hash; an opaque browser filename proves nothing.
    if digest != (contract.reviewed_sha256 if path is None and raw_bytes is None else receipt.get("sha256")):
        raise ValueError("The recovered ViewPoint CSV hash differs from the reviewed evidence.")
    try:
        recovered_at = datetime.fromisoformat(receipt["recovered_into_audit_workspace_at"])
        if recovered_at.tzinfo is None or recovered_at.utcoffset() is None:
            raise ValueError
        if receipt.get("sha256") != digest or receipt.get("byte_count") != len(raw):
            raise ValueError
        interval_minutes = receipt.get("interval_minutes")
        if (receipt.get("instrument_id") != contract.instrument_id
                or interval_minutes not in {5, 30}):
            raise ValueError
        if (receipt.get("contract_id", contract.contract_id) != contract.contract_id
                or receipt.get("displayed_expiry", contract.expiry_date) != contract.expiry_date
                or receipt.get("source_id", contract.source_id) != contract.source_id):
            raise ValueError
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ValueError("The ViewPoint CSV audit receipt is invalid.") from exc
    return raw, digest, receipt, recovered_at


def _utc_text(value):
    return value.astimezone(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _capture_eligibility_clock(receipt, recovered_at):
    for field in ("download_completed_at_utc", "acquired_at_utc"):
        value = receipt.get(field)
        if value is None:
            continue
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Invalid {field} in the ViewPoint capture receipt.")
        try:
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError(f"Invalid {field} in the ViewPoint capture receipt.") from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError(f"{field} in the ViewPoint capture receipt must be timezone-aware.")
        return parsed.astimezone(UTC), field
    return recovered_at.astimezone(UTC), "recovered_into_audit_workspace_at"


def _verify_persisted_rows(source_rows, persisted_rows, contract=ALSI_CAPTURE_CONTRACT,
                           interval_minutes=5):
    if not isinstance(persisted_rows, (list, tuple)) or len(source_rows) != len(persisted_rows):
        raise ValueError("Persisted normalized futures rows do not match the verified raw CSV row count.")
    for source_number, (source, persisted) in enumerate(zip(source_rows, persisted_rows), start=2):
        prices = source["prices"]
        expected = {
            "source_row_number": source_number,
            "instrument_id": contract.instrument_id,
            "contract_id": contract.contract_id,
            "expiry_date": contract.expiry_date,
            "interval_minutes": interval_minutes,
            "interval_start_utc": _utc_text(source["start"]),
            "interval_end_utc": _utc_text(source["end"]),
            "open_source_units": str(prices["open"]),
            "high_source_units": str(prices["high"]),
            "low_source_units": str(prices["low"]),
            "close_source_units": str(prices["close"]),
            "volume_source_units": str(source["volume"]),
            "eligible_for_replay": int(bool(source["eligible"])),
        }
        if any(persisted.get(key) != value for key, value in expected.items()):
            raise ValueError("A persisted normalized futures row differs from the verified raw CSV.")


def load_viewpoint_contract_capture(contract, path=None, receipt_path=None, *, raw_bytes=None,
                                    provenance=None, stored_at_utc=None):
    """Return verified native-interval bars and exchange sessions.

    The UTC Date value is retained as the native interval start under the
    operator CSV convention. The provider has not independently documented
    boundary semantics or the original publication/availability clock.
    """
    raw, digest, receipt, recovered_at = _read_capture(
        path, receipt_path, raw_bytes=raw_bytes, provenance=provenance, contract=contract)
    eligibility_cutoff, eligibility_clock_basis = _capture_eligibility_clock(
        receipt, recovered_at)
    interval_minutes = receipt["interval_minutes"]
    policy = SourcePolicy(
        source_id=contract.source_id,
        authority_tier=3,
        access_mode="manual_research",
        data_grade=DataGrade.RESEARCH,
        max_age_seconds=315360000,
        availability_basis="historical_publication",
        status="CAPTURED_REPLAY_ONLY_LIVE_DELAY_UNKNOWN",
    )
    parsed = []
    timestamps = set()
    try:
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
        if reader.fieldnames != REQUIRED_HEADERS:
            raise ValueError("Unexpected ViewPoint futures CSV columns.")
        for row_number, row in enumerate(reader, start=2):
            stamp = row.get("Date")
            if not isinstance(stamp, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z", stamp):
                raise ValueError(f"Invalid UTC source timestamp on CSV row {row_number}.")
            start = datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(UTC)
            if start.minute % interval_minutes or start.second or start.microsecond:
                raise ValueError(
                    f"ViewPoint row {row_number} is not on a {interval_minutes}-minute clock boundary.")
            if start in timestamps:
                raise ValueError("Duplicate ViewPoint source timestamp.")
            if parsed and start <= parsed[-1]["start"]:
                raise ValueError("ViewPoint timestamps must be in ascending source order.")
            if parsed and (start - parsed[-1]["start"]).total_seconds() % (interval_minutes * 60):
                raise ValueError(
                    f"ViewPoint timestamps are not aligned to {interval_minutes}-minute boundaries.")
            timestamps.add(start)
            prices = {}
            for source_name, target_name in (("Open", "open"), ("High", "high"), ("Low", "low"), ("Close", "close")):
                value = Decimal((row.get(source_name) or "").replace(",", ""))
                if not value.is_finite() or value <= 0:
                    raise ValueError(f"Invalid {source_name} on CSV row {row_number}.")
                prices[target_name] = value
            if (prices["high"] < max(prices["open"], prices["close"], prices["low"])
                    or prices["low"] > min(prices["open"], prices["close"], prices["high"])):
                raise ValueError(f"Inconsistent OHLC on CSV row {row_number}.")
            volume_text = (row.get("Volume") or "").strip()
            if not re.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.0+)?", volume_text):
                raise ValueError(f"Invalid integer-like Volume value on CSV row {row_number}.")
            volume = int(volume_text.split(".", 1)[0].replace(",", ""))
            start_sast = start.astimezone(SAST)
            end = start + timedelta(minutes=interval_minutes)
            session_date = start_sast.date().isoformat()
            # Preserve every raw row in the original CSV. Exclude only records
            # outside the published regular JSE equity-derivatives session.
            eligible = (start_sast.weekday() < 5
                        and time(8, 30) <= start_sast.timetz().replace(tzinfo=None)
                        and end.astimezone(SAST).timetz().replace(tzinfo=None) <= time(17, 30)
                        and end <= eligibility_cutoff)
            parsed.append({
                "start": start, "end": end, "session_date": session_date,
                "interval_minutes": interval_minutes,
                "prices": prices, "volume": volume, "raw": row,
                "eligible": eligible, "incomplete_at_acquisition": end > eligibility_cutoff,
            })
    except (UnicodeError, csv.Error, InvalidOperation, KeyError, TypeError) as exc:
        raise ValueError("Invalid recovered ViewPoint futures CSV.") from exc
    if not parsed:
        raise ValueError("The recovered ViewPoint futures CSV has no data rows.")

    sessions = []
    session_by_date = {}
    for session_date in sorted({row["session_date"] for row in parsed if row["eligible"]}):
        day = datetime.fromisoformat(session_date).date()
        session = SessionWindow(
            session_id=f"JSE-EDM-{session_date}", session_date=session_date,
            open_time=datetime.combine(day, time(8, 30), tzinfo=SAST),
            close_time=datetime.combine(day, time(17, 30), tzinfo=SAST),
            calendar_version=SESSION_CALENDAR_VERSION,
        )
        sessions.append(session)
        session_by_date[session_date] = session

    bars = []
    for row in parsed:
        if not row["eligible"]:
            continue
        start, end = row["start"], row["end"]
        bars.append(IntradayBar(
            instrument_id=contract.instrument_id,
            interval_start=start,
            event_time=end,
            available_time=end,
            decision_time=end,
            ingestion_timestamp=max(recovered_at.astimezone(UTC), end),
            session_id=session_by_date[row["session_date"]].session_id,
            session_date=row["session_date"],
            timeframe=f"{interval_minutes}m",
            source=policy,
            open=float(row["prices"]["open"]),
            high=float(row["prices"]["high"]),
            low=float(row["prices"]["low"]),
            close=float(row["prices"]["close"]),
            volume=float(row["volume"]),
            source_timestamp=start,
            currency=None,
            market_state="OPEN",
        ))
    if not bars:
        raise ValueError("The capture contains no rows within the published regular session.")
    bars.sort(key=lambda bar: bar.interval_start)
    gaps = []
    for prior, current in zip(bars, bars[1:]):
        if prior.session_id == current.session_id and current.interval_start != prior.event_time:
            gaps.append({"after": prior.interval_start.isoformat(), "before": current.interval_start.isoformat()})
    meta = {
        "data_state": "REPLAY_NATIVE_VIEWPOINT_CAPTURE",
        "instrument_id": contract.instrument_id,
        "contract_id": contract.contract_id,
        "expiry_date": contract.expiry_date,
        "source_id": contract.source_id,
        "interval_minutes": interval_minutes,
        "sha256": digest,
        "byte_count": len(raw),
        "source_timezone": "UTC (Z in Date column)",
        "display_timezone": "Africa/Johannesburg",
        "source_timestamp_semantics": (
            f"UTC Date retained as the {interval_minutes}-minute interval start under the operator CSV convention; "
            "the provider's boundary semantics are not independently documented."
        ),
        "availability_semantics": "Historical replay uses interval completion as a simulated decision time; the original provider publication clock is unavailable.",
        "market_data_status": "Historical capture; live versus delayed status unknown.",
        "volume_semantics": "Raw ViewPoint Volume column preserved; contract-count semantics not independently verified.",
        "price_units": "Raw futures index points; no share-cent conversion.",
        "recovered_at": recovered_at.isoformat(),
        "eligibility_cutoff_utc": _utc_text(eligibility_cutoff),
        "eligibility_clock_basis": eligibility_clock_basis,
        "persistence_state": "PERSISTED_LOCAL_CAPTURE" if stored_at_utc else "AUDIT_FILE_ONLY",
        "persisted_at_utc": stored_at_utc,
        "source_file_created_at": receipt.get("source_file_created_at"),
        "source_file_last_write_at": receipt.get("source_file_last_write_at"),
        "source_rows": len(parsed),
        "eligible_rows": len(bars),
        "outside_session_rows": sum(not row["eligible"] and not row["incomplete_at_acquisition"]
                                    for row in parsed),
        "incomplete_rows": sum(row["incomplete_at_acquisition"] for row in parsed),
        "zero_volume_rows": sum(row["volume"] == 0 for row in parsed if row["eligible"]),
        "same_session_gaps": gaps,
        "session_calendar_version": SESSION_CALENDAR_VERSION,
        "sessions": sessions,
        "raw_rows": parsed,
        "data_grade": DataGrade.RESEARCH.value,
        "execution_ready": False,
    }
    return meta, tuple(bars), tuple(sessions)


def load_viewpoint_alsi_capture(path=None, receipt_path=None, *, raw_bytes=None,
                                provenance=None, stored_at_utc=None):
    """Compatibility wrapper for the one verified ALSI source contract."""
    return load_viewpoint_contract_capture(
        ALSI_CAPTURE_CONTRACT, path, receipt_path, raw_bytes=raw_bytes,
        provenance=provenance, stored_at_utc=stored_at_utc)


def build_viewpoint_contract_packet(contract, *, timeframe, hypothesis_id, opening_range_bars=3,
                                    capture_path=None, receipt_path=None, raw_bytes=None,
                                    provenance=None, stored_at_utc=None, stored_at_sast=None,
                                    normalized_rows=None):
    """Build chart-compatible read-only replay from the exact retained CSV."""
    from project_b_external_replay import _bar_dict, _signal_dict
    from project_b_replay import HYPOTHESIS_NAMES

    if timeframe not in {"5m", "15m", "30m"}:
        raise ValueError("Supported display intervals are 5m, 15m and 30m.")
    if hypothesis_id not in HYPOTHESIS_NAMES:
        raise ValueError("Choose one of the four Project B candidate hypotheses.")
    if isinstance(opening_range_bars, bool) or not 1 <= int(opening_range_bars) <= 10:
        raise ValueError("Opening-range length must be between 1 and 10 completed bars.")

    metadata, native_bars, sessions = load_viewpoint_contract_capture(
        contract,
        capture_path, receipt_path, raw_bytes=raw_bytes, provenance=provenance,
        stored_at_utc=stored_at_utc)
    if normalized_rows is not None:
        _verify_persisted_rows(
            metadata["raw_rows"], normalized_rows, contract,
            interval_minutes=metadata["interval_minutes"])
        metadata["persistence_validation"] = "RAW_CSV_AND_NORMALIZED_ROWS_EQUAL"
    source_timeframe = f"{metadata['interval_minutes']}m"
    target_minutes = int(timeframe[:-1])
    if (target_minutes < metadata["interval_minutes"]
            or target_minutes % metadata["interval_minutes"]):
        raise ValueError(
            f"Native {source_timeframe} ViewPoint bars cannot be reduced to {timeframe}.")
    cutoff = max(bar.event_time for bar in native_bars)
    display_result = aggregate(native_bars, sessions, timeframe, cutoff)
    latest = max(native_bars, key=lambda bar: bar.event_time)
    source_age_seconds = max(0, int((datetime.now(UTC) - latest.event_time).total_seconds()))
    session = next(item for item in sessions if item.session_id == latest.session_id)
    session_bars = tuple(bar for bar in native_bars if bar.session_id == session.session_id)
    evaluation_bars = tuple(bar for bar in session_bars if bar.event_time <= cutoff)
    # Volume is preserved for display, but its source meaning is not verified.
    # Keep the VWAP hypothesis locally unavailable until that semantic is proved.
    hypothesis_inputs = evaluation_bars
    if hypothesis_id == "vwap_trend_continuation":
        from dataclasses import replace
        hypothesis_inputs = tuple(replace(bar, volume=None) for bar in evaluation_bars)
    from project_b_hypotheses import HypothesisSignal
    if metadata["interval_minutes"] == 5:
        signal = evaluate_hypothesis(
            hypothesis_id, contract.instrument_id, hypothesis_inputs, cutoff, session,
            HypothesisConfig(opening_range_bars=int(opening_range_bars)),
        )
        timeframe_compatibility = {
            "status": "FROZEN_5M_RULES_EVALUATED_ON_NATIVE_5M_BARS",
            "evaluation_timeframe_minutes": 5,
            "display_timeframe_minutes": target_minutes,
            "reason": (
                "The chart may aggregate native five-minute bars, but frozen "
                "Project B hypothesis bar counts continue to use the native "
                "five-minute inputs."
            ),
        }
    else:
        signal = HypothesisSignal(
            hypothesis_id=hypothesis_id,
            instrument_id=contract.instrument_id,
            session_id=session.session_id,
            session_date=session.session_date,
            event_time=latest.event_time,
            decision_time=cutoff,
            side=0,
            available=False,
            reason="FROZEN_PROJECT_B_HYPOTHESES_REQUIRE_NATIVE_5M_INPUTS",
            values={},
            input_record_ids=(),
        )
        timeframe_compatibility = {
            "status": "UNAVAILABLE_NO_FROZEN_NATIVE_30M_RULESET",
            "evaluation_timeframe_minutes": None,
            "display_timeframe_minutes": target_minutes,
            "reason": (
                "Frozen opening-range, VWAP, impulse, ATR and minimum-bar "
                "parameters are five-minute bar counts. Applying them to "
                "native 30-minute bars changes their clock duration; no "
                "timeframe-specific 30-minute definition is approved."
            ),
        }
    identity = {
        "sha256": metadata["sha256"], "contract_id": contract.contract_id,
        "timeframe": timeframe, "hypothesis_id": hypothesis_id,
        "opening_range_bars": int(opening_range_bars),
    }
    replay_id = sha256(json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    warnings = list(display_result.warnings)
    if metadata["outside_session_rows"]:
        warnings.append(f"OUTSIDE_SESSION_ROWS_EXCLUDED:{metadata['outside_session_rows']}")
    if metadata["same_session_gaps"]:
        warnings.append(f"SAME_SESSION_GAPS:{len(metadata['same_session_gaps'])}")
    return {
        "replay_id": replay_id,
        "fixture": {
            "id": f"viewpoint-{contract.contract_id.lower()}-captured-csv-v1",
            "title": f"ViewPoint {contract.contract_id} native CSV historical capture",
            "data_state": metadata["data_state"],
            "instrument_id": contract.instrument_id,
            "contract_id": contract.contract_id,
            "expiry_date": contract.expiry_date,
            "session_date": latest.session_date,
            "source_id": contract.source_id,
            "sha256": metadata["sha256"],
            "source_timezone": metadata["source_timezone"],
            "display_timezone": metadata["display_timezone"],
            "acquired_at": metadata["recovered_at"],
            "persistence_state": metadata["persistence_state"],
            "persistence_validation": metadata.get("persistence_validation"),
            "persisted_at_utc": metadata["persisted_at_utc"],
            "persisted_at_sast": stored_at_sast,
            "source_file_created_at": metadata["source_file_created_at"],
            "source_file_last_write_at": metadata["source_file_last_write_at"],
            "market_data_status": metadata["market_data_status"],
            "latest_completed_bar_end_utc": _utc_text(latest.event_time),
            "source_age_seconds": source_age_seconds,
            "freshness_state": ("STALE" if source_age_seconds > 900
                                else "RECENT_DELAY_UNVERIFIED"),
            "source_timestamp_semantics": metadata["source_timestamp_semantics"],
            "availability_semantics": metadata["availability_semantics"],
            "eligibility_cutoff_utc": metadata["eligibility_cutoff_utc"],
            "eligibility_clock_basis": metadata["eligibility_clock_basis"],
            "volume_semantics": metadata["volume_semantics"],
            "price_units": metadata["price_units"],
            "data_grade": metadata["data_grade"],
            "bars_1m_count": 0,
            "source_rows_count": metadata["source_rows"],
            "source_interval_minutes": metadata["interval_minutes"],
            "eligible_bars_count": len(native_bars),
            "eligible_bars_5m_count": len(native_bars) if metadata["interval_minutes"] == 5 else 0,
            "eligible_bars_30m_count": len(native_bars) if metadata["interval_minutes"] == 30 else 0,
            "outside_session_rows": metadata["outside_session_rows"],
            "signal_bar_index": len(native_bars) - 1,
            "display_timeframe": timeframe,
            "base_timeframe": source_timeframe,
            "display_bar_basis": (
                "NATIVE" if target_minutes == metadata["interval_minutes"]
                else f"AGGREGATED_FROM_NATIVE_{metadata['interval_minutes']}M"
            ),
            "bars_native": [_bar_dict(bar) for bar in native_bars],
            "bars_5m": [_bar_dict(bar) for bar in native_bars] if metadata["interval_minutes"] == 5 else [],
            "bars_30m": [_bar_dict(bar) for bar in native_bars] if metadata["interval_minutes"] == 30 else [],
            "display_bars": [_bar_dict(bar) for bar in display_result.bars],
            "aggregate_warnings": warnings,
            "trade_workflow_enabled": False,
            "execution_ready": False,
        },
        "hypothesis": {
            "id": hypothesis_id,
            "name": HYPOTHESIS_NAMES[hypothesis_id],
            "version": signal.version,
            "config": {
                "opening_range_bars": int(opening_range_bars),
                "vwap_slope_bars": 3,
                "impulse_lookback_bars": 3,
                "atr_period": 14,
                "impulse_atr_multiple": 1.0,
                "minimum_vwap_slope_bps": 0.0,
            },
            "signal": _signal_dict(signal),
            "timeframe_compatibility": timeframe_compatibility,
            "alsi_confirmation": None,
        },
        "instrument_terms": {
            "contract_id": contract.contract_id,
            "expiry": contract.expiry_date,
            "tick_size": None,
            "contract_multiplier": None,
            "initial_margin": None,
            "data_entitlement": "HISTORICAL_VIEWPOINT_EXPORT_ONLY_LIVE_DELAY_UNKNOWN",
            "execution_ready": False,
        },
        "costs": {
            "status": "UNAVAILABLE",
            "missing_components": ["current account contract terms", "current margin", "complete account transaction costs"],
        },
        "lifecycle": None,
    }


def build_viewpoint_alsi_packet(*, timeframe, hypothesis_id, opening_range_bars=3,
                                capture_path=None, receipt_path=None, raw_bytes=None,
                                provenance=None, stored_at_utc=None, stored_at_sast=None,
                                normalized_rows=None):
    """Compatibility wrapper for the verified ALSI capture."""
    return build_viewpoint_contract_packet(
        ALSI_CAPTURE_CONTRACT, timeframe=timeframe, hypothesis_id=hypothesis_id,
        opening_range_bars=opening_range_bars, capture_path=capture_path,
        receipt_path=receipt_path, raw_bytes=raw_bytes, provenance=provenance,
        stored_at_utc=stored_at_utc, stored_at_sast=stored_at_sast,
        normalized_rows=normalized_rows)
