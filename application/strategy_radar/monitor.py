"""Explicit, local-evidence-only Strategy Radar monitor. No providers or orders."""
from contextlib import closing
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
import json
import sqlite3
from .intraday_store import SAST, _session


def market_status(now):
    if now.tzinfo is None or now.utcoffset() is None: raise ValueError('aware time required')
    local=now.astimezone(SAST); session=_session(local.date())
    if session is None: return 'CALENDAR_UNVERIFIED'
    return 'OPEN' if session and time(9)<=local.time().replace(tzinfo=None)<time(17) else 'CLOSED'


class MonitorStore:
    def __init__(self,path):
        self.path=str(path); Path(self.path).parent.mkdir(parents=True,exist_ok=True)
        with closing(self.connect()) as db,db:
            db.executescript('''CREATE TABLE IF NOT EXISTS monitor_config(id INTEGER PRIMARY KEY CHECK(id=1),enabled INTEGER NOT NULL DEFAULT 0,interval_seconds INTEGER NOT NULL DEFAULT 300,desktop INTEGER NOT NULL DEFAULT 0,last_check TEXT,last_status TEXT,last_error TEXT,lease_owner TEXT,lease_until TEXT);
            INSERT OR IGNORE INTO monitor_config(id) VALUES(1);
            CREATE TABLE IF NOT EXISTS monitor_state(instrument TEXT PRIMARY KEY,eligible_state TEXT NOT NULL,observed_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS monitor_events(id INTEGER PRIMARY KEY AUTOINCREMENT,instrument TEXT NOT NULL,state TEXT NOT NULL,observed_at TEXT NOT NULL,trace TEXT NOT NULL,desktop_status TEXT NOT NULL DEFAULT 'NOT_REQUESTED');''')
            db.executescript('''CREATE TABLE IF NOT EXISTS monitor_tier_progress(instrument TEXT NOT NULL,profile TEXT NOT NULL,state TEXT NOT NULL,passed INTEGER NOT NULL,observed_at TEXT NOT NULL,PRIMARY KEY(instrument,profile));
            CREATE TABLE IF NOT EXISTS monitor_tier_upgrades(id INTEGER PRIMARY KEY AUTOINCREMENT,instrument TEXT NOT NULL,profile TEXT NOT NULL,state TEXT NOT NULL,previous_passed INTEGER NOT NULL,passed INTEGER NOT NULL,observed_at TEXT NOT NULL,trace TEXT NOT NULL,desktop_status TEXT NOT NULL DEFAULT 'NOT_REQUESTED',UNIQUE(instrument,profile,observed_at,passed));
            CREATE TABLE IF NOT EXISTS monitor_tier_settings(id INTEGER PRIMARY KEY CHECK(id=1),popup_min TEXT NOT NULL DEFAULT 'OFF');
            INSERT OR IGNORE INTO monitor_tier_settings(id) VALUES(1);''')
            if 'autostart' not in {row['name'] for row in db.execute('PRAGMA table_info(monitor_config)')}:
                db.execute('ALTER TABLE monitor_config ADD COLUMN autostart INTEGER NOT NULL DEFAULT 0')
            if 'profile' not in {row['name'] for row in db.execute('PRAGMA table_info(monitor_config)')}:
                db.execute("ALTER TABLE monitor_config ADD COLUMN profile TEXT NOT NULL DEFAULT 'intraday_5m_research_v1'")
    def connect(self):
        db=sqlite3.connect(self.path,timeout=15);db.row_factory=sqlite3.Row;return db
    def config(self):
        with closing(self.connect()) as db: return dict(db.execute('SELECT * FROM monitor_config WHERE id=1').fetchone())
    def configure(self,enabled,interval_seconds,desktop,autostart=False,profile='intraday_5m_research_v1'):
        if profile not in ('intraday_5m_research_v1','intraday_30m_research_v1'): raise ValueError('unsupported profile')
        if type(autostart) is not bool or type(enabled) is not bool or type(desktop) is not bool or type(interval_seconds) is not int or not 60<=interval_seconds<=3600: raise ValueError('enabled/desktop booleans and interval 60–3600 seconds required')
        with closing(self.connect()) as db,db: db.execute('UPDATE monitor_config SET enabled=?,interval_seconds=?,desktop=?,autostart=?,profile=? WHERE id=1',(int(enabled),interval_seconds,int(desktop),int(autostart),profile))
    def claim(self,owner,now):
        ts=now.astimezone(timezone.utc); until=(ts+timedelta(minutes=3)).isoformat(); stamp=ts.isoformat()
        with closing(self.connect()) as db,db:
            db.execute('BEGIN IMMEDIATE')
            cur=db.execute("UPDATE monitor_config SET lease_owner=?,lease_until=? WHERE id=1 AND enabled=1 AND (lease_owner IS NULL OR lease_owner=? OR lease_until<?)",(owner,until,owner,stamp))
            return cur.rowcount==1
    def release(self,owner):
        with closing(self.connect()) as db,db: db.execute('UPDATE monitor_config SET lease_owner=NULL,lease_until=NULL WHERE id=1 AND lease_owner=?',(owner,))
    def status(self,now,state,error=None):
        with closing(self.connect()) as db,db: db.execute('UPDATE monitor_config SET last_check=?,last_status=?,last_error=? WHERE id=1',(now.astimezone(timezone.utc).isoformat(),state,error))
    def record(self,instrument,evaluation,now):
        state=evaluation['state']; stamp=now.astimezone(timezone.utc).isoformat()
        if state not in ('WATCHING','DEVELOPING','ENTRY_MET','UNKNOWN'): raise ValueError('invalid state')
        # Unknown/source loss is health information and never rearms an alert.
        if state=='UNKNOWN': return None
        trace=json.dumps(evaluation,sort_keys=True,separators=(',',':'),allow_nan=False)
        with closing(self.connect()) as db,db:
            db.execute('BEGIN IMMEDIATE')
            config=db.execute('SELECT enabled,profile FROM monitor_config WHERE id=1').fetchone()
            evaluation_profile=evaluation.get('strategy_id','intraday_5m_research_v1')
            if not config['enabled'] or config['profile']!=evaluation_profile: return None
            state_key=instrument+'|'+evaluation_profile
            old=db.execute('SELECT eligible_state FROM monitor_state WHERE instrument=?',(state_key,)).fetchone()
            previous=old['eligible_state'] if old else None
            # Keep upgrades in separate additive tables; legacy state and event
            # records retain their exact behavior and existing notification path.
            rules=evaluation.get('rules')
            if evaluation_profile=='intraday_5m_research_v1' and isinstance(rules,list) and len(rules)==5 and all(isinstance(rule,dict) and rule.get('state') in ('PASS','FAIL','UNKNOWN') for rule in rules):
                passed=sum(rule['state']=='PASS' for rule in rules)
                progress=db.execute('SELECT state,passed,observed_at FROM monitor_tier_progress WHERE instrument=? AND profile=?',(instrument,evaluation_profile)).fetchone()
                if progress is None or stamp > progress['observed_at']:
                    if progress and previous==state and progress['state']==state and state in ('DEVELOPING','ENTRY_MET') and passed>progress['passed']:
                        db.execute('INSERT OR IGNORE INTO monitor_tier_upgrades(instrument,profile,state,previous_passed,passed,observed_at,trace) VALUES(?,?,?,?,?,?,?)',(instrument,evaluation_profile,state,progress['passed'],passed,stamp,trace))
                    db.execute('INSERT INTO monitor_tier_progress VALUES(?,?,?,?,?) ON CONFLICT(instrument,profile) DO UPDATE SET state=excluded.state,passed=excluded.passed,observed_at=excluded.observed_at',(instrument,evaluation_profile,state,passed,stamp))
            db.execute('INSERT INTO monitor_state VALUES(?,?,?) ON CONFLICT(instrument) DO UPDATE SET eligible_state=excluded.eligible_state,observed_at=excluded.observed_at',(state_key,state,stamp))
            if state in ('DEVELOPING','ENTRY_MET') and state!=previous:
                cur=db.execute('INSERT INTO monitor_events(instrument,state,observed_at,trace) VALUES(?,?,?,?)',(instrument,state,stamp,trace)); return cur.lastrowid
        return None
    def mark_desktop(self,event_id,state):
        with closing(self.connect()) as db,db: db.execute('UPDATE monitor_events SET desktop_status=? WHERE id=?',(state,event_id))
    def tier_popup(self):
        with closing(self.connect()) as db: return db.execute('SELECT popup_min FROM monitor_tier_settings WHERE id=1').fetchone()['popup_min']
    def configure_tier_popup(self,minimum):
        if minimum not in ('OFF','BASIC','STRONG','FULL'): raise ValueError('invalid tier popup threshold')
        with closing(self.connect()) as db,db: db.execute('UPDATE monitor_tier_settings SET popup_min=? WHERE id=1',(minimum,))
    def claim_tier_popup(self,instrument,evaluation,now):
        from application.daily_report.scorecard import tier
        rules=evaluation.get('rules')
        if not isinstance(rules,list) or len(rules)!=5 or not all(isinstance(rule,dict) for rule in rules): return None
        level=tier(evaluation); ranks={'BASIC':3,'STRONG':4,'FULL':5}
        stamp=now.astimezone(timezone.utc).isoformat()
        with closing(self.connect()) as db,db:
            db.execute('BEGIN IMMEDIATE')
            config=db.execute('SELECT enabled,desktop,profile FROM monitor_config WHERE id=1').fetchone()
            minimum=db.execute('SELECT popup_min FROM monitor_tier_settings WHERE id=1').fetchone()['popup_min']
            if not config['enabled'] or not config['desktop'] or config['profile']!='intraday_5m_research_v1' or minimum not in ranks or ranks.get(level,0)<ranks[minimum]: return None
            row=db.execute("SELECT id FROM monitor_tier_upgrades WHERE instrument=? AND profile=? AND observed_at=? AND desktop_status='NOT_REQUESTED'",(instrument,config['profile'],stamp)).fetchone()
            if not row: return None
            db.execute("UPDATE monitor_tier_upgrades SET desktop_status='CLAIMED' WHERE id=?",(row['id'],))
            return row['id'],level
    def mark_tier_desktop(self,event_id,state):
        with closing(self.connect()) as db,db: db.execute('UPDATE monitor_tier_upgrades SET desktop_status=? WHERE id=?',(state,event_id))
    def events(self,limit=100):
        with closing(self.connect()) as db:
            return [dict(row,trace=json.loads(row['trace'])) for row in db.execute('SELECT * FROM monitor_events ORDER BY id DESC LIMIT ?', (limit,))]


