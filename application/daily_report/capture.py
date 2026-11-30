"""Read bounded local ShareData refresh receipts, without starting a capture."""
from datetime import datetime, time
from hashlib import sha256
import json
from pathlib import Path
import re
from .report import SAST


def latest_capture(root, now):
    folder = Path(root) / 'runtime' / 'local-swing-data' / 'zebra-refresh-receipts'
    candidates = []
    try:
        for path in folder.glob('*.json'):
            try:
                if path.stat().st_size > 8_000_000:
                    continue
                with path.open('rb') as stream:
                    raw = stream.read(8_000_001)
                if len(raw) > 8_000_000:
                    continue
                data = json.loads(raw)
                if data.get('schema') != 'zebra-source-refresh-v1':
                    continue
                started = datetime.fromisoformat(data['started_at'].replace('Z', '+00:00'))
                finished = datetime.fromisoformat(data['finished_at'].replace('Z', '+00:00'))
                if started.utcoffset() is None or finished.utcoffset() is None or finished > now or finished < started:
                    continue
                local = started.astimezone(SAST)
                if local.date() != now.astimezone(SAST).date() or local.time().replace(tzinfo=None) < time(7, 30):
                    continue
                candidates.append((finished, raw, data))
            except (OSError, ValueError, TypeError, KeyError):
                continue
    except OSError:
        return {'state': 'UNAVAILABLE', 'instruments': {}}
    if not candidates:
        return {'state': 'NO_CURRENT_RECEIPT', 'instruments': {}}
    finished, raw, receipt = max(candidates, key=lambda x: x[0])
    result = {}
    rows = receipt.get('results', [])
    if not isinstance(rows, list):
        return {'state': 'INVALID_RECEIPT', 'instruments': {}}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get('capture'), dict):
            continue
        key, capture = row.get('instrument'), row.get('capture') or {}
        if not isinstance(key, str) or not key.replace('_', '').isalnum():
            continue
        symbol, digest = row.get('symbol'), capture.get('capture_sha256')
        verified = False
        if (capture.get('state') == 'CAPTURED' and isinstance(symbol, str) and re.fullmatch('[A-Z][A-Z0-9]{1,7}', symbol)
                and isinstance(digest, str) and re.fullmatch('[0-9a-f]{64}', digest)):
            capture_folder = Path(root) / 'runtime' / 'local-swing-data' / 'sharedata-prices'
            try:
                with (capture_folder / (symbol + '-' + digest + '.json')).open('rb') as source:
                    raw_capture = source.read(8_000_001)
                content = json.loads(raw_capture)
                data_rows = content.get('rows', [])
                verified = (len(raw_capture) <= 8_000_000 and sha256(raw_capture).hexdigest() == digest
                            and content.get('schema') == 'sharedata-chart-capture-v1'
                            and content.get('provider') == 'SHAREDATA' and content.get('symbol') == symbol
                            and isinstance(data_rows, list) and bool(data_rows)
                            and data_rows[-1].get('session') == capture.get('last')
                            and content.get('acquired_at') == capture.get('acquired_at'))
            except (OSError, ValueError, TypeError, AttributeError):
                verified = False
        if key in result:
            result[key] = {'state': 'DUPLICATE_IDENTITY', 'capture_file_verified': False}
        else:
            result[key] = {'state': capture.get('state'), 'last_session': capture.get('last'),
                           'acquired_at': capture.get('acquired_at'), 'capture_sha256': digest,
                           'capture_file_verified': verified}
    return {'state': 'AVAILABLE', 'started_at': receipt['started_at'], 'finished_at': finished.isoformat(),
            'receipt_sha256': sha256(raw).hexdigest(), 'instruments': result,
            'failed_or_unverified': sum(1 for item in result.values() if item.get('state') != 'CAPTURED' or not item.get('capture_file_verified')),
            'qualification': 'Capture file hash, instrument symbol and last session checked against the refresh receipt; source identity and each raw field were not independently rechecked here.'}
