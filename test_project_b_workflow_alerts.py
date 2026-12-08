import tempfile
import unittest
from pathlib import Path

from flask import Flask

from project_b_paper import paper_workspace
from project_b_store import ProjectBStore


def _condition(**changes):
    value = {
        "condition_type": "STOP_PROXIMITY",
        "state": "NEAR",
        "condition_id": "position-1-stop",
        "contract_id": "ALSI-DEC26.EDM",
        "instrument_id": "ALSI-DEC26.EDM",
        "source_timestamp": "2026-12-08T10:00:00Z",
        "source_label": "synthetic portfolio snapshot",
        "position_id": "position-1",
        "direction": "LONG",
        "condition_value": "within-owner-configured-threshold",
        "details": {"distance_points": "1.5", "freshness": "FRESH"},
    }
    value.update(changes)
    return value


class ProjectBWorkflowAlertTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.path = Path(self.temporary.name) / "alerts.sqlite3"
        self.app = Flask(__name__)
        self.app.config.update(TESTING=True, PROJECT_B_STORE_PATH=self.path)
        self.app.register_blueprint(paper_workspace)
        self.client = self.app.test_client()

    def tearDown(self):
        self.temporary.cleanup()

    def test_alert_is_deduplicated_until_state_changes_and_clear_is_not_alerted(self):
        first = self.client.post("/api/project-b/workflow-alerts", json=_condition())
        duplicate = self.client.post("/api/project-b/workflow-alerts", json=_condition(
            source_timestamp="2026-12-08T10:00:30Z",
        ))
        clear = self.client.post("/api/project-b/workflow-alerts", json=_condition(
            state="CLEAR",
            source_timestamp="2026-12-08T10:01:00Z",
            condition_value="outside-owner-configured-threshold",
        ))

        self.assertEqual(first.status_code, 201)
        self.assertEqual(first.get_json()["category"], "STOP_PROXIMITY")
        self.assertEqual(duplicate.status_code, 200)
        self.assertTrue(duplicate.get_json()["duplicate"])
        self.assertEqual(clear.status_code, 200)
        self.assertFalse(clear.get_json()["active"])
        self.assertFalse(clear.get_json()["external_notification_sent"])
        self.assertFalse(clear.get_json()["broker_action"])
        history = self.client.get("/api/project-b/alerts").get_json()
        self.assertEqual(len(history["workflow_alerts"]), 1)
        self.assertEqual(history["conditions"][0]["payload"]["state"], "CLEAR")

    def test_contract_identity_separates_conditions_and_unknown_states_are_rejected(self):
        first = self.client.post("/api/project-b/workflow-alerts", json=_condition())
        second = self.client.post("/api/project-b/workflow-alerts", json=_condition(
            contract_id="ALSIMN-DEC26.EDM",
            instrument_id="ALSIMN-DEC26.EDM",
        ))
        invalid = self.client.post("/api/project-b/workflow-alerts", json=_condition(
            state="EXECUTED",
        ))

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertNotEqual(first.get_json()["condition_key"], second.get_json()["condition_key"])
        self.assertEqual(invalid.status_code, 400)

    def test_timezone_is_required_for_source_timestamp(self):
        response = self.client.post("/api/project-b/workflow-alerts", json=_condition(
            source_timestamp="2026-12-08T10:00:00",
        ))
        self.assertEqual(response.status_code, 400)
        self.assertIn("timezone", response.get_json()["error"])
        self.assertEqual(ProjectBStore(self.path).workflow_alerts(), [])


if __name__ == "__main__":
    unittest.main()
