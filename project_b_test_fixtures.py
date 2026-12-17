"""Synthetic five-minute ViewPoint input for isolated replay and timeline tests.

Callers supply a temporary directory. These rows are generated from a sequence,
never from a private export. They do not change the reviewed capture registry.
"""
import csv
import hashlib
import io
import json
from datetime import datetime, timedelta, timezone

from project_b_viewpoint_replay import ALMI_CAPTURE_CONTRACT, ALSI_CAPTURE_CONTRACT


def synthetic_capture(folder, contract=ALSI_CAPTURE_CONTRACT, *, downloaded_at=None):
    if contract == ALSI_CAPTURE_CONTRACT:
        # One after-hours row, 101 eligible on Thursday and 52 on Friday.
        ranges = ((3, 7, 5, 102), (4, 6, 30, 52))
        base_price = 50000
        recovered = "2026-12-04T12:00:00Z"
        details = {"displayed_expiry": contract.expiry_date, "source_id": contract.source_id}
    elif contract == ALMI_CAPTURE_CONTRACT:
        # Legacy receipt with one pre-open row and one candle still forming.
        ranges = ((4, 6, 25, 13),)
        base_price = 80000
        recovered = downloaded_at = "2026-12-04T07:28:00Z"
        details = {
            "source_id": "IRESS_VIEWPOINT_NATIVE_CSV_UNREVIEWED",
            "displayed_expiry": None,
            "worksheet_name": "ALMI",
            "request_id": "a" * 32,
            "widget_id": "Chart_1",
            "suggested_filename": f"synthetic-{contract.contract_id}.csv",
            "acquired_at_utc": recovered,
        }
    else:
        raise ValueError("Unsupported synthetic contract")

    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, quoting=csv.QUOTE_ALL)
    writer.writerow(("Date", "Open", "High", "Low", "Close",
                     "% Change", "% Change vs Average", "Volume"))
    count = 0
    for day, hour, minute, length in ranges:
        start = datetime(2026, 12, day, hour, minute, tzinfo=timezone.utc)
        for index in range(length):
            stamp = start + timedelta(minutes=5 * index)
            price = base_price + count
            writer.writerow((stamp.strftime("%Y-%m-%dT%H:%M:%SZ"),
                             f"{price:,}", f"{price + 3:,}", f"{price - 2:,}",
                             f"{price + 1:,}", "0", "0", 10 + count))
            count += 1
    raw = buffer.getvalue().encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    assert digest != contract.reviewed_sha256
    receipt = {
        "test_fixture": "synthetic",
        "sha256": digest,
        "byte_count": len(raw),
        "instrument_id": contract.instrument_id,
        "contract_id": contract.contract_id,
        "interval_minutes": 5,
        "source_rows": count,
        "latest_source_start_utc": stamp.isoformat(),
        "recovered_into_audit_workspace_at": recovered,
        **details,
    }
    if downloaded_at:
        receipt["download_completed_at_utc"] = downloaded_at
    path = folder / f"synthetic-{contract.instrument_id}.csv"
    with path.open("xb") as output:
        output.write(raw)
    with path.with_suffix(".csv.provenance.json").open("x", encoding="utf-8") as output:
        json.dump(receipt, output)
    return path, digest
