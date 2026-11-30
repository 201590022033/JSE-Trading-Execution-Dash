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

    def test_registered_authority_and_sens_priority_are_used_without_guessing_corroboration(self):
        items = [{'headline': 'VOD results', 'source': 'Moneyweb', 'sentiment': 'bullish', 'score': .8},
                 {'headline': 'VOD trading statement', 'source': 'JSE SENS (via Moneyweb)',
                  'sentiment': 'bullish', 'score': .8}]
        policies = [{'source_id': 'moneyweb_rss', 'source_name': 'Moneyweb', 'authority_tier': 3, 'weight': 1.0},
                    {'source_id': 'moneyweb_sens', 'source_name': 'JSE SENS via Moneyweb', 'authority_tier': 1, 'weight': 1.0}]
        rows = select_headlines(items, [{'instrument': 'VOD'}], None, policies=policies)['items']
        self.assertIn('SENS', rows[0]['item']['source'])
        self.assertEqual(rows[0]['attention']['components']['source_authority'], 1.0)
        self.assertEqual(rows[1]['attention']['components']['source_authority'], .5)
        self.assertIsNone(rows[0]['attention']['components']['corroboration'])


if __name__ == '__main__':
    unittest.main()
