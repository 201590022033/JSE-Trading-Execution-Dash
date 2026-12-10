"""Read-only, revision-aware projection of retained Project B futures captures."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
import hashlib
import json
from functools import cached_property
from typing import Iterable
from zoneinfo import ZoneInfo

from intraday_data import IntradayBar, SourcePolicy
from intraday_instruments import DataGrade
from intraday_sessions import SessionWindow, aggregate
from project_b_hypotheses import HypothesisConfig, HypothesisSignal, evaluate_hypothesis


UTC = timezone.utc
SAST = ZoneInfo("Africa/Johannesburg")
CALENDAR_VERSION = "JSE_EQUITY_DERIVATIVES_HOURS_2025_DIRECTIVE"
LATEST_RETAINED = "LATEST_RETAINED"
ACQUISITION_AS_OF = "ACQUISITION_AS_OF"
LEGACY_RECOVERY_AS_OF = "LEGACY_RECOVERY_AS_OF"
REPLAY_MODES = frozenset({LATEST_RETAINED, ACQUISITION_AS_OF, LEGACY_RECOVERY_AS_OF})
ACQUISITION_CLOCKS = frozenset({
    "download_completed_at_utc",
    "acquired_at_utc",
})
LEGACY_CLOCK = "recovered_into_audit_workspace_at"


class NoEligibleTimelineObservations(ValueError):
    """The selected mode/cutoff has no unambiguous retained candles."""

    def __init__(self, timeline: dict):
        super().__init__("No unambiguous completed observations are eligible for this replay selection.")
        self.timeline = timeline


def _utc(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timeline timestamps must be timezone-aware.")
    return value.astimezone(UTC)


def _iso(value: datetime | None) -> str | None:
    return None if value is None else _utc(value).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _parse_clock(value: str | None, field: str) -> datetime | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Invalid {field} in the retained capture receipt.")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"Invalid {field} in the retained capture receipt.") from exc
    return _utc(parsed)


def _decimal_text(value: Decimal) -> str:
    normalized = value.normalize()
    return format(normalized, "f")


@dataclass(frozen=True)
class TimelineObservation:
    source_id: str
    instrument_id: str
    contract_id: str
    expiry_date: str
    interval_start: datetime
    interval_end: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int
    capture_id: str
    download_completed_at_utc: datetime | None
    acquired_at_utc: datetime | None
    legacy_recovery_at_utc: datetime | None
    effective_eligibility_at_utc: datetime
    clock_basis: str
    ingested_at_utc: datetime
    interval_minutes: int = 5

    def __post_init__(self):
        for field in ("interval_start", "interval_end", "effective_eligibility_at_utc", "ingested_at_utc"):
            object.__setattr__(self, field, _utc(getattr(self, field)))
        for field in (
            "download_completed_at_utc",
            "acquired_at_utc",
            "legacy_recovery_at_utc",
        ):
            value = getattr(self, field)
            if value is not None:
                object.__setattr__(self, field, _utc(value))
        if (not self.source_id or not self.instrument_id or not self.contract_id
                or not self.expiry_date or not self.capture_id):
            raise ValueError("Timeline observations need source, instrument, contract and capture identity.")
        date.fromisoformat(self.expiry_date)
        if (isinstance(self.interval_minutes, bool)
                or self.interval_minutes not in {5, 30}
                or self.interval_end - self.interval_start
                != timedelta(minutes=self.interval_minutes)
                or self.interval_start.minute % self.interval_minutes):
            raise ValueError("Only complete, aligned five- or thirty-minute observations enter the timeline.")
        if self.clock_basis not in {
            "download_completed_at_utc", "acquired_at_utc", LEGACY_CLOCK,
        }:
            raise ValueError("Unknown capture eligibility clock basis.")
        preferred = (
            ("download_completed_at_utc", self.download_completed_at_utc),
            ("acquired_at_utc", self.acquired_at_utc),
            (LEGACY_CLOCK, self.legacy_recovery_at_utc),
        )
        selected = next(((basis, value) for basis, value in preferred if value is not None), None)
        if selected is None or selected != (self.clock_basis, self.effective_eligibility_at_utc):
            raise ValueError("The effective eligibility clock does not match the retained clock hierarchy.")
        prices = (self.open, self.high, self.low, self.close)
        if any(not isinstance(value, Decimal) or not value.is_finite() or value <= 0 for value in prices):
            raise ValueError("Timeline OHLC values must be positive finite decimals.")
        if self.high < max(self.open, self.low, self.close) or self.low > min(self.open, self.high, self.close):
            raise ValueError("Timeline OHLC values are inconsistent.")
        if isinstance(self.volume, bool) or not isinstance(self.volume, int) or self.volume < 0:
            raise ValueError("Timeline source volume must be a nonnegative integer.")

    @cached_property
    def source_version(self) -> str:
        body = {
            "source_id": self.source_id,
            "instrument_id": self.instrument_id,
            "contract_id": self.contract_id,
            "expiry_date": self.expiry_date,
            "interval_start": _iso(self.interval_start),
            "interval_end": _iso(self.interval_end),
            "ohlcv": {
                "open": _decimal_text(self.open),
                "high": _decimal_text(self.high),
                "low": _decimal_text(self.low),
                "close": _decimal_text(self.close),
                "volume": self.volume,
            },
        }
        return hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()

    @property
    def candle_key(self) -> tuple[str, str, str, str, datetime, datetime]:
        return (
            self.source_id,
            self.instrument_id,
            self.contract_id,
            self.expiry_date,
            self.interval_start,
            self.interval_end,
        )

    @cached_property
    def _provenance_payload(self) -> dict:
        return {
            "capture_id": self.capture_id,
            "interval_minutes": self.interval_minutes,
            "source_version": self.source_version,
            "download_completed_at_utc": _iso(self.download_completed_at_utc),
            "acquired_at_utc": _iso(self.acquired_at_utc),
            "legacy_recovery_at_utc": _iso(self.legacy_recovery_at_utc),
            "effective_eligibility_at_utc": _iso(self.effective_eligibility_at_utc),
            "clock_basis": self.clock_basis,
            "ingested_at_utc": _iso(self.ingested_at_utc),
        }

    def provenance(self) -> dict:
        return dict(self._provenance_payload)


def _clock_fields(receipt: dict, recovered_at: datetime) -> tuple:
    from project_b_viewpoint_replay import _capture_eligibility_clock

    effective, basis = _capture_eligibility_clock(receipt, recovered_at)
    download = _parse_clock(receipt.get("download_completed_at_utc"), "download_completed_at_utc")
    acquired = _parse_clock(receipt.get("acquired_at_utc"), "acquired_at_utc")
    return download, acquired, _utc(recovered_at), _utc(effective), basis


def load_retained_observations(contract, store) -> tuple[list[TimelineObservation], dict]:
    """Revalidate all stored captures and project eligible source rows in memory."""
    from project_b_futures_store import ProjectBFuturesStoreError
    from project_b_viewpoint_replay import (
        _verify_persisted_rows,
        load_viewpoint_contract_capture,
    )

    captures = store.retained_captures(contract.instrument_id, contract.contract_id)
    observations: list[TimelineObservation] = []
    rejected_captures = []
    excluded_rows = {"outside_session": 0, "incomplete_at_capture": 0}
    source_rows = 0
    basis_counts = defaultdict(int)

    for capture in captures:
        capture_id = capture["source_sha256"]
        try:
            retained_metadata = capture["metadata"]
            if (retained_metadata.get("instrument_id") != contract.instrument_id
                    or retained_metadata.get("contract_id") != contract.contract_id
                    or retained_metadata.get("expiry_date") != contract.expiry_date
                    or retained_metadata.get("source_id") != contract.source_id):
                raise ProjectBFuturesStoreError(
                    "A retained capture's source metadata differs from its reviewed contract.")
            metadata, _bars, _sessions = load_viewpoint_contract_capture(
                contract,
                raw_bytes=capture["raw_bytes"],
                provenance=capture["provenance"],
                stored_at_utc=capture["ingested_at_utc"],
            )
            _verify_persisted_rows(
                metadata["raw_rows"], capture["normalized_rows"], contract,
                interval_minutes=metadata["interval_minutes"])
            source_rows += len(metadata["raw_rows"])
            recovered_at = datetime.fromisoformat(
                metadata["recovered_at"].replace("Z", "+00:00")
            )
            (downloaded_at, acquired_at, legacy_at,
             effective_at, clock_basis) = _clock_fields(capture["provenance"], recovered_at)
            basis_counts[clock_basis] += 1
            ingested_at = _parse_clock(capture["ingested_at_utc"], "ingested_at_utc")
            if ingested_at is None:
                raise ValueError("Stored capture ingestion clock is missing.")
            for row in metadata["raw_rows"]:
                if row["incomplete_at_acquisition"]:
                    excluded_rows["incomplete_at_capture"] += 1
                    continue
                if not row["eligible"]:
                    excluded_rows["outside_session"] += 1
                    continue
                observations.append(TimelineObservation(
                    source_id=contract.source_id,
                    instrument_id=contract.instrument_id,
                    contract_id=contract.contract_id,
                    expiry_date=contract.expiry_date,
                    interval_start=row["start"],
                    interval_end=row["end"],
                    open=row["prices"]["open"],
                    high=row["prices"]["high"],
                    low=row["prices"]["low"],
                    close=row["prices"]["close"],
                    volume=row["volume"],
                    capture_id=capture_id,
                    download_completed_at_utc=downloaded_at,
                    acquired_at_utc=acquired_at,
                    legacy_recovery_at_utc=legacy_at,
                    effective_eligibility_at_utc=effective_at,
                    clock_basis=clock_basis,
                    ingested_at_utc=ingested_at,
                    interval_minutes=metadata["interval_minutes"],
                ))
        except (ProjectBFuturesStoreError, KeyError, TypeError, ValueError) as exc:
            rejected_captures.append({
                "capture_id": capture_id,
                "reason": type(exc).__name__,
            })

    audit = {
        "capture_count": len(captures),
        "validated_capture_count": len(captures) - len(rejected_captures),
        "source_row_count": source_rows,
        "eligible_capture_row_count": len(observations),
        "clock_basis_capture_counts": dict(sorted(basis_counts.items())),
        "excluded_source_rows": excluded_rows,
        "rejected_captures": rejected_captures,
        "read_only": True,
    }
    return observations, audit


def _mode_allows(mode: str, observation: TimelineObservation) -> bool:
    if mode == ACQUISITION_AS_OF:
        return observation.clock_basis in ACQUISITION_CLOCKS
    if mode == LEGACY_RECOVERY_AS_OF:
        return observation.clock_basis == LEGACY_CLOCK
    return True


def _clock_strength(observation: TimelineObservation) -> int:
    return {
        "download_completed_at_utc": 3,
        "acquired_at_utc": 2,
        LEGACY_CLOCK: 1,
    }[observation.clock_basis]


def select_revision_timeline(
    observations: Iterable[TimelineObservation],
    *,
    replay_mode: str = LATEST_RETAINED,
    decision_cutoff: datetime | None = None,
    audit: dict | None = None,
) -> dict:
    """Select one deterministic version per candle without hiding ambiguity."""
    if replay_mode not in REPLAY_MODES:
        raise ValueError("Unsupported Project B historical replay mode.")
    observations = tuple(sorted(
        observations,
        key=lambda item: (
            item.candle_key,
            item.effective_eligibility_at_utc,
            item.source_version,
            item.capture_id,
            item.clock_basis,
        ),
    ))
    if replay_mode == LATEST_RETAINED:
        if decision_cutoff is not None:
            raise ValueError("LATEST_RETAINED does not accept a decision cutoff.")
        decision_cutoff = max(
            (item.effective_eligibility_at_utc for item in observations),
            default=None,
        )
        cutoff_kind = "LATEST_RETAINED_CLOCK_FRONTIER"
    else:
        if decision_cutoff is None:
            raise ValueError("As-of replay modes require an explicit decision_cutoff_utc.")
        decision_cutoff = _utc(decision_cutoff)
        cutoff_kind = "OWNER_SELECTED_DECISION_CUTOFF"

    excluded_counts = defaultdict(int)
    excluded_samples = []
    eligible = []
    for observation in observations:
        reason = None
        if not _mode_allows(replay_mode, observation):
            reason = "CLOCK_BASIS_EXCLUDED_BY_MODE"
        elif observation.interval_end > observation.effective_eligibility_at_utc:
            reason = "CANDLE_NOT_COMPLETE_AT_CAPTURE"
        elif decision_cutoff is not None and observation.interval_end > decision_cutoff:
            reason = "CANDLE_NOT_COMPLETE_AT_DECISION_CUTOFF"
        elif decision_cutoff is not None and observation.effective_eligibility_at_utc > decision_cutoff:
            reason = "CAPTURE_CLOCK_AFTER_DECISION_CUTOFF"
        if reason:
            excluded_counts[reason] += 1
            if len(excluded_samples) < 100:
                excluded_samples.append({
                    "instrument_id": observation.instrument_id,
                    "contract_id": observation.contract_id,
                    "interval_start_utc": _iso(observation.interval_start),
                    "capture_id": observation.capture_id,
                    "reason": reason,
                })
        else:
            eligible.append(observation)

    by_candle = defaultdict(list)
    for observation in eligible:
        by_candle[observation.candle_key].append(observation)

    selected = []
    revision_history = []
    unresolved = []
    historical_conflicts = []
    for candle_key, versions in sorted(by_candle.items(), key=lambda item: item[0]):
        by_version = defaultdict(dict)
        for observation in versions:
            # A capture id can only contribute once to an identical candle version.
            by_version[observation.source_version][observation.capture_id] = observation

        version_details = []
        latest_by_version = {}
        first_by_version = {}
        for version_id, provenance_by_capture in by_version.items():
            references = sorted(
                provenance_by_capture.values(),
                key=lambda item: (
                    item.effective_eligibility_at_utc,
                    _clock_strength(item),
                    item.capture_id,
                ),
            )
            first_by_version[version_id] = references[0].effective_eligibility_at_utc
            latest = max(
                references,
                key=lambda item: (
                    item.effective_eligibility_at_utc,
                    _clock_strength(item),
                    item.capture_id,
                ),
            )
            latest_by_version[version_id] = latest
            version_details.append({
                "source_version": version_id,
                "first_observed_at_utc": _iso(references[0].effective_eligibility_at_utc),
                "latest_observed_at_utc": _iso(latest.effective_eligibility_at_utc),
                "provenance": [item.provenance() for item in references],
            })

        time_versions = defaultdict(set)
        for version_id, provenance_by_capture in by_version.items():
            for observation in provenance_by_capture.values():
                time_versions[observation.effective_eligibility_at_utc].add(version_id)
        for conflict_time, conflict_versions in sorted(time_versions.items()):
            if len(conflict_versions) > 1:
                conflict = {
                    "source_id": candle_key[0],
                    "instrument_id": candle_key[1],
                    "contract_id": candle_key[2],
                    "expiry_date": candle_key[3],
                    "interval_start_utc": _iso(candle_key[4]),
                    "interval_end_utc": _iso(candle_key[5]),
                    "effective_eligibility_at_utc": _iso(conflict_time),
                    "conflicting_source_versions": sorted(conflict_versions),
                }
                historical_conflicts.append(conflict)

        latest_time = max(item.effective_eligibility_at_utc for item in latest_by_version.values())
        leaders = sorted(
            (version_id for version_id, item in latest_by_version.items()
             if item.effective_eligibility_at_utc == latest_time)
        )
        ordered_first_times = sorted(set(first_by_version.values()))
        tied_first_times = {
            instant for instant in ordered_first_times
            if sum(value == instant for value in first_by_version.values()) > 1
        }
        indexed = sorted(by_version, key=lambda version_id: (first_by_version[version_id], version_id))
        revision_index = {
            version_id: None if any(first_by_version[version_id] >= tied for tied in tied_first_times)
            else indexed.index(version_id) + 1
            for version_id in indexed
        }
        for detail in version_details:
            version_id = detail["source_version"]
            detail["revision_index"] = revision_index[version_id]
            detail["revision_status"] = (
                "ORIGINAL" if revision_index[version_id] == 1
                else "REVISED" if revision_index[version_id] is not None
                else "ORDER_AMBIGUOUS"
            )

        history_record = {
            "source_id": candle_key[0],
            "instrument_id": candle_key[1],
            "contract_id": candle_key[2],
            "expiry_date": candle_key[3],
            "interval_start_utc": _iso(candle_key[4]),
            "interval_end_utc": _iso(candle_key[5]),
            "retained_revision_count": len(by_version),
            "versions": sorted(
                version_details,
                key=lambda item: (
                    item["first_observed_at_utc"],
                    item["source_version"],
                ),
            ),
        }
        revision_history.append(history_record)

        if len(leaders) > 1:
            conflict = next(
                (item for item in historical_conflicts
                 if item["source_id"] == candle_key[0]
                 and item["instrument_id"] == candle_key[1]
                 and item["contract_id"] == candle_key[2]
                 and item["interval_start_utc"] == _iso(candle_key[4])
                 and item["effective_eligibility_at_utc"] == _iso(latest_time)),
                None,
            )
            if conflict is None:
                conflict = {
                    "source_id": candle_key[0],
                    "instrument_id": candle_key[1],
                    "contract_id": candle_key[2],
                    "expiry_date": candle_key[3],
                    "interval_start_utc": _iso(candle_key[4]),
                    "interval_end_utc": _iso(candle_key[5]),
                    "effective_eligibility_at_utc": _iso(latest_time),
                    "conflicting_source_versions": leaders,
                }
            unresolved.append(conflict)
            continue

        version_id = leaders[0]
        chosen = latest_by_version[version_id]
        selected.append({
            "source_id": chosen.source_id,
            "instrument_id": chosen.instrument_id,
            "contract_id": chosen.contract_id,
            "expiry_date": chosen.expiry_date,
            "interval_start": chosen.interval_start,
            "interval_end": chosen.interval_end,
            "open": chosen.open,
            "high": chosen.high,
            "low": chosen.low,
            "close": chosen.close,
            "volume": chosen.volume,
            "capture_id": chosen.capture_id,
            "source_version": version_id,
            "effective_eligibility_at_utc": chosen.effective_eligibility_at_utc,
            "clock_basis": chosen.clock_basis,
            "ingested_at_utc": chosen.ingested_at_utc,
            "selected_revision": revision_index[version_id],
            "revision_status": (
                "ORIGINAL" if revision_index[version_id] == 1
                else "REVISED" if revision_index[version_id] is not None
                else "ORDER_AMBIGUOUS"
            ),
            "retained_revision_count": len(by_version),
            "source_provenance": [
                item.provenance()
                for item in sorted(
                    by_version[version_id].values(),
                    key=lambda item: (item.effective_eligibility_at_utc, item.capture_id),
                )
            ],
        })

    selected.sort(key=lambda item: (
        item["source_id"], item["instrument_id"], item["contract_id"],
        item["interval_start"], item["source_version"],
    ))
    return {
        "replay_mode": replay_mode,
        "decision_cutoff_utc": _iso(decision_cutoff),
        "decision_cutoff_kind": cutoff_kind,
        "effective_eligibility_clock": (
            "Recorded local capture completion/acquisition; provider publication time is unknown."
            if replay_mode == ACQUISITION_AS_OF
            else "Legacy audit-recovery time only; not evidence of historical market availability."
            if replay_mode == LEGACY_RECOVERY_AS_OF
            else "Latest retained capture frontier; not a point-in-time market-data claim."
        ),
        "selected_observation_count": len(selected),
        "ambiguous_candle_count": len(unresolved),
        "historical_conflict_count": len(historical_conflicts),
        "excluded_observation_counts": dict(sorted(excluded_counts.items())),
        "excluded_observation_samples": excluded_samples,
        "unresolved_ambiguities": unresolved,
        "historical_conflicts": historical_conflicts,
        "selected_observations": selected,
        "revision_history": revision_history,
        "coverage_limitations": [
            "Provider publication and live-versus-delayed status are not retained.",
            "Acquisition clocks establish local capture availability only, not broker publication time.",
            "Legacy recovery clocks are limited audit-recovery evidence, not market-time availability.",
            "Missing intervals and volume semantics remain unresolved; no candles or volume are imputed.",
        ],
        "capture_audit": audit or {},
        "read_only": True,
    }


def _session_for(session_date: str) -> SessionWindow:
    day = date.fromisoformat(session_date)
    return SessionWindow(
        session_id=f"JSE-EDM-{session_date}",
        session_date=session_date,
        open_time=datetime.combine(day, time(8, 30), tzinfo=SAST),
        close_time=datetime.combine(day, time(17, 30), tzinfo=SAST),
        calendar_version=CALENDAR_VERSION,
    )


def _to_intraday_bars(selected: list[dict], cutoff: datetime, source_id: str) -> tuple:
    policy = SourcePolicy(
        source_id=source_id,
        authority_tier=3,
        access_mode="manual_research",
        data_grade=DataGrade.RESEARCH,
        max_age_seconds=315360000,
        availability_basis="capture_clock",
        status="EFFECTIVE_CAPTURE_CLOCK_PROVIDER_PUBLICATION_UNKNOWN",
    )
    bars = []
    for item in selected:
        start = item["interval_start"]
        end = item["interval_end"]
        session_date = start.astimezone(SAST).date().isoformat()
        bars.append(IntradayBar(
            instrument_id=item["instrument_id"],
            interval_start=start,
            event_time=end,
            available_time=item["effective_eligibility_at_utc"],
            decision_time=cutoff,
            ingestion_timestamp=item["ingested_at_utc"],
            session_id=f"JSE-EDM-{session_date}",
            session_date=session_date,
            timeframe=f"{int((end - start).total_seconds() // 60)}m",
            source=policy,
            open=float(item["open"]),
            high=float(item["high"]),
            low=float(item["low"]),
            close=float(item["close"]),
            volume=float(item["volume"]),
            source_timestamp=start,
            market_state="OPEN",
        ))
    return tuple(bars)


def build_revision_aware_packet(
    contract,
    *,
    store,
    replay_mode: str,
    decision_cutoff: datetime | None,
    timeframe: str,
    hypothesis_id: str,
    opening_range_bars: int = 3,
) -> dict:
    """Build the existing chart/API packet from exactly the selected timeline."""
    from project_b_external_replay import _bar_dict, _signal_dict
    from project_b_replay import HYPOTHESIS_NAMES

    if timeframe not in {"5m", "15m", "30m"}:
        raise ValueError("Supported display intervals are 5m, 15m and 30m.")
    if hypothesis_id not in HYPOTHESIS_NAMES:
        raise ValueError("Choose one of the four Project B candidate hypotheses.")
    if isinstance(opening_range_bars, bool) or not 1 <= int(opening_range_bars) <= 10:
        raise ValueError("Opening-range length must be between 1 and 10 completed bars.")
    observations, audit = load_retained_observations(contract, store)
    target_minutes = int(timeframe[:-1])
    candidate_intervals = (30, 5) if target_minutes == 30 else (5,)
    timeline = None
    source_interval_minutes = None
    last_candidate_timeline = None
    for interval_minutes in candidate_intervals:
        interval_observations = [
            item for item in observations if item.interval_minutes == interval_minutes
        ]
        candidate_timeline = select_revision_timeline(
            interval_observations,
            replay_mode=replay_mode,
            decision_cutoff=decision_cutoff,
            audit=audit,
        )
        last_candidate_timeline = candidate_timeline
        if candidate_timeline["selected_observations"]:
            timeline = candidate_timeline
            source_interval_minutes = interval_minutes
            break
    if timeline is None:
        if target_minutes < 30 and any(item.interval_minutes == 30 for item in observations) \
                and not any(item.interval_minutes == 5 for item in observations):
            raise ValueError(
                "Only native 30-minute ViewPoint candles are retained; smaller intervals cannot be reconstructed.")
        timeline = last_candidate_timeline or select_revision_timeline(
            (), replay_mode=replay_mode, decision_cutoff=decision_cutoff, audit=audit)
        raise NoEligibleTimelineObservations(timeline)
    if target_minutes < source_interval_minutes or target_minutes % source_interval_minutes:
        raise ValueError(
            f"Native {source_interval_minutes}m ViewPoint candles cannot be reduced to {timeframe}.")
    timeline["source_interval_minutes"] = source_interval_minutes
    selected = timeline["selected_observations"]
    if not selected:
        raise NoEligibleTimelineObservations(timeline)
    timeline_public = dict(timeline)
    timeline_public["selected_observations"] = [
        {
            **item,
            "interval_start": _iso(item["interval_start"]),
            "interval_end": _iso(item["interval_end"]),
            "open": _decimal_text(item["open"]),
            "high": _decimal_text(item["high"]),
            "low": _decimal_text(item["low"]),
            "close": _decimal_text(item["close"]),
            "effective_eligibility_at_utc": _iso(item["effective_eligibility_at_utc"]),
            "ingested_at_utc": _iso(item["ingested_at_utc"]),
        }
        for item in selected
    ]
    cutoff = datetime.fromisoformat(timeline["decision_cutoff_utc"].replace("Z", "+00:00"))
    native_bars = _to_intraday_bars(selected, cutoff, contract.source_id)
    latest = max(native_bars, key=lambda bar: (bar.event_time, bar.record_id))
    sessions = tuple(sorted(
        (_session_for(value) for value in {bar.session_date for bar in native_bars}),
        key=lambda item: item.open_time,
    ))
    display_result = aggregate(native_bars, sessions, timeframe, cutoff)
    session = next(item for item in sessions if item.session_id == latest.session_id)
    evaluation_bars = tuple(bar for bar in native_bars if bar.session_id == session.session_id)
    hypothesis_inputs = evaluation_bars
    if hypothesis_id == "vwap_trend_continuation":
        from dataclasses import replace
        hypothesis_inputs = tuple(replace(bar, volume=None) for bar in evaluation_bars)
    if source_interval_minutes == 5:
        signal = evaluate_hypothesis(
            hypothesis_id,
            contract.instrument_id,
            hypothesis_inputs,
            cutoff,
            session,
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

    selected_by_record_id = {
        bar.record_id: item for bar, item in zip(native_bars, selected)
    }
    bars_payload = []
    for bar in native_bars:
        item = selected_by_record_id[bar.record_id]
        payload = _bar_dict(bar)
        payload.update({
            "capture_id": item["capture_id"],
            "source_version": item["source_version"],
            "effective_eligibility_at_utc": _iso(item["effective_eligibility_at_utc"]),
            "clock_basis": item["clock_basis"],
            "selected_revision": item["selected_revision"],
            "revision_status": item["revision_status"],
            "retained_revision_count": item["retained_revision_count"],
            "source_provenance": item["source_provenance"],
        })
        bars_payload.append(payload)

    source_hash = hashlib.sha256(json.dumps(
        [(item["interval_start"].isoformat(), item["source_version"], item["capture_id"])
         for item in selected],
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")).hexdigest()
    identity = {
        "source_hash": source_hash,
        "contract_id": contract.contract_id,
        "replay_mode": replay_mode,
        "decision_cutoff_utc": timeline["decision_cutoff_utc"],
        "timeframe": timeframe,
        "hypothesis_id": hypothesis_id,
        "opening_range_bars": int(opening_range_bars),
    }
    replay_id = hashlib.sha256(
        json.dumps(identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    all_provenance = [
        provenance
        for item in selected
        for provenance in item["source_provenance"]
    ]
    latest_provenance = max(
        all_provenance,
        key=lambda item: (item["effective_eligibility_at_utc"], item["capture_id"]),
    )
    stored_at = datetime.fromisoformat(latest_provenance["ingested_at_utc"].replace("Z", "+00:00"))
    source_age_seconds = max(0, int((datetime.now(UTC) - latest.event_time).total_seconds()))
    warnings = list(display_result.warnings)
    if timeline["ambiguous_candle_count"]:
        warnings.append(f"AMBIGUOUS_CANDLES_EXCLUDED:{timeline['ambiguous_candle_count']}")
    if timeline["historical_conflict_count"]:
        warnings.append(f"HISTORICAL_REVISION_ORDER_CONFLICTS:{timeline['historical_conflict_count']}")
    if audit["excluded_source_rows"]["outside_session"]:
        warnings.append(
            f"OUTSIDE_SESSION_ROWS_EXCLUDED:{audit['excluded_source_rows']['outside_session']}"
        )
    if audit["excluded_source_rows"]["incomplete_at_capture"]:
        warnings.append(
            f"INCOMPLETE_AT_CAPTURE_ROWS_EXCLUDED:{audit['excluded_source_rows']['incomplete_at_capture']}"
        )
    return {
        "replay_id": replay_id,
        "fixture": {
            "id": f"viewpoint-{contract.contract_id.lower()}-revision-timeline-v1",
            "title": f"ViewPoint {contract.contract_id} revision-aware retained timeline",
            "data_state": "REPLAY_NATIVE_VIEWPOINT_TIMELINE",
            "instrument_id": contract.instrument_id,
            "contract_id": contract.contract_id,
            "expiry_date": contract.expiry_date,
            "session_date": latest.session_date,
            "source_id": contract.source_id,
            "sha256": source_hash,
            "source_timezone": "UTC (Z in Date column)",
            "display_timezone": "Africa/Johannesburg",
            "acquired_at": latest_provenance["effective_eligibility_at_utc"],
            "persistence_state": "PERSISTED_LOCAL_CAPTURE",
            "persistence_validation": "RAW_CSV_AND_NORMALIZED_ROWS_EQUAL",
            "persisted_at_utc": _iso(stored_at),
            "persisted_at_sast": stored_at.astimezone(SAST).isoformat(timespec="microseconds"),
            "source_file_created_at": None,
            "source_file_last_write_at": None,
            "market_data_status": "Historical capture; live versus delayed status unknown.",
            "latest_completed_bar_end_utc": _iso(latest.event_time),
            "source_age_seconds": source_age_seconds,
            "freshness_state": "STALE" if source_age_seconds > 900 else "RECENT_DELAY_UNVERIFIED",
            "source_timestamp_semantics": (
                f"UTC source Date is mapped to {source_interval_minutes}-minute interval starts by the "
                "operator CSV convention; provider boundary semantics remain unverified."
            ),
            "availability_semantics": timeline["effective_eligibility_clock"],
            "eligibility_cutoff_utc": timeline["decision_cutoff_utc"],
            "eligibility_clock_basis": latest_provenance["clock_basis"],
            "volume_semantics": "Raw ViewPoint Volume column; contract-count meaning unverified.",
            "price_units": "Raw futures index points; no share-cent conversion.",
            "data_grade": DataGrade.RESEARCH.value,
            "bars_1m_count": 0,
            "source_rows_count": audit["source_row_count"],
            "source_interval_minutes": source_interval_minutes,
            "eligible_bars_count": len(native_bars),
            "eligible_bars_5m_count": len(native_bars) if source_interval_minutes == 5 else 0,
            "eligible_bars_30m_count": len(native_bars) if source_interval_minutes == 30 else 0,
            "outside_session_rows": audit["excluded_source_rows"]["outside_session"],
            "signal_bar_index": len(native_bars) - 1,
            "display_timeframe": timeframe,
            "base_timeframe": f"{source_interval_minutes}m",
            "display_bar_basis": (
                "NATIVE" if target_minutes == source_interval_minutes
                else f"AGGREGATED_FROM_NATIVE_{source_interval_minutes}M"
            ),
            "bars_native": bars_payload,
            "bars_5m": bars_payload if source_interval_minutes == 5 else [],
            "bars_30m": bars_payload if source_interval_minutes == 30 else [],
            "display_bars": [_bar_dict(bar) for bar in display_result.bars],
            "aggregate_warnings": list(dict.fromkeys(warnings)),
            "revision_timeline": timeline_public,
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
            "missing_components": [
                "current account contract terms",
                "current margin",
                "complete account transaction costs",
            ],
        },
        "lifecycle": None,
    }
