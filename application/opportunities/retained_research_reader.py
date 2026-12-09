"""Narrow read-only access to the retained local research database."""
import base64
import gzip
import hashlib
import json
from urllib.parse import urlsplit


DATABASE_IDENTITY = 'localhost:55432/trading_local_20261015'
READ_ONLY_OPTIONS = '-c default_transaction_read_only=on -c statement_timeout=3000'


class RetainedResearchReadError(RuntimeError):
    """The retained research source could not be safely read."""


def validate_research_database_url(database_url):
    try:
        parsed = urlsplit(database_url or '')
        identity = (parsed.scheme in {'postgres', 'postgresql'} and
                    parsed.hostname in {'localhost', '127.0.0.1', '::1'} and
                    parsed.port == 55432 and
                    parsed.path == '/trading_local_20261015')
    except ValueError:
        identity = False
    if not identity:
        raise RetainedResearchReadError('retained research database identity required')
    return DATABASE_IDENTITY


class ReadOnlyResearchRepository:
    """Expose only the paper-ledger reads needed by swing research status."""

    backend = 'postgresql'

    def __init__(self, database_url, connection_factory=None):
        validate_research_database_url(database_url)
        try:
            import psycopg
            from psycopg.conninfo import conninfo_to_dict
        except ImportError as exc:
            raise RetainedResearchReadError('psycopg is unavailable') from exc

        self._database_error = psycopg.Error
        if connection_factory is None:
            connection_factory = psycopg.connect
        connection_options = conninfo_to_dict(database_url)
        connection_options['options'] = READ_ONLY_OPTIONS
        connection_options['connect_timeout'] = 3
        try:
            self._connection = connection_factory(**connection_options)
        except psycopg.Error:
            raise RetainedResearchReadError(
                'retained research connection failed'
            ) from None

        try:
            rows = self._query('SHOW transaction_read_only')
            if not rows or str(rows[0][0]).lower() not in {'on', 'true', '1'}:
                raise RetainedResearchReadError('read-only transaction was not enforced')
        except (psycopg.Error, RetainedResearchReadError):
            self._connection.close()
            self._connection = None
            raise

    @property
    def source_identity(self):
        return DATABASE_IDENTITY

    def _query(self, statement, parameters=()):
        try:
            with self._connection.cursor() as cursor:
                cursor.execute(statement, parameters)
                return cursor.fetchall()
        except self._database_error:
            raise RetainedResearchReadError(
                'retained research query failed'
            ) from None

    @staticmethod
    def _decode_archive(compressed, digest):
        raw = gzip.decompress(base64.b64decode(compressed)).decode('utf-8')
        if hashlib.sha256(raw.encode('utf-8')).hexdigest() != digest:
            raise ValueError('paper archive checksum mismatch')
        return raw

    def paper_account(self, account_id):
        rows = self._query(
            'SELECT payload FROM paper_accounts WHERE account_id = %s',
            (account_id,))
        return json.loads(rows[0][0]) if rows else None

    def paper_record(self, record_id):
        rows = self._query(
            'SELECT payload FROM paper_records WHERE record_id = %s',
            (record_id,))
        if rows:
            return json.loads(rows[0][0])
        archived = self._query(
            'SELECT payload_gzip_base64, sha256 FROM paper_record_archives '
            'WHERE record_id = %s',
            (record_id,))
        return json.loads(self._decode_archive(*archived[0])) if archived else None

    def paper_records(self, account_id, kind, *, as_of, limit=400,
                      before_record_id=None):
        if not isinstance(limit, int) or not 1 <= limit <= 5000:
            raise ValueError('bounded paper query required')
        if before_record_id is not None:
            if (not isinstance(before_record_id, str) or not before_record_id or
                    len(before_record_id) > 160):
                raise ValueError('bounded paper record cursor required')
            statement = (
                'SELECT payload FROM paper_records WHERE account_id = %s AND kind = %s '
                'AND (available_at < %s OR (available_at = %s AND record_id <= %s)) '
                'ORDER BY available_at DESC, record_id DESC LIMIT %s')
            parameters = (account_id, kind, as_of, as_of, before_record_id, limit)
        else:
            statement = (
                'SELECT payload FROM paper_records WHERE account_id = %s AND kind = %s '
                'AND available_at <= %s ORDER BY available_at DESC, record_id DESC '
                'LIMIT %s')
            parameters = (account_id, kind, as_of, limit)
        return [json.loads(row[0]) for row in self._query(statement, parameters)]

    def close(self):
        if self._connection is not None:
            self._connection.close()
            self._connection = None
