import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from application.runtime_identity import (
    collector_runtime_status,
    runtime_identity,
    sanitized_database_identity,
    validate_isolated_database_environment,
    validate_loopback_listener,
)


class RuntimeIdentityTests(unittest.TestCase):
    def setUp(self):
        self.settings = {
            "port": 55432,
            "database": "trading_local_20261015",
            "user": "local_user",
            "password": "synthetic:secret",
        }
        self.url = (
            "postgresql://local_user:synthetic%3Asecret@127.0.0.1:55432/"
            "trading_local_20261015"
        )

    def test_database_identity_omits_credentials_and_url_options(self):
        identity = sanitized_database_identity(
            self.url + "?options=synthetic-secret", "/private/runtime.sqlite"
        )
        self.assertEqual(identity, {
            "state": "CONFIGURED",
            "backend": "postgresql",
            "host": "127.0.0.1",
            "port": 55432,
            "database": "trading_local_20261015",
        })
        self.assertNotIn("local_user", str(identity))
        self.assertNotIn("synthetic-secret", str(identity))

    def test_local_dashboard_identity_must_match_isolated_database_and_checkout(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            runtime = root / "runtime" / "fresh"
            runtime.mkdir(parents=True)
            env = {
                "DATABASE_URL": self.url,
                "HOST": "127.0.0.1",
                "PORT": "5000",
            }
            identity = validate_isolated_database_environment(
                env, self.settings, root, runtime
            )
            self.assertEqual(identity["database"], self.settings["database"])
            self.assertEqual(validate_loopback_listener(env), ("127.0.0.1", 5000))

            bad_urls = (
                self.url.replace("127.0.0.1:55432", "remote.example:55432"),
                self.url.replace(":55432/", ":5433/"),
                self.url.replace("trading_local_20261015", "trading"),
                self.url.replace("local_user", "other_user"),
                self.url.replace("synthetic%3Asecret", "wrong"),
                self.url + "?host=remote.example",
            )
            for url in bad_urls:
                with self.subTest(url=url), self.assertRaises(ValueError) as error:
                    validate_isolated_database_environment(
                        {**env, "DATABASE_URL": url}, self.settings, root, runtime
                    )
                self.assertNotIn("synthetic:secret", str(error.exception))

            with self.assertRaisesRegex(ValueError, "inside this checkout"):
                validate_isolated_database_environment(
                    env, self.settings, root, root.parent / "other-checkout" / "runtime"
                )
            with self.assertRaisesRegex(ValueError, "loopback"):
                validate_loopback_listener({**env, "HOST": "0.0.0.0"})

    def test_runtime_identity_uses_checkout_fingerprint_without_absolute_path(self):
        with tempfile.TemporaryDirectory() as folder:
            identity = runtime_identity(Path(folder), {
                "APP_MODE": "RESEARCH",
                "HOST": "127.0.0.1",
                "PORT": "5000",
                "COMMIT_SHA": "abcdef0123456789",
                "DATABASE_URL": self.url,
            })
        self.assertEqual(identity["mode"], "RESEARCH")
        self.assertEqual(identity["revision"], "abcdef0123456789")
        self.assertEqual(identity["database"]["database"], self.settings["database"])
        self.assertEqual(len(identity["checkout_fingerprint"]), 16)
        self.assertNotIn(folder, str(identity))
        self.assertNotIn("synthetic:secret", str(identity))

    def test_collector_status_exposes_only_lifecycle_auth_and_heartbeat_metadata(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            status_dir = root / "runtime" / "local-swing-data" / "strategy-radar"
            request_dir = status_dir / "viewpoint-requests"
            request_dir.mkdir(parents=True)
            (status_dir / "viewpoint-collector-lifecycle.json").write_text(
                json.dumps({
                    "state": "RUNNING",
                    "broker_authentication_state": "VIEWPOINT_PANEL_VERIFIED_AT_STARTUP",
                    "process_id": 12345,
                    "error": "private diagnostic",
                }),
                encoding="utf-8",
            )
            (request_dir / "heartbeat").write_text("1.0", encoding="utf-8")
            status = collector_runtime_status(root)
        self.assertEqual(status["lifecycle_state"], "RUNNING")
        self.assertEqual(
            status["broker_authentication_state"],
            "VIEWPOINT_PANEL_VERIFIED_AT_STARTUP",
        )
        self.assertEqual(status["heartbeat_state"], "PRESENT")
        self.assertIsNotNone(status["heartbeat_updated_at"])
        self.assertNotIn("process_id", str(status))
        self.assertNotIn("private diagnostic", str(status))

    def test_dashboard_startup_rejects_database_mismatch_before_starting_cluster(self):
        import scripts.run_local_pc as local_pc

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            runtime = root / "runtime" / "local-migration" / "fresh-20261015"
            runtime.mkdir(parents=True)
            (runtime / "private.json").write_text(
                json.dumps(self.settings), encoding="utf-8"
            )
            (runtime / "environment.json").write_text(
                json.dumps({
                    "DATABASE_URL": self.url.replace(":55432/", ":5433/"),
                    "HOST": "127.0.0.1",
                    "PORT": "5000",
                }),
                encoding="utf-8",
            )
            output = io.StringIO()
            with patch.object(local_pc, "ROOT", root), \
                    patch.object(local_pc, "FOLDER", runtime), \
                    patch("ai_config.project_environment", return_value={}), \
                    patch.object(local_pc, "start_database") as start_database, \
                    patch("sys.argv", ["run_local_pc.py", "dashboard"]), \
                    contextlib.redirect_stdout(output):
                with self.assertRaises(ValueError) as result:
                    local_pc.main()
        self.assertNotIn("synthetic:secret", str(result.exception))
        self.assertEqual(output.getvalue(), "")
        start_database.assert_not_called()


if __name__ == "__main__":
    unittest.main()
