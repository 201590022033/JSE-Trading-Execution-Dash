import unittest
from unittest.mock import patch
from ai_config import project_environment
from sentiment_providers import SentimentProviders

class AIConfigTests(unittest.TestCase):
    def test_explicit_environment_overrides_file(self):
        with patch('ai_config.dotenv_values', return_value={'KIMI_API_KEY':'file-secret'}):
            self.assertEqual(project_environment({'KIMI_API_KEY':'explicit-secret'})['KIMI_API_KEY'], 'explicit-secret')

    def test_retained_database_is_mapped_to_a_separate_reader_configuration(self):
        retained = 'postgresql://reader:secret@localhost:55432/trading_local_20261015'
        operational = 'postgresql://writer:secret@localhost:5433/trading'
        with patch.dict('os.environ', {'PYTHON_DOTENV_DISABLED': ''}), \
             patch('ai_config.dotenv_values', return_value={'DATABASE_URL':retained}):
            values = project_environment({'DATABASE_URL':operational})
        self.assertEqual(values['DATABASE_URL'], operational)
        self.assertEqual(values['RESEARCH_READONLY_DATABASE_URL'], retained)

    def test_other_dotenv_database_is_not_promoted_to_retained_reader(self):
        operational = 'postgresql://writer:secret@localhost:5433/trading'
        with patch('ai_config.dotenv_values', return_value={'DATABASE_URL':operational}):
            values = project_environment({})
        self.assertNotIn('RESEARCH_READONLY_DATABASE_URL', values)

    def test_missing_credentials_are_not_configured(self):
        p = SentimentProviders(environ={'KIMI_API_KEY':'', 'MOONSHOT_API_KEY':'', 'OLLAMA_HOST':'http://127.0.0.1:1'})
        self.assertEqual(p.providers[2].state, 'NOT_CONFIGURED')

    def test_safe_suite_flag_prevents_dotenv_loading(self):
        with patch('ai_config.dotenv_values') as loader:
            self.assertEqual(project_environment({'PYTHON_DOTENV_DISABLED': '1'}),
                             {'PYTHON_DOTENV_DISABLED': '1'})
            loader.assert_not_called()

if __name__ == '__main__': unittest.main()
