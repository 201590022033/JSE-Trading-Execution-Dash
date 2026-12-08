"""Persist accepted ViewPoint futures captures in the isolated Project B store.

The optional watch mode ingests collector-owned exports without controlling the
browser or asking the owner to download files. Raw exports stay untouched.
"""

import argparse
import json
import sqlite3
import time
from pathlib import Path
from time import monotonic
from zoneinfo import ZoneInfo

from project_b_futures_store import (ProjectBFuturesStoreError,
                                     ingest_verified_viewpoint_contract_capture)
from project_b_viewpoint_replay import (ALSI_CAPTURE_CONTRACT, CAPTURE_PATH,
                                        VERIFIED_CAPTURE_CONTRACTS)


def ingest_capture(capture, receipt, store):
    provenance = json.loads(receipt.read_text(encoding="utf-8"))
    if not isinstance(provenance, dict):
        raise ValueError("Invalid futures capture receipt")
    contract_id = provenance.get("contract_id")
    if not contract_id and capture.resolve() == CAPTURE_PATH.resolve():
        contract_id = ALSI_CAPTURE_CONTRACT.contract_id
    contract = VERIFIED_CAPTURE_CONTRACTS.get(contract_id)
    if contract is None:
        raise ValueError("Unregistered futures contract in capture receipt")
    if provenance.get("instrument_id") != contract.instrument_id:
        raise ValueError("Futures capture instrument differs from its contract")
    return ingest_verified_viewpoint_contract_capture(
        contract, path=capture, receipt_path=receipt, store_path=store)


def ingest_available(folder, store, seen):
    """Process complete raw/receipt pairs; one bad contract cannot block others."""
    for capture in sorted(folder.glob("*.csv")):
        receipt = Path(str(capture) + ".provenance.json")
        if not receipt.is_file():
            continue
        signature = (capture.stat().st_size, capture.stat().st_mtime_ns,
                     receipt.stat().st_size, receipt.stat().st_mtime_ns)
        previous = seen.get(str(capture))
        if previous and previous[0] == signature and (
                previous[1] == 'ok' or monotonic() - previous[2] < 30):
            continue
        try:
            result = ingest_capture(capture, receipt, store)
            print(json.dumps({"capture": capture.name, "result": result}, sort_keys=True), flush=True)
            seen[str(capture)] = (signature, 'ok', monotonic())
        except (OSError, ValueError, TypeError, sqlite3.Error,
                ProjectBFuturesStoreError) as exc:
            # Do not log browser URLs, raw CSV contents or local account details.
            print(json.dumps({"capture": capture.name, "state": "INGEST_UNAVAILABLE",
                              "error_type": type(exc).__name__}), flush=True)
            seen[str(capture)] = (signature, 'retry', monotonic())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path, help="Optional path to the retained, hash-pinned raw export")
    parser.add_argument("--receipt", type=Path, help="Optional path to its audit provenance receipt")
    parser.add_argument("--store", type=Path, help="Optional isolated futures SQLite destination")
    parser.add_argument("--watch", type=Path, help="Watch an isolated collector capture directory")
    parser.add_argument("--poll-seconds", type=float, default=3.0)
    args = parser.parse_args()
    if args.watch:
        if args.capture or args.receipt or args.store is None or not args.store.is_absolute():
            parser.error("--watch requires an absolute --store and cannot use --capture or --receipt")
        if args.poll_seconds < 1 or args.poll_seconds > 60:
            parser.error("--poll-seconds must be between 1 and 60")
        seen = {}
        while True:
            ingest_available(args.watch, args.store, seen)
            time.sleep(args.poll_seconds)
    if args.receipt and not args.capture:
        parser.error("--receipt requires --capture")
    capture = args.capture or CAPTURE_PATH
    receipt = args.receipt or Path(str(capture) + ".provenance.json")
    result = ingest_capture(capture, receipt, args.store)
    if result.get("ingested_at_utc"):
        from datetime import datetime
        result["ingested_at_sast"] = datetime.fromisoformat(
            result["ingested_at_utc"].replace("Z", "+00:00")).astimezone(
                ZoneInfo("Africa/Johannesburg")).isoformat(timespec="microseconds")
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