def check_once(store,service,now,*,evaluator=None,notifier=None,load_exports=None):
    configuration=store.config()
    if not configuration['enabled']:
        store.status(now,'PAUSED'); return 'PAUSED'
    profile=configuration['profile']
    session=market_status(now)
    if session!='OPEN': store.status(now,session); return session
    if evaluator is None:
        from .shadow_service import evaluate_watch
        evaluator=lambda instrument: evaluate_watch(service,instrument,profile,now=now)
    try:
        from instrument_universe import eligible_watches
        watches=eligible_watches(service.store.radar_choices(), as_of=now)
        if not watches: store.status(now,'EMPTY_WATCHLIST'); return 'EMPTY_WATCHLIST'
        import_errors = load_exports(watches, now) if load_exports is not None else 0
        unknown=0; errors=0
        for watch in watches:
            if not store.config()['enabled']:
                store.status(now,'PAUSED'); return 'PAUSED'
            try: evaluation=evaluator(watch['instrument'])
            except Exception:
                errors+=1; continue
            current=store.config()
            if not current['enabled']:
                store.status(now,'PAUSED'); return 'PAUSED'
            if current['profile']!=profile:
                store.status(now,'CONFIG_CHANGED'); return 'CONFIG_CHANGED'
            if evaluation['state']=='UNKNOWN': unknown+=1
            event_id=store.record(watch['instrument'],evaluation,now)
            if event_id:
                current=store.config()
                if not current['enabled'] or current['profile']!=profile:
                    store.mark_desktop(event_id,'SUPPRESSED_CONFIG_CHANGED')
                    state='PAUSED' if not current['enabled'] else 'CONFIG_CHANGED'
                    store.status(now,state)
                    return state
                elif current['desktop']:
                    try: result='UNAVAILABLE' if notifier is None else notifier(watch['instrument'],evaluation['state'])
                    except Exception: result='WINDOWS_NOTIFICATION_FAILED'
                    store.mark_desktop(event_id,result)
            upgrade=store.claim_tier_popup(watch['instrument'],evaluation,now)
            if upgrade:
                try: result='UNAVAILABLE' if notifier is None else notifier(watch['instrument'],'TIER UPGRADE '+upgrade[1])
                except Exception: result='WINDOWS_NOTIFICATION_FAILED'
                store.mark_tier_desktop(upgrade[0],result)
        state='ERROR' if errors==len(watches) else 'SOURCE_UNAVAILABLE' if unknown==len(watches) else 'PARTIAL_SOURCE' if unknown or errors else 'CHECKED'
        error = 'WATCH_EVALUATION_FAILED' if errors else None
        if import_errors:
            error = 'VIEWPOINT_EXPORT_IMPORT_FAILED' if error is None else error + ';VIEWPOINT_EXPORT_IMPORT_FAILED'
        store.status(now,state,error); return state
    except Exception as exc:
        store.status(now,'ERROR',type(exc).__name__); return 'ERROR'
