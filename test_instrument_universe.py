import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from instrument_universe import share_eligible, instrument_eligible, eligible_watches, policy

NOW = datetime(2026, 12, 4, 10, tzinfo=timezone.utc)


class UniverseTests(unittest.TestCase):
    def test_members_and_aliases(self):
        self.assertEqual(len(policy()['members']), 41)
        for code in ('MTN', 'SOL.JSE', 'BHP', 'BHG.JO', 'IMPJ', 'VAL', 'INL', 'INP'):
            self.assertTrue(share_eligible(code, as_of=NOW), code)
        for code in ('GPL', 'CSB', 'EXX', 'MTM', 'ETF_STX40', 'UNKNOWN'):
            self.assertFalse(share_eligible(code, as_of=NOW), code)

    def test_underlying_and_index_contracts(self):
        self.assertTrue(instrument_eligible('MTN_CONTRACT', 'cfd', underlying='MTN', as_of=NOW))
        self.assertFalse(instrument_eligible('GPL_CONTRACT', 'ssf', underlying='GPL', as_of=NOW))
        self.assertFalse(instrument_eligible('MTN_CFD', 'cfd', as_of=NOW))
        for code in ('ALMI', 'ALSI', 'ALSI-DEC26.EDM'):
            self.assertTrue(instrument_eligible(code, 'future', as_of=NOW))

    def test_explicit_isin_mismatch_rejected(self):
        self.assertTrue(share_eligible('MTN', isin='ZAE000042164', as_of=NOW))
        self.assertFalse(share_eligible('GPL', isin='ZAE000042164', as_of=NOW))

    def test_historical_evaluation_not_rewritten(self):
        self.assertTrue(share_eligible('GPL', as_of=datetime(2026, 11, 1, tzinfo=timezone.utc)))
        self.assertFalse(policy()['historical_membership_available'])

    def test_benchmarks_only_context(self):
        rows=[{'instrument':'GPL','benchmark':'ETF_STX40'}, {'instrument':'MTN','benchmark':'ETF_STX40'}]
        self.assertEqual(eligible_watches(rows, as_of=NOW), [rows[1]])
        self.assertEqual(eligible_watches([{'instrument':'MTN','benchmark':'GPL'}], as_of=NOW), [{'instrument':'MTN'}])
        self.assertEqual(rows[0]['instrument'], 'GPL')

    def test_old_snapshot_filtered_before_limit_without_rewriting(self):
        from application.opportunities.zebra_research_screen import ZebraResearchScreen
        with tempfile.TemporaryDirectory() as path:
            worker=ZebraResearchScreen(path, clock=lambda: NOW)
            rows=[{'research_key':key,'rank':i,'provenance':{},'latest_session':'2026-12-03','uncertainty':[]}
                  for i,key in enumerate(('GPL','MTN','SOL'),1)]
            worker.snapshot={'opportunities': rows}
            self.assertEqual([r['research_key'] for r in worker.listing(2)], ['MTN','SOL'])
            self.assertEqual(worker.listing(2)[0]['rank'],1)
            self.assertEqual(worker.snapshot['opportunities'][0]['research_key'],'GPL')
            worker.pool.shutdown()

    def test_screen_rejects_even_highest_momentum_outsider(self):
        from application.opportunities.zebra_research_screen import screen
        data={'instruments':{k:{'rows':[{'close':10,'session':'2026-12-02'}, {'close':v,'session':'2026-12-03'}]} for k,v in [('GPL',100),('MTN',11)]}}
        result=screen(data,NOW)
        self.assertEqual([r['research_key'] for r in result['opportunities']], ['MTN'])
        self.assertEqual(result['excluded_universe'],['GPL'])

    def test_roster_filters_existing_store_without_deletion(self):
        from application.strategy_radar.roster import collect_due
        with tempfile.TemporaryDirectory() as path:
            watches=[{'instrument':'GPL'}, {'instrument':'MTN','benchmark':'ETF_STX40'}]
            service=SimpleNamespace(folder=Path(path),store=SimpleNamespace(radar_choices=lambda:watches))
            collector=Mock();collector.collect.return_value={'state':'CHECKED','instruments':{'MTN':'ALREADY_RETAINED','ETF_STX40':'ALREADY_RETAINED'}}
            collect_due(service,collector,NOW)
            collector.collect.assert_called_once_with([watches[1]])
            self.assertEqual(len(watches),2)

    def test_collector_empty_scope_never_contacts_browser(self):
        from application.strategy_radar.viewpoint_collector import ViewPointCollector
        collector=ViewPointCollector(SimpleNamespace(folder=Path('unused-test-path')))
        self.assertEqual(collector.collect([{'instrument':'GPL'}])['state'],'EMPTY_ELIGIBLE_WATCHLIST')
        page=Mock()
        self.assertEqual(collector.export_watches(page,[{'instrument':'GPL'}])['state'],'EMPTY_ELIGIBLE_WATCHLIST')
        page.bring_to_front.assert_not_called()

    def test_enabled_intraday_derivative_registry(self):
        from intraday_instruments import InstrumentDefinition, InstrumentRegistry
        registry=InstrumentRegistry([InstrumentDefinition(k,k,u,u,'equity','cfd','ZAR','test') for k,u in [('X','GPL'),('Y','MTN')]])
        self.assertEqual([x.instrument_id for x in registry.instruments(True)],['Y'])
        self.assertEqual(len(registry.instruments()),2)

    def test_public_choices_are_eligible(self):
        from application.opportunities.public_research import public_share_list
        self.assertTrue(public_share_list())
        self.assertTrue(all(share_eligible(x['display_symbol'],as_of=NOW) for x in public_share_list()))

    def test_replay_catalog_excludes_retained_outsider(self):
        from unittest.mock import patch
        from application.backtest_lab.exact_run_job import replay_instruments
        with patch('application.backtest_lab.exact_run_job.mappings', return_value={'GPL':'GPL','MTN':'MTN'}):
            self.assertEqual([x['instrument'] for x in replay_instruments(Path('.'))], ['MTN'])
