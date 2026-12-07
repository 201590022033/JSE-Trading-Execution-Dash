"""Local-only watch orchestration; no broker or model calls."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from contextlib import closing
import json
import sqlite3
import logging
from hashlib import sha256
from .daily import prewarm_daily, refresh_daily, save_daily_snapshots
from .watch_store import WatchStore

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROFILE = ('jse_swing_3_5d', '1.0.1')
logger = logging.getLogger(__name__)

class RadarService:
    def __init__(self, root=ROOT, *, prewarm=prewarm_daily, refresh=refresh_daily, clock=None, grace_sessions=2):
        if type(grace_sessions) is not int or not 0 <= grace_sessions <= 30:
            raise ValueError('grace_sessions must be between 0 and 30')
        self.grace_sessions = grace_sessions
        self.root = Path(root)
        self.folder = self.root / 'runtime/local-swing-data/strategy-radar'
        self.store = WatchStore(self.folder / 'watches.sqlite3')
        self.prewarm, self.refresh = prewarm, refresh
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='strategy-radar-daily')
        self.lock, self.prewarm_lock, self.reconcile_lock, self.running = Lock(), Lock(), Lock(), False
        with closing(self._db()) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS radar_daily_job (id INTEGER PRIMARY KEY AUTOINCREMENT, instrument TEXT NOT NULL, created_at TEXT NOT NULL, state TEXT NOT NULL, result TEXT)")
            db.execute("UPDATE radar_daily_job SET state='QUEUED' WHERE state='RUNNING'")
            db.execute("CREATE TABLE IF NOT EXISTS radar_ranking_receipt (source_generated_at TEXT NOT NULL, observed_at TEXT NOT NULL, snapshot_sha256 TEXT NOT NULL UNIQUE)")

    def _db(self):
        db = sqlite3.connect(self.folder / 'watches.sqlite3', timeout=15)
        db.row_factory = sqlite3.Row
        return db

    def _queue(self, keys, now):
        with closing(self._db()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            for key in keys:
                pending = db.execute("SELECT 1 FROM radar_daily_job WHERE instrument=? AND state IN ('QUEUED','RUNNING')", (key,)).fetchone()
                if not pending:
                    db.execute("INSERT INTO radar_daily_job(instrument,created_at,state) VALUES(?,?,'QUEUED')", (key, now.isoformat()))

    def reconcile(self, snapshot, *, start_worker=True):
        with self.reconcile_lock:
            return self._reconcile_locked(snapshot, start_worker=start_worker)

    def _reconcile_locked(self, snapshot, *, start_worker):
        if not isinstance(snapshot, dict) or snapshot.get('schema') != 'zebra-research-screen-v1':
            raise ValueError('successful canonical snapshot required')
        rows = snapshot.get('opportunities')
        if not isinstance(rows, list) or not rows:
            raise ValueError('nonempty successful ranking required')
        now = self.clock()
        source_time = datetime.fromisoformat(snapshot['generated_at'].replace('Z', '+00:00'))
        if source_time.tzinfo is None or source_time.utcoffset() is None or source_time > now:
            raise ValueError('actual past source generation time required')
        source_time = source_time.astimezone(timezone.utc)
        fingerprint = sha256(json.dumps(snapshot, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')).hexdigest()
        with closing(self._db()) as db:
            last = db.execute('SELECT source_generated_at,snapshot_sha256 FROM radar_ranking_receipt ORDER BY source_generated_at DESC LIMIT 1').fetchone()
            if last and (source_time < datetime.fromisoformat(last['source_generated_at']) or
                         (source_time == datetime.fromisoformat(last['source_generated_at']) and fingerprint != last['snapshot_sha256'])):
                raise ValueError('stale or conflicting canonical snapshot')
        previous = {x['instrument']: x for x in self.store.list_watches(include_archived=True)}
        previous_top5 = tuple(item['instrument'] for item in
                              sorted((x for x in previous.values() if x.get('in_top5')),
                                     key=lambda x: (x.get('rank') or 99, x['instrument'])))
        from application.backtest_lab.zebra_field_windows import SECTOR_PROXY
        records = []
        from instrument_universe import share_eligible
        rows=[r for r in rows if share_eligible(r['research_key'], as_of=now)]
        for row in rows[:5]:
            key = row['research_key']
            old = previous.get(key, {})
            records.append({'instrument': key, 'strategy_id': old.get('strategy_id') or DEFAULT_PROFILE[0],
                'strategy_version': old.get('strategy_version') or DEFAULT_PROFILE[1],
                'sector': row.get('sector'), 'benchmark': old.get('benchmark') or SECTOR_PROXY.get(row.get('sector'), 'ETF_STX40')})
        watches = self.store.reconcile(records, now, grace_sessions=self.grace_sessions)
        self.prune_intraday()
        with closing(self._db()) as db, db:
            db.execute('INSERT OR IGNORE INTO radar_ranking_receipt VALUES(?,?,?)',
                       (source_time.isoformat(), now.isoformat(), fingerprint))
        try:
            self._save_prewarm([watch['instrument'] for watch in watches])
        except Exception as exc:
            logger.warning('Strategy Radar daily prewarm unavailable (%s)', type(exc).__name__)
        entered = [r['instrument'] for r in records if not previous.get(r['instrument'], {}).get('in_top5')]
        current_top5 = tuple(r['instrument'] for r in records)
        if current_top5 != previous_top5:
            self._prepare_after_change('TOP5_CHANGED')
        with closing(self._db()) as db:
            missing = [r['instrument'] for r in records if not db.execute('SELECT 1 FROM radar_daily_job WHERE instrument=? LIMIT 1', (r['instrument'],)).fetchone()]
        self._queue(list(dict.fromkeys(entered + missing)), now)
        if start_worker and (entered or missing):
            self.start()
        return watches

    def prune_intraday(self, *, retention_sessions=10):
        from .intraday_store import IntradayCache
        from application.daily_report.prune_protection import pending_instruments
        watches = self.store.list_watches()
        active = [item['instrument'] for item in watches]
        pinned = [item['instrument'] for item in watches if item['pinned']]
        pending = pending_instruments(self.root, self.folder / 'monitor.sqlite3')
        if pending is None:
            return {'state': 'ALERT_EVIDENCE_UNAVAILABLE', 'deleted': 0}
        pinned = list(set(pinned) | pending)
        return IntradayCache(self.folder / 'intraday.sqlite3').prune(
            self.clock(), active, retention_sessions=retention_sessions, protected_instruments=pinned)

    def select(self, item, *, start_worker=True):
        from application.opportunities.zebra_instruments import current_mappings
        key = str(item.get('instrument', '')).strip().upper()
        mapping = current_mappings()
        from instrument_universe import share_eligible
        if not share_eligible(key, as_of=self.clock()):
            raise ValueError('Share is outside the current JSE Top 40 universe')
        if key not in mapping:
            raise ValueError('select a registered instrument with an identity-checked mapping')
        from application.opportunities.research_classification import classifications
        sector = classifications([key])['instruments'][key]['sector']
        previous = self.store.get(key)
        now = self.clock()
        from application.backtest_lab.zebra_field_windows import SECTOR_PROXY
        record = {'instrument': key, 'sector': sector, 'benchmark': (previous or {}).get('benchmark') or SECTOR_PROXY.get(sector, 'ETF_STX40'),
                  'strategy_id': (previous or {}).get('strategy_id') or DEFAULT_PROFILE[0],
                  'strategy_version': (previous or {}).get('strategy_version') or DEFAULT_PROFILE[1]}
        watch = self.store.select(record, now)
        if not previous or previous['state'] == 'ARCHIVED':
            self._queue([key], now)
            if start_worker: self.start()
        self._prepare_after_change('MANUAL_SELECTION')
        return watch

    def set_pin(self, key, value):
        from instrument_universe import share_eligible
        if value and not share_eligible(key, as_of=self.clock()):
            raise ValueError('Share is outside the current JSE Top 40 universe')
        watch = self.store.set_flag(key, 'pinned', value, self.clock())
        self._prepare_after_change('PIN_CHANGED')
        return watch

    def ensure_prepared_context(self):
        from .prepared_context import PreparedContextStore
        if not self.store.list_watches():
            return None
        latest = PreparedContextStore(self.folder / 'prepared-context.sqlite3').latest()
        if latest.get('state') in ('PREPARED', 'UNAVAILABLE'):
            return latest
        return self._prepare_after_change('INITIAL_SNAPSHOT')

    def prepare_context(self, reason, *, news_report=None, event_status=None, now=None,
                        imported_instrument=None):
        from .prepared_context import PreparedContextStore, build_packet
        from dashboard_feeds import feeds

        now = now or self.clock()
        news_status = feeds.peek_news()
        if news_report is None:
            news_report = news_status.get('data')
        source_errors = []
        if event_status is None:
            repository = None
            try:
                from runtime_persistence import runtime_repository
                from market_intelligence.anticipatory_radar import status as event_radar_status
                repository = runtime_repository()
                event_status = event_radar_status(repository, now)
            except Exception as exc:
                event_status = {'source_freshness': 'UNAVAILABLE'}
                source_errors.append({'source': 'RETAINED_SENS_AND_CALENDAR', 'error_type': type(exc).__name__})
            finally:
                if repository is not None:
                    repository.close()
        store = PreparedContextStore(self.folder / 'prepared-context.sqlite3')
        try:
            packet = build_packet(self, reason=reason, now=now, news_report=news_report,
                                  news_status=news_status, event_status=event_status,
                                  source_errors=source_errors, imported_instrument=imported_instrument)
            return store.save(packet)
        except Exception as exc:
            failure = {'schema': 'strategy-radar-prepared-context-v1',
                       'state': 'UNAVAILABLE', 'prepared_at': now.isoformat(),
                       'trigger': reason, 'error_type': type(exc).__name__,
                       'choices': [], 'execution': {'provider_calls': 0, 'model_calls': 0,
                                                    'backtest_runs': 0, 'live_execution': False}}
            try:
                store.save(failure)
            except Exception:
                logger.exception('Could not retain failed Strategy Radar context preparation')
            raise

    def _prepare_after_change(self, reason):
        try:
            return self.prepare_context(reason)
        except Exception as exc:
            logger.exception('Strategy Radar local context preparation failed (%s)', reason)
            return {'state': 'UNAVAILABLE', 'error_type': type(exc).__name__}

    def catalog(self):
        from application.opportunities.zebra_instruments import current_mappings
        from instrument_universe import share_eligible
        return sorted(k for k in current_mappings() if share_eligible(k, as_of=self.clock()))

    def _save_prewarm(self, keys):
        with self.prewarm_lock:
            return self._save_prewarm_locked(keys)

    def _save_prewarm_locked(self, keys):
        watches = [self.store.get(key) for key in keys]
        benchmarks = [watch['benchmark'] for watch in watches if watch and watch.get('benchmark')]
        data = self.prewarm(list(dict.fromkeys([*keys, *benchmarks])), root=self.root, now=self.clock())
        save_daily_snapshots(self.folder / 'daily-cache', data, optional=set(benchmarks) - set(keys))
        return data

    def status(self, include_history=False):
        from instrument_universe import eligible_watches
        watches = eligible_watches(self.store.list_watches(), as_of=self.clock())
        keys = [w['instrument'] for w in watches]
        cached, missing = {}, []
        for key in keys:
            try:
                item = json.loads((self.folder / 'daily-cache' / (key + '.json')).read_text(encoding='utf-8'))
                cached[key] = {**item['daily'], 'prewarmed_at': item.get('as_of')}
            except (OSError, ValueError, KeyError, TypeError):
                missing.append(key)
        data = self.prewarm(missing, root=self.root, now=self.clock())
        cached.update(data.get('watches', {}))
        with closing(self._db()) as db:
            ranking = db.execute('SELECT source_generated_at,observed_at,snapshot_sha256 FROM radar_ranking_receipt ORDER BY source_generated_at DESC LIMIT 1').fetchone()
            jobs = {}
            for key in keys:
                row = db.execute('SELECT state,created_at,result FROM radar_daily_job WHERE instrument=? ORDER BY id DESC LIMIT 1',(key,)).fetchone()
                if row:
                    jobs[key] = {'state': row['state'], 'requested_at': row['created_at'],
                                 'receipt': json.loads(row['result']) if row['result'] else None}
        for watch in watches:
            info = cached.get(watch['instrument'], {})
            watch['daily'] = info if include_history else {k:v for k,v in info.items() if k != 'history'}
            watch['refresh'] = jobs.get(watch['instrument'], {'state':'NOT_REQUESTED'})
        return {'watches': watches, 'ranking_receipt': dict(ranking) if ranking else None, 'prewarm_as_of': self.clock().isoformat(),
                'historical_not_quote': True, 'profile_basis':'DEFAULT_DAILY_RESEARCH_PROFILE',
                'live_execution':False}

    def start(self):
        with self.lock:
            if not self.running:
                self.running = True
                self.pool.submit(self._drain)

    def _drain(self):
        try:
            while True:
                with closing(self._db()) as db, db:
                    db.execute('BEGIN IMMEDIATE')
                    jobs = db.execute("SELECT id,instrument FROM radar_daily_job WHERE state='QUEUED' ORDER BY id LIMIT 5").fetchall()
                    if not jobs: break
                    db.executemany("UPDATE radar_daily_job SET state='RUNNING' WHERE id=?", [(r['id'],) for r in jobs])
                from instrument_universe import share_eligible
                excluded=[r for r in jobs if not share_eligible(r['instrument'], as_of=self.clock())]
                with closing(self._db()) as db, db:
                    db.executemany("UPDATE radar_daily_job SET state='EXCLUDED_UNIVERSE',result=? WHERE id=?",
                        [(json.dumps({'reason':'OUTSIDE_J200','policy':'j200-shares-20261204'}),r['id']) for r in excluded])
                jobs=[r for r in jobs if r not in excluded]
                if not jobs: continue
                keys = [r['instrument'] for r in jobs]
                try:
                    try:
                        self._save_prewarm(keys)
                    except Exception:
                        pass  # Local read failure cannot suppress independent provider attempts.
                    result = self.refresh(keys, root=self.root)
                    try:
                        self._save_prewarm(keys)
                    except Exception:
                        pass  # Retain the previous cache and actual refresh receipt.
                    for job in jobs:
                        item = {'started_at': result['started_at'], 'finished_at': result['finished_at'],
                                'sources': result['results'].get(job['instrument'], {}), 'receipt': result['receipt']}
                        with closing(self._db()) as db, db:
                            db.execute("UPDATE radar_daily_job SET state='ATTEMPTED',result=? WHERE id=?", (json.dumps(item),job['id']))
                except Exception as exc:
                    with closing(self._db()) as db, db:
                        db.executemany("UPDATE radar_daily_job SET state='FAILED',result=? WHERE id=?", [(json.dumps({'error_type': type(exc).__name__}),r['id']) for r in jobs])
        finally:
            with self.lock:
                self.running = False
                with closing(self._db()) as db:
                    pending = db.execute("SELECT 1 FROM radar_daily_job WHERE state='QUEUED' LIMIT 1").fetchone()
                if pending:
                    self.running = True
                    self.pool.submit(self._drain)
