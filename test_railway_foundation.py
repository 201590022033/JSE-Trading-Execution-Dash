import os
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

from app import app
from workers.heartbeat import heartbeat


class RailwayFoundationTests(unittest.TestCase):
    def setUp(self):
        directory=tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        environment=patch.dict(os.environ,{'SQLITE_DB_PATH':str(Path(directory.name)/'health.db')})
        environment.start(); self.addCleanup(environment.stop)
        self.client = app.test_client()

    def test_health_local_mode_is_structured_and_safe(self):
        with patch.dict(os.environ, {"APP_MODE": "DEVELOPMENT"}, clear=False):
            os.environ.pop("DATABASE_URL", None)
            response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertEqual(body["database"], "LOCAL_SQLITE")
        self.assertFalse(body["live_execution"])
        self.assertNotIn("DATABASE_URL", str(body))

    def test_health_fails_closed_for_production_without_postgres(self):
        with patch.dict(os.environ, {"APP_MODE": "RESEARCH"}, clear=False):
            os.environ.pop("DATABASE_URL", None)
            self.assertEqual(self.client.get("/health").status_code, 200)
        with patch.dict(os.environ, {"APP_MODE": "RAILWAY", "DATABASE_URL": ""}, clear=False):
            self.assertEqual(self.client.get("/health").status_code, 503)

    def test_health_recognizes_postgres_without_exposing_url(self):
        secret_url = "postgresql://user:secret@example.test/db"
        with patch.dict(os.environ, {"APP_MODE": "RAILWAY", "DATABASE_URL": secret_url}, clear=False), patch('app.runtime_repository') as factory:
            factory.return_value.readiness.return_value={'backend':'postgresql','state':'AVAILABLE'}
            response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["database"], "CONFIGURED_POSTGRES")
        self.assertNotIn("secret", response.get_data(as_text=True))

    def test_health_runtime_identity_is_loopback_only_and_sanitized(self):
        secret_url = "postgresql://runtime-user:synthetic-secret@127.0.0.1:55432/local_db?options=synthetic"
        runtime = {
            "checkout": "isolated-checkout",
            "checkout_fingerprint": "0123456789abcdef",
            "revision": "abcdef0123456789",
            "revision_state": "AVAILABLE",
            "mode": "RESEARCH",
            "configured_listener": {"host": "127.0.0.1", "port": 5000},
            "database": {
                "state": "CONFIGURED", "backend": "postgresql",
                "host": "127.0.0.1", "port": 55432, "database": "local_db",
            },
        }
        collector = {
            "lifecycle_state": "NOT_REPORTED",
            "broker_authentication_state": "UNVERIFIED",
            "heartbeat_state": "MISSING",
            "heartbeat_updated_at": None,
        }
        with patch.dict(os.environ, {"APP_MODE": "RESEARCH", "DATABASE_URL": secret_url}, clear=False), \
                patch('app.runtime_repository') as factory, \
                patch('app.runtime_identity', return_value=runtime), \
                patch('app.collector_runtime_status', return_value=collector):
            factory.return_value.readiness.return_value = {"state": "AVAILABLE"}
            local = self.client.get("/health")
            remote = self.client.get("/health", environ_overrides={"REMOTE_ADDR": "192.0.2.1"})

        self.assertIn("runtime_identity", local.get_json())
        self.assertIn("collector", local.get_json())
        self.assertNotIn("runtime_identity", remote.get_json())
        self.assertNotIn("collector", remote.get_json())
        self.assertNotIn("runtime-user", local.get_data(as_text=True))
        self.assertNotIn("synthetic-secret", local.get_data(as_text=True))
        self.assertNotIn("synthetic", local.get_data(as_text=True))

    def test_configured_but_unavailable_database_is_not_healthy(self):
        with patch.dict(os.environ,{'APP_MODE':'RAILWAY','DATABASE_URL':'postgresql://synthetic-secret@invalid/db'}), patch('app.runtime_repository') as factory:
            factory.return_value.readiness.return_value={'backend':'postgresql','state':'UNAVAILABLE'}
            response=self.client.get('/health')
        self.assertEqual(response.status_code,503)
        self.assertNotIn('synthetic-secret',response.get_data(as_text=True))

    def test_worker_heartbeat_is_non_sensitive_and_deterministic_shape(self):
        with patch.dict(os.environ, {"APP_MODE": "RESEARCH", "COMMIT_SHA": "test"}, clear=False):
            result = heartbeat("worker-test")
        self.assertEqual(result["worker_id"], "worker-test")
        self.assertEqual(result["status"], "RUNNING")
        self.assertEqual(result["mode"], "RESEARCH")
        self.assertNotIn("DATABASE_URL", result)


if __name__ == "__main__":
    unittest.main()
