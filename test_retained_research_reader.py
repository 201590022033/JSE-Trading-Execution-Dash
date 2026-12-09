import unittest
from unittest.mock import Mock

import psycopg

from application.opportunities.retained_research_reader import (
    DATABASE_IDENTITY, READ_ONLY_OPTIONS, ReadOnlyResearchRepository,
    RetainedResearchReadError, validate_research_database_url,
)


DATABASE_URL = 'postgresql://test:secret@localhost:55432/trading_local_20261015'


class Cursor:
    def __init__(self, connection):
        self.connection = connection
        self.rows = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, statement, parameters=()):
        self.connection.statements.append((statement, parameters))
        if statement == 'SHOW transaction_read_only':
            self.rows = [(self.connection.read_only,)]
        elif statement.startswith('SELECT payload FROM paper_accounts'):
            self.rows = [('{"latest_dataset": null}',)]
        else:
            self.rows = []

    def fetchall(self):
        return self.rows


class Connection:
    def __init__(self, read_only='on'):
        self.statements = []
        self.closed = False
        self.read_only = read_only

    def cursor(self):
        return Cursor(self)

    def close(self):
        self.closed = True


class RetainedResearchReaderTests(unittest.TestCase):
    def test_database_identity_is_exact_and_local(self):
        self.assertEqual(validate_research_database_url(DATABASE_URL), DATABASE_IDENTITY)
        for invalid in (
            'postgresql://test:secret@localhost:5433/trading',
            'postgresql://test:secret@localhost:55432/other',
            'postgresql://test:secret@example.com:55432/trading_local_20261015',
        ):
            with self.subTest(database=invalid), self.assertRaises(RetainedResearchReadError):
                validate_research_database_url(invalid)

    def test_connection_and_queries_are_enforced_read_only_and_bounded(self):
        connection = Connection()
        connect = Mock(return_value=connection)
        repository = ReadOnlyResearchRepository(DATABASE_URL, connect)
        self.assertEqual(repository.source_identity, DATABASE_IDENTITY)
        self.assertEqual(connect.call_args.kwargs['options'], READ_ONLY_OPTIONS)
        self.assertEqual(connect.call_args.kwargs['connect_timeout'], 3)
        self.assertEqual(repository.paper_account('swing-research-v1'),
                         {'latest_dataset': None})
        self.assertEqual(repository.paper_records(
            'swing-research-v1', 'research-run',
            as_of='2026-12-09T12:00:00+00:00', limit=1), [])
        self.assertTrue(all(statement.startswith(('SHOW ', 'SELECT '))
                            for statement, _ in connection.statements))
        self.assertIn('LIMIT %s', connection.statements[-1][0])
        repository.close()
        self.assertTrue(connection.closed)

    def test_connection_failure_is_sanitized(self):
        connect = Mock(side_effect=psycopg.OperationalError('private connection detail'))
        with self.assertRaises(RetainedResearchReadError) as raised:
            ReadOnlyResearchRepository(DATABASE_URL, connect)
        self.assertNotIn('private connection detail', str(raised.exception))

    def test_non_read_only_session_is_closed_and_rejected(self):
        connection = Connection(read_only='off')
        with self.assertRaises(RetainedResearchReadError):
            ReadOnlyResearchRepository(DATABASE_URL, Mock(return_value=connection))
        self.assertTrue(connection.closed)


if __name__ == '__main__':
    unittest.main()
