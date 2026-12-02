import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from flask import Flask
from application.daily_report.monitor_snapshot import read_monitor
from application.daily_report.prune_protection import pending_instruments
from application.daily_report.report import build, render
from application.daily_report.storage import write_report
from application.strategy_radar.intraday_store import IntradayCache
from application.strategy_radar.monitor import MonitorStore, check_once
from application.strategy_radar.api import create_radar_blueprint
from application.strategy_radar.service import RadarService


class TierUpgradeTests(unittest.TestCase):
    def test_upgrade_is_additive_persistent_and_repeat_safe(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'runtime/local-swing-data/strategy-radar/monitor.sqlite3'
            store = MonitorStore(path)
            store.configure(True, 300, False)
            start = datetime(2026, 12, 1, 8, tzinfo=timezone.utc)

            def evaluation(passed):
                return {'instrument': 'MTN', 'state': 'ENTRY_MET',
                        'strategy_id': 'intraday_5m_research_v1', 'timeframe_minutes': 5,
                        'passed': passed, 'rules': [
                            {'id': str(i), 'state': 'PASS' if i < passed else 'FAIL', 'mandatory': i < 3}
                            for i in range(5)]}

            store.record('MTN', evaluation(3), start)
            with closing(sqlite3.connect(path)) as db:
                before = db.execute('SELECT * FROM monitor_events').fetchall()
            store.record('MTN', evaluation(5), start + timedelta(minutes=5))
            MonitorStore(path).record('MTN', evaluation(5), start + timedelta(minutes=5))
            store.record('MTN', evaluation(5), start + timedelta(minutes=10))
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(before, db.execute('SELECT * FROM monitor_events').fetchall())
                self.assertEqual([(3, 5)], db.execute('SELECT previous_passed,passed FROM monitor_tier_upgrades').fetchall())
            result = read_monitor(root, start + timedelta(minutes=11))
            upgrades = [event for event in result['events'] if event.get('event_kind') == 'TIER_UPGRADE']
            self.assertEqual(len(upgrades), 1)
            self.assertEqual(upgrades[0]['trace']['passed'], 5)

    def test_empty_store_has_no_upgrade_events(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'runtime/local-swing-data/strategy-radar/monitor.sqlite3'
            MonitorStore(path)
            self.assertEqual(read_monitor(root, datetime.now(timezone.utc))['events'], [])

    def test_popup_is_opt_in_and_threshold_is_enforced(self):
        with tempfile.TemporaryDirectory() as root:
            store = MonitorStore(Path(root) / 'monitor.sqlite3')
            store.configure(True, 300, True)
            service = SimpleNamespace(store=SimpleNamespace(radar_choices=lambda: [{'instrument': 'MTN'}]))
            start = datetime(2026, 12, 1, 8, tzinfo=timezone.utc)
            notices = []
            def evaluation(passed):
                return {'state': 'ENTRY_MET', 'strategy_id': 'intraday_5m_research_v1',
                        'rules': [{'state': 'PASS' if i < passed else 'FAIL', 'mandatory': i < 3} for i in range(5)]}
            def check(passed, offset):
                return check_once(store, service, start + timedelta(minutes=offset),
                                  evaluator=lambda _: evaluation(passed),
                                  notifier=lambda instrument, state: notices.append(state) or 'SENT')
            check(3, 0)
            check(4, 5)
            self.assertEqual(notices, ['ENTRY_MET'])
            store.configure_tier_popup('FULL')
            check(5, 10)
            check(5, 15)
            self.assertEqual(notices, ['ENTRY_MET', 'TIER UPGRADE FULL'])

    def test_threshold_api_requires_same_origin_and_valid_value(self):
        with tempfile.TemporaryDirectory() as root:
            service = SimpleNamespace(folder=Path(root))
            app = Flask(__name__)
            app.register_blueprint(create_radar_blueprint(lambda: service))
            client = app.test_client()
            url = '/api/v1/strategy-radar/monitor/tier-popup'
            self.assertEqual(client.get(url).json['minimum'], 'OFF')
            self.assertEqual(client.post(url, json={'minimum': 'FULL'}, headers={'Origin': 'https://other.example'}).status_code, 403)
            self.assertEqual(client.post(url, json={'minimum': 'BAD'}).status_code, 422)
            self.assertEqual(client.post(url, json={'minimum': 'FULL'}).json['minimum'], 'FULL')

    def test_pending_alert_bars_survive_prune_until_snapshot_is_saved(self):
        from test_strategy_radar_intraday_store import bar
        with tempfile.TemporaryDirectory() as root:
            now = datetime(2026, 11, 6, 17, tzinfo=timezone.utc)
            service = RadarService(root, clock=lambda: now)
            store = MonitorStore(service.folder / 'monitor.sqlite3')
            store.configure(True, 300, False)
            event_at = datetime(2026, 11, 5, 10, tzinfo=timezone.utc)
            event_id = store.record('SOL', {'state': 'ENTRY_MET', 'rules': []}, event_at)
            cache = IntradayCache(service.folder / 'intraday.sqlite3')
            cache.put(bar(date='2026-11-05'))
            self.assertEqual(service.prune_intraday()['deleted'], 0)
            self.assertEqual(len(cache.read('SOL')), 1)
            report = {'schema': 'daily-report-v1', 'generated_at': now.isoformat(), 'session': '2026-11-05',
                      'scorecard': [{'id': event_id, 'instrument': 'SOL', 'observed_at': event_at.isoformat(),
                                     'outcome': 'NO DATA', 'bars_used': cache.read('SOL')}]}
            folder, _ = write_report(Path(root) / 'runtime/daily-report', report, '', '')
            (folder / 'snapshot.sha256').write_text('invalid', encoding='ascii')
            self.assertEqual(service.prune_intraday()['deleted'], 0)
            from hashlib import sha256
            (folder / 'snapshot.sha256').write_text(sha256((folder / 'snapshot.json').read_bytes()).hexdigest(), encoding='ascii')
            self.assertEqual(service.prune_intraday()['deleted'], 1)

    def test_upgrade_flows_into_persisted_labelled_report(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'runtime/local-swing-data/strategy-radar/monitor.sqlite3'
            store = MonitorStore(path)
            store.configure(True, 300, False)
            at = datetime(2026, 11, 30, 9, tzinfo=timezone.utc)
            def evaluation(passed):
                return {'state': 'ENTRY_MET', 'strategy_id': 'intraday_5m_research_v1',
                        'timeframe_minutes': 5, 'rules': [{'state': 'PASS' if i < passed else 'FAIL',
                                                         'mandatory': i < 3} for i in range(5)]}
            store.record('MTN', evaluation(3), at)
            store.record('MTN', evaluation(5), at + timedelta(minutes=5))
            monitor = read_monitor(root, at + timedelta(minutes=10))
            sources = {'health': {'state': 'AVAILABLE', 'data': {'status': 'ok'}},
                       'monitor': {'state': 'AVAILABLE', 'data': monitor}}
            report = build(sources, datetime(2026, 12, 1, 6, tzinfo=timezone.utc))
            self.assertEqual(len(report['scorecard']), 2)
            subject, plain, html = render(report)
            self.assertTrue(any(row['event_kind'] == 'TIER_UPGRADE' for row in report['scorecard']))
            self.assertIn('Alerts fired: 2', plain)
            self.assertNotIn('TIER UPGRADE', plain + html)
            write_report(Path(root) / 'runtime/daily-report', report, plain, html)
            self.assertEqual(pending_instruments(root, path), set())


if __name__ == '__main__':
    unittest.main()
