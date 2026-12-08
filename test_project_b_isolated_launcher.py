"""Isolated terminal launcher must not require operational DB or broker state."""
import unittest

from scripts.run_project_b_isolated import create_app


class IsolatedLauncherTests(unittest.TestCase):
    def test_routes_keep_execution_disabled_and_stores_isolated(self):
        app = create_app()
        client = app.test_client()
        self.assertEqual(client.get('/health').get_json(),
                         {'service': 'project-b-isolated', 'live_execution': False})
        self.assertEqual(client.get('/project-b').status_code, 200)
        self.assertEqual(client.get('/').location, 'http://127.0.0.1:5000/')
        self.assertIn('project-b-audit', str(app.config['PROJECT_B_FUTURES_STORE_PATH']))
        self.assertIn('project-b-audit', str(app.config['PROJECT_B_STORE_PATH']))


if __name__ == '__main__':
    unittest.main()
