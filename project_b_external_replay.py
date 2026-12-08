"""Local-only loader for the vendor's complimentary historical ALSI sample.

This module never downloads data. It reads one locally retained source sample,
checks its recorded hash, and converts its Chicago-local one-minute bars into
the existing versioned intraday contract for explicit replay use.
"""
import csv
from datetime import datetime, time, timedelta
from hashlib import sha256
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from intraday_data import IntradayBar, SourcePolicy
from intraday_instruments import DataGrade
from intraday_sessions import SessionWindow, aggregate
from project_b_hypotheses import HypothesisConfig, evaluate_hypothesis


SAMPLE_INSTRUMENT_ID = "ALSI2026M_SAMPLE"
SAMPLE_CONTRACT_ID = "ALSI2026M"
SAMPLE_SOURCE_ID = "PORTARA_CQG_COMPLIMENTARY_ALSI_2026M_SAMPLE"
SAMPLE_URI = "https://portaradownloadersampledata.s3.amazonaws.com/1%20Minute/ALSI/ALSI2026M.txt"
SAMPLE_SHA256 = "3540bae3b630eb71bb6fec0c61b72d4c79ea15fb29b7a7378693f5e168777acf"
SAMPLE_PATH = (Path(__file__).resolve().parent / "runtime" / "project-b" /
               "external-samples" / "portara" / "ALSI2026M-1m.txt")
SAMPLE_METADATA_PATH = SAMPLE_PATH.with_suffix(".metadata.json")

SAST = ZoneInfo("Africa/Johannesburg")
SOURCE_ZONE = ZoneInfo("America/Chicago")
SESSION_CALENDAR_VERSION = "JSE_EQUITY_DERIVATIVES_HOURS_2025_DIRECTIVE"


