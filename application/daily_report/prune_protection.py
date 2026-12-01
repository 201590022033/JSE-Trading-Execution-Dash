"""Keep alert bars until a hash-verified report has preserved their outcome."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3


def pending_instruments(root, monitor_path):
    """Return unresolved instruments, or None when safe pruning cannot be verified."""
    database = Path(monitor_path)
    if not database.is_file():
        return set()
    try:
        with closing(sqlite3.connect(database.resolve().as_uri() + '?mode=ro', uri=True, timeout=5)) as db:
            pending = {(str(row[0]), row[1], row[2]) for row in db.execute(
                'SELECT id,instrument,observed_at FROM monitor_events')}
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='monitor_tier_upgrades'").fetchone():
                pending.update(('upgrade:' + str(row[0]), row[1], row[2]) for row in db.execute(
                    'SELECT id,instrument,observed_at FROM monitor_tier_upgrades'))
        for path in (Path(root) / 'runtime/daily-report').glob('*/snapshot.json'):
            try:
                if path.stat().st_size > 16_000_000:
                    continue
                raw = path.read_bytes()
                if sha256(raw).hexdigest() != path.with_name('snapshot.sha256').read_text(encoding='ascii').strip():
                    continue
                snapshot = json.loads(raw)
                if snapshot.get('schema') != 'daily-report-v1':
                    continue
                for score in snapshot.get('scorecard', []):
                    if isinstance(score, dict):
                        pending.discard((str(score.get('id')), score.get('instrument'), score.get('observed_at')))
            except (OSError, ValueError, TypeError, AttributeError):
                continue
        return {item[1] for item in pending if item[1]}
    except (OSError, sqlite3.Error):
        return None
