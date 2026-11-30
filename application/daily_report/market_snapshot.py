"""Read retained market observations without creating or migrating stores."""
from contextlib import closing
from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import re
import sqlite3

from application.strategy_radar.intraday_store import merge_bars
from application.strategy_radar.market_status import quote_status
from application.strategy_radar.quotes import QuoteCandidate, QuoteKind, select_quote


def _rows(root, name, query, instrument):
    if not re.fullmatch(r'[A-Z0-9][A-Z0-9._-]{0,79}', instrument):
        raise ValueError('Invalid instrument')
    path = Path(root) / 'runtime' / 'local-swing-data' / 'strategy-radar' / name
    if not path.is_file():
        raise FileNotFoundError(name)
    with closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True, timeout=5)) as db:
        return [json.loads(row[0]) for row in db.execute(query, (instrument,)).fetchall()]


def read_intraday(root, instrument):
    records = _rows(root, 'intraday.sqlite3', 'SELECT payload FROM bars WHERE instrument=? ORDER BY session,digest', instrument)
    return {**merge_bars(records), 'live_execution': False}


def read_quote(root, instrument, now):
    records = _rows(root, 'quotes.sqlite3', 'SELECT payload FROM quotes WHERE instrument=? ORDER BY receipt DESC LIMIT 100', instrument)
    candidates = []
    for body in records:
        candidates.append(QuoteCandidate(body['instrument'], body['provider'],
            datetime.fromisoformat(body['source_time']) if body.get('source_time') else None,
            datetime.fromisoformat(body['received_at']), QuoteKind(body['kind']), body['unit'],
            **{field: Decimal(str(body[field])) if body.get(field) is not None else None for field in ('bid', 'ask', 'last')},
            delay_seconds=body.get('delay_seconds'), source_ref=body.get('source_ref')))
    result = select_quote(instrument, candidates, now, max_age_seconds=1800)
    result['freshness_policy'] = {'view': 'swing', 'max_source_age_seconds': 1800}
    result['typed_status'] = quote_status(result)
    return result