def load_portara_alsi_sample(sample_path=None, metadata_path=None):
    """Return (metadata, one-minute bars, session windows) for the local sample."""
    path = Path(sample_path or SAMPLE_PATH)
    sidecar = Path(metadata_path or (path.with_suffix(".metadata.json")))
    if not path.is_file() or not sidecar.is_file():
        raise ValueError("The local Portara ALSI sample or its acquisition receipt is unavailable.")

    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    if digest != SAMPLE_SHA256:
        raise ValueError("The local ALSI sample hash differs from the reviewed source sample.")
    try:
        receipt = json.loads(sidecar.read_text(encoding="utf-8"))
        acquired_at = datetime.fromisoformat(receipt["acquired_at"])
        if acquired_at.tzinfo is None or acquired_at.utcoffset() is None:
            raise ValueError
        if receipt.get("source_uri") != SAMPLE_URI or receipt.get("sha256") != digest:
            raise ValueError
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ValueError("The ALSI sample acquisition receipt is invalid.") from exc

    policy = SourcePolicy(
        source_id=SAMPLE_SOURCE_ID,
        authority_tier=3,
        access_mode="manual_research",
        data_grade=DataGrade.RESEARCH,
        max_age_seconds=315360000,
        availability_basis="historical_publication",
        status="COMPLIMENTARY_SAMPLE_REPLAY_ONLY",
    )
    bars = []
    seen = set()
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames != ["Date", "Time", "Open", "High", "Low", "Close", "Volume"]:
                raise ValueError("Unexpected ALSI sample columns.")
            for row in reader:
                raw_start = datetime.strptime(
                    row["Date"] + row["Time"].zfill(4), "%Y%m%d%H%M")
                interval_start = raw_start.replace(tzinfo=SOURCE_ZONE).astimezone(SAST)
                if interval_start in seen:
                    raise ValueError("Duplicate source minute in ALSI sample.")
                seen.add(interval_start)
                event_time = interval_start + timedelta(minutes=1)
                session_date = interval_start.date().isoformat()
                values = {name: int(row[name]) for name in ("Open", "High", "Low", "Close", "Volume")}
                if min(values[name] for name in ("Open", "High", "Low", "Close")) <= 0:
                    raise ValueError("Invalid price in ALSI sample.")
                if values["Volume"] < 0:
                    raise ValueError("Invalid volume in ALSI sample.")
                if (values["High"] < max(values["Open"], values["Close"], values["Low"])
                        or values["Low"] > min(values["Open"], values["Close"], values["High"])):
                    raise ValueError("Inconsistent OHLC in ALSI sample.")
                bars.append(IntradayBar(
                    instrument_id=SAMPLE_INSTRUMENT_ID,
                    interval_start=interval_start,
                    event_time=event_time,
                    available_time=event_time,
                    decision_time=event_time,
                    ingestion_timestamp=acquired_at,
                    session_id=f"JSE-EDM-SAMPLE-{session_date}",
                    session_date=session_date,
                    timeframe="1m",
                    source=policy,
                    open=float(values["Open"]),
                    high=float(values["High"]),
                    low=float(values["Low"]),
                    close=float(values["Close"]),
                    volume=float(values["Volume"]),
                    source_timestamp=interval_start,
                    currency="ZAR",
                    market_state="OPEN",
                ))
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Invalid local ALSI sample ({type(exc).__name__}).") from exc

    bars.sort(key=lambda bar: bar.interval_start)
    sessions = []
    for session_date in sorted({bar.session_date for bar in bars}):
        day = datetime.fromisoformat(session_date).date()
        open_time = datetime.combine(day, time(8, 30), tzinfo=SAST)
        close_time = datetime.combine(day, time(17, 30), tzinfo=SAST)
        sessions.append(SessionWindow(
            session_id=f"JSE-EDM-SAMPLE-{session_date}",
            session_date=session_date,
            open_time=open_time,
            close_time=close_time,
            calendar_version=SESSION_CALENDAR_VERSION,
        ))
    if not bars:
        raise ValueError("The local ALSI sample contains no bars.")

    metadata = {
        "data_state": "REPLAY_HISTORICAL_SAMPLE",
        "instrument_id": SAMPLE_INSTRUMENT_ID,
        "contract_id": SAMPLE_CONTRACT_ID,
        "expiry_label": "2026M (June 2026 contract; exact close-out date not verified)",
        "source_id": SAMPLE_SOURCE_ID,
        "source_uri": SAMPLE_URI,
        "sha256": digest,
        "source_timezone": "America/Chicago",
        "display_timezone": "Africa/Johannesburg",
        "source_timestamp_semantics": "Vendor Date/Time minute-bar timestamp; treated as bar start.",
        "availability_semantics": "Historical bar completion time is used for replay; original publication time was not supplied.",
        "acquired_at": acquired_at.isoformat(),
        "session_calendar_version": SESSION_CALENDAR_VERSION,
        "bars_1m": len(bars),
        "data_grade": DataGrade.RESEARCH.value,
        "execution_ready": False,
    }
    return metadata, tuple(bars), tuple(sessions)


def _bar_dict(bar):
    return {
        "instrument_id": bar.instrument_id,
        "interval_start": bar.interval_start.isoformat(),
        "event_time": bar.event_time.isoformat(),
        "available_time": bar.available_time.isoformat(),
        "decision_time": bar.decision_time.isoformat(),
        "ingestion_timestamp": bar.ingestion_timestamp.isoformat(),
        "session_id": bar.session_id,
        "session_date": bar.session_date,
        "timeframe": bar.timeframe,
        "open": bar.open,
        "high": bar.high,
        "low": bar.low,
        "close": bar.close,
        "volume": bar.volume,
        "vwap": bar.vwap,
        "currency": bar.currency,
        "data_grade": bar.data_grade.value,
        "source_id": bar.source.source_id,
        "record_id": bar.record_id,
    }


def _signal_dict(signal):
    return {
        "hypothesis_id": signal.hypothesis_id,
        "instrument_id": signal.instrument_id,
        "session_id": signal.session_id,
        "session_date": signal.session_date,
        "event_time": signal.event_time.isoformat(),
        "decision_time": signal.decision_time.isoformat(),
        "side": "LONG" if signal.side == 1 else "SHORT" if signal.side == -1 else "NO_SIGNAL",
        "side_value": signal.side,
        "available": signal.available,
        "reason": signal.reason,
        "values": signal.values,
        "input_record_ids": list(signal.input_record_ids),
        "version": signal.version,
    }


