"""Load only report settings from a user-selected local environment file."""
from pathlib import Path

KEYS = frozenset({'JSE_REPORT_SMTP_HOST', 'JSE_REPORT_SMTP_PORT', 'JSE_REPORT_SMTP_USER',
                  'JSE_REPORT_SMTP_PASSWORD', 'JSE_REPORT_FROM', 'JSE_REPORT_TO',
                  'JSE_REPORT_JOURNAL_TOKEN'})


def load_mail_env(path):
    result = {}
    for line in Path(path).read_text(encoding='utf-8-sig').splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        name, value = line.split('=', 1)
        name, value = name.strip(), value.strip()
        if name not in KEYS:
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1]
        result[name] = value
    return result


def journal_token(settings, root):
    """Use an explicitly supplied report token or the local scoped token."""
    token = settings.get('JSE_REPORT_JOURNAL_TOKEN')
    if token:
        return token
    try:
        return load_mail_env(Path(root) / '.env.local').get('JSE_REPORT_JOURNAL_TOKEN')
    except (OSError, UnicodeError, ValueError):
        return None
