import os
import subprocess
import unittest

from application.strategy_radar import viewpoint_supervisor


class ViewPointSupervisorStatusTests(unittest.TestCase):
    def test_setup_helper_does_not_create_a_windows_console(self):
        flags = viewpoint_supervisor._setup_creation_flags()
        if os.name == 'nt':
            self.assertEqual(flags, subprocess.CREATE_NO_WINDOW)
        else:
            self.assertEqual(flags, 0)

    def test_daily_attempt_limit_is_reported_as_task_failure(self):
        self.assertEqual(
            viewpoint_supervisor.supervisor_exit_code(
                {'state': 'DAILY_ATTEMPT_LIMIT'}),
            2)

    def test_blocked_broker_state_is_reported_as_task_failure(self):
        self.assertEqual(
            viewpoint_supervisor.supervisor_exit_code(
                {'state': 'BROKER_SESSION_UNCERTAIN'}),
            2)

    def test_expected_idle_states_remain_successful_task_runs(self):
        for state in ('OWNER_RUNNING', 'START_PENDING', 'RESTART_COOLDOWN',
                      'CLEAN_EXIT_NO_RESTART'):
            with self.subTest(state=state):
                self.assertEqual(
                    viewpoint_supervisor.supervisor_exit_code({'state': state}),
                    0)

    def test_missing_result_is_not_treated_as_failure(self):
        self.assertEqual(viewpoint_supervisor.supervisor_exit_code({}), 0)


if __name__ == '__main__':
    unittest.main()