def build_portara_sample_packet(*, timeframe, hypothesis_id, opening_range_bars=3,
                                sample_path=None, metadata_path=None):
    """Build an isolated historical research replay; never a live or execution input."""
    from project_b_replay import HYPOTHESIS_NAMES

    if timeframe not in {"5m", "15m", "30m"}:
        raise ValueError("Supported display intervals are 5m, 15m and 30m.")
    if hypothesis_id not in HYPOTHESIS_NAMES:
        raise ValueError("Choose one of the four Project B candidate hypotheses.")
    if isinstance(opening_range_bars, bool) or not 1 <= int(opening_range_bars) <= 10:
        raise ValueError("Opening-range length must be between 1 and 10 completed bars.")

    metadata, bars_1m, sessions = load_portara_alsi_sample(sample_path, metadata_path)
    cutoff = max(bar.decision_time for bar in bars_1m)
    base = aggregate(bars_1m, sessions, "5m", cutoff)
    if not base.bars:
        raise ValueError("The historical sample has no complete five-minute intervals.")
    display = base if timeframe == "5m" else aggregate(base.bars, sessions, timeframe, cutoff)
    latest = max(base.bars, key=lambda bar: bar.decision_time)
    session = next(item for item in sessions if item.session_id == latest.session_id)
    session_bars = tuple(bar for bar in base.bars if bar.session_id == session.session_id)
    evaluation_bars = tuple(bar for bar in session_bars if bar.decision_time < session.close_time)
    if not evaluation_bars:
        raise ValueError("The historical sample has no in-session completed five-minute bar for evaluation.")
    evaluation_bar = evaluation_bars[-1]
    signal = evaluate_hypothesis(
        hypothesis_id,
        SAMPLE_INSTRUMENT_ID,
        evaluation_bars,
        evaluation_bar.decision_time,
        session,
        HypothesisConfig(opening_range_bars=int(opening_range_bars)),
    )
    identity = {
        "sample_sha256": metadata["sha256"],
        "contract_id": SAMPLE_CONTRACT_ID,
        "timeframe": timeframe,
        "hypothesis_id": hypothesis_id,
        "opening_range_bars": int(opening_range_bars),
    }
    replay_id = sha256(json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    warnings = tuple(dict.fromkeys((*base.warnings, *display.warnings)))
    return {
        "replay_id": replay_id,
        "fixture": {
            "id": "portara-alsi-complimentary-sample-v1",
            "title": "Portara/CQG ALSI 2026M complimentary one-minute sample",
            "data_state": "REPLAY_HISTORICAL_SAMPLE",
            "instrument_id": SAMPLE_INSTRUMENT_ID,
            "contract_id": SAMPLE_CONTRACT_ID,
            "session_date": latest.session_date,
            "source_id": SAMPLE_SOURCE_ID,
            "source_uri": metadata["source_uri"],
            "source_timezone": metadata["source_timezone"],
            "display_timezone": metadata["display_timezone"],
            "acquired_at": metadata["acquired_at"],
            "data_grade": metadata["data_grade"],
            "price_units": "raw ALSI index points; no share-cents conversion",
            "currency": "ZAR",
            "session_version": metadata["session_calendar_version"],
            "bars_1m_count": len(bars_1m),
            "bars_5m": [_bar_dict(bar) for bar in base.bars],
            "signal_bar_index": len(base.bars) - 1,
            "display_timeframe": timeframe,
            "display_bars": [_bar_dict(bar) for bar in display.bars],
            "aggregate_warnings": list(warnings),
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
            "alsi_confirmation": None,
        },
        "instrument_terms": {
            "contract_id": SAMPLE_CONTRACT_ID,
            "expiry": "June 2026 delivery label; exact close-out date unverified",
            "tick_size": None,
            "contract_multiplier": None,
            "initial_margin": None,
            "data_entitlement": "HISTORICAL_SAMPLE_ONLY",
            "execution_ready": False,
        },
        "costs": {
            "status": "UNAVAILABLE",
            "missing_components": ["account contract terms", "margin", "full transaction costs"],
        },
        "lifecycle": None,
    }
