"""Read retained monitor records without constructing or migrating its store."""
from datetime import datetime, timezone
from contextlib import closing
import json
from pathlib import Path
import sqlite3


def read_monitor(root, now):
    folder = Path(root) / 'runtime' / 'local-swing-data' / 'strategy-radar'
    database = folder / 'monitor.sqlite3'
    if not database.is_file():
        return {'state': 'UNAVAILABLE', 'reason': 'MONITOR_STORE_MISSING'}
    try:
        with closing(sqlite3.connect(database.resolve().as_uri() + '?mode=ro', uri=True, timeout=5)) as db:
            db.row_factory = sqlite3.Row
            config = db.execute('SELECT enabled,profile,last_check,last_status,lease_owner,lease_until FROM monitor_config WHERE id=1').fetchone()
            if not config:
                return {'state': 'UNAVAILABLE', 'reason': 'MONITOR_CONFIG_MISSING'}
            config = dict(config)
            rows = db.execute('SELECT id,instrument,state,observed_at,trace FROM monitor_events ORDER BY id DESC LIMIT 100').fetchall()
            upgrades = []
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='monitor_tier_upgrades'").fetchone():
                upgrades = db.execute('SELECT id,instrument,state,observed_at,trace FROM monitor_tier_upgrades ORDER BY id DESC LIMIT 100').fetchall()
        events, invalid = [], 0
        for row, is_upgrade in [(row, False) for row in rows] + [(row, True) for row in upgrades]:
            item = dict(row)
            if is_upgrade:
                item['id'] = 'upgrade:' + str(item['id'])
                item['event_kind'] = 'TIER_UPGRADE'
            try:
                item['trace'] = json.loads(item['trace'])
                if not isinstance(item['trace'], dict):
                    raise ValueError('invalid trace')
                events.append(item)
            except (ValueError, TypeError):
                invalid += 1
        events.sort(key=lambda event: event.get('observed_at') or '', reverse=True)
        events = events[:100]
        try:
            expiry = datetime.fromisoformat(config['lease_until'].replace('Z', '+00:00'))
            running = bool(config['enabled'] and config['lease_owner'] and expiry.utcoffset() is not None and expiry > now.astimezone(timezone.utc))
        except (ValueError, TypeError, AttributeError):
            running = False
        try:
            collection = json.loads((folder / 'viewpoint-collection.json').read_text(encoding='utf-8'))
            collection = {key: collection.get(key) for key in ('checked_at', 'state')}
        except (OSError, ValueError, TypeError, AttributeError):
            collection = None
        public_config = {key: config.get(key) for key in ('enabled', 'profile', 'last_check', 'last_status')}
        return {'state': 'PARTIAL' if invalid else 'AVAILABLE', 'config': public_config,
                'worker_running': running, 'events': events, 'invalid_event_count': invalid,
                'viewpoint_collection': collection, 'live_execution': False}
    except (OSError, sqlite3.Error):
        return {'state': 'UNAVAILABLE', 'reason': 'MONITOR_READ_FAILED'}
