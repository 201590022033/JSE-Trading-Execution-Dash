import unittest
from datetime import datetime, timezone
from application.daily_report.attention import attention, select_headlines, settings


class AttentionTests(unittest.TestCase):
    def test_missing_components_are_renormalised_and_flagged(self):
        row = attention({'headline': 'VOD results'}, [{'instrument': 'VOD'}], None)
        self.assertEqual(row['components_used'], 2)
        self.assertEqual(row['score'], round(100 * (35 + 30 * .9) / 65, 1))
        self.assertFalse(row['unmapped'])
        self.assertFalse(row['unclassified'])
        unknown = attention({'headline': 'Other announcement'}, [], None)
        self.assertTrue(unknown['unmapped'])
        self.assertTrue(unknown['unclassified'])
        macro = attention({'headline': 'Gold prices', 'scope': 'macro'}, [], None)
        self.assertEqual(macro['components']['issuer_match'], .2)
        self.assertFalse(macro['unmapped'])
        macro_asset = attention({'headline': 'Metal prices', 'assets': [{'name': 'GOLD'}]}, [], None)
        self.assertEqual(macro_asset['components']['issuer_match'], .2)
        self.assertFalse(macro_asset['unmapped'])

    def test_strict_sentiment_filter_and_provider(self):
        items = [{'headline': 'VOD results', 'sentiment': 'bullish', 'score': .64, 'analysis_provider': 'keywords'},
                 {'headline': 'VOD update', 'sentiment': 'bearish', 'score': -.63},
                 {'headline': 'Neutral', 'sentiment': 'neutral', 'score': 1}]
        selected = select_headlines(items, [{'instrument': 'VOD'}], None)
        self.assertEqual(len(selected['items']), 1)
        self.assertEqual(selected['items'][0]['item']['analysis_provider'], 'keywords')
        self.assertEqual(selected['not_shown'], 2)
        self.assertEqual(selected['not_shown_watched'], 1)

    def test_arrival_is_not_guessed_from_publication(self):
        row = attention({'headline': 'news', 'timestamp': '2026-11-30T10:00:00+00:00'}, [], datetime.now(timezone.utc))
        self.assertIsNone(row['components']['recency'])

    def test_model_only_and_display_floor_are_counted(self):
        config = settings()
        config['NEWS_REQUIRE_MODEL_ANALYSIS'] = True
        items = [{'headline': 'VOD result', 'sentiment': 'bullish', 'score': .9, 'analysis_provider': 'keywords'},
                 {'headline': 'unknown', 'sentiment': 'bullish', 'score': .9, 'analysis_provider': 'model'}]
        config['display_floor'] = 99
        result = select_headlines(items, [{'instrument': 'VOD'}], None, config=config)
        self.assertEqual(result['model_excluded'], 1)
        self.assertEqual(result['below_display_floor'], 1)
        self.assertEqual(result['items'], [])

    def test_registered_authority_and_sens_priority_are_used(self):
        items = [{'headline': 'VOD results', 'source': 'Moneyweb', 'sentiment': 'bullish', 'score': .8},
                 {'headline': 'VOD trading statement', 'source': 'JSE SENS (via Moneyweb)',
                  'sentiment': 'bullish', 'score': .8}]
        policies = [{'source_id': 'moneyweb_rss', 'source_name': 'Moneyweb', 'authority_tier': 3, 'weight': 1.0},
                    {'source_id': 'moneyweb_sens', 'source_name': 'JSE SENS via Moneyweb', 'authority_tier': 1, 'weight': 1.0}]
        rows = select_headlines(items, [{'instrument': 'VOD'}], None, policies=policies)['items']
        self.assertIn('SENS', rows[0]['item']['source'])
        self.assertEqual(rows[0]['attention']['components']['source_authority'], 1.0)
        self.assertEqual(rows[1]['attention']['components']['source_authority'], .5)
        self.assertEqual(rows[0]['attention']['components']['corroboration'], 0.0)

    def test_corroboration_uses_distinct_registered_sources_and_groups_sens_mirrors(self):
        policies = [
            {'source_id': 'moneyweb_rss', 'source_name': 'Moneyweb', 'authority_tier': 3, 'weight': 1.0},
            {'source_id': 'reuters_za', 'source_name': 'Reuters South Africa', 'authority_tier': 3, 'weight': 1.0},
            {'source_id': 'moneyweb_sens', 'source_name': 'JSE SENS via Moneyweb', 'authority_tier': 1, 'weight': 1.0},
            {'source_id': 'sharedata_sens', 'source_name': 'JSE SENS via ShareData', 'authority_tier': 1, 'weight': 1.0},
        ]
        sentiment = {'sentiment': 'bullish', 'score': .8}
        independent = [
            {'headline': 'VOD results beat forecasts', 'source': 'Moneyweb', **sentiment},
            {'headline': 'VOD results beat forecasts', 'source': 'Reuters South Africa', **sentiment},
        ]
        rows = select_headlines(independent, [{'instrument': 'VOD'}], None, policies=policies)['items']
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(row['attention']['components']['corroboration'] == 1.0 for row in rows))
        mirrored_sens = [
            {'headline': 'VOD results beat forecasts', 'source': 'JSE SENS via Moneyweb', **sentiment},
            {'headline': 'VOD results beat forecasts', 'source': 'JSE SENS via ShareData', **sentiment},
        ]
        rows = select_headlines(mirrored_sens, [{'instrument': 'VOD'}], None, policies=policies)['items']
        self.assertTrue(all(row['attention']['components']['corroboration'] == 0.0 for row in rows))

    def test_attention_order_uses_score_within_watch_group(self):
        items = [
            {'headline': 'VOD appointment', 'sentiment': 'bullish', 'score': .8},
            {'headline': 'VOD results', 'sentiment': 'bullish', 'score': .8},
        ]
        rows = select_headlines(items, [{'instrument': 'VOD'}], None)['items']
        self.assertEqual(rows[0]['item']['headline'], 'VOD results')
        self.assertGreater(rows[0]['attention']['score'], rows[1]['attention']['score'])


if __name__ == '__main__':
    unittest.main()
