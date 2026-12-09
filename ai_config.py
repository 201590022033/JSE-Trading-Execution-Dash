"""Local-only AI runtime configuration; never prints or persists values."""
from pathlib import Path
import os
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent

def project_environment(environ=None):
    source = os.environ if environ is None else environ
    # Process-wide opt-out is a safety boundary, including explicit mappings.
    disabled = any(str(env.get('PYTHON_DOTENV_DISABLED','')).strip().lower() in {'1','true','yes'}
                   for env in (os.environ,source))
    file_values = {} if disabled else {
        k: v for k, v in dotenv_values(ROOT / ".env").items() if v is not None
    }
    values = dict(file_values)
    if not source.get('RESEARCH_READONLY_DATABASE_URL'):
        research_url = file_values.get('RESEARCH_READONLY_DATABASE_URL')
        if not research_url:
            configured_url = file_values.get('DATABASE_URL', '')
            from urllib.parse import urlsplit
            try:
                configured = urlsplit(configured_url)
                if (configured.scheme in {'postgres', 'postgresql'} and
                        configured.hostname in {'localhost', '127.0.0.1', '::1'} and
                        configured.port == 55432 and
                        configured.path == '/trading_local_20261015'):
                    research_url = configured_url
            except ValueError:
                pass
        if research_url:
            values['RESEARCH_READONLY_DATABASE_URL'] = research_url
    values.update(dict(source))
    return values
