"""Sanitized runtime identity and isolated local-launch validation."""

from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit


_COMMIT_RE = re.compile(r"[0-9a-fA-F]{7,40}\Z")
_LABEL_RE = re.compile(r"[A-Z0-9_]{1,48}\Z")
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "::1", "localhost"})


def sanitized_database_identity(database_url, sqlite_path=None):
    """Describe the selected backend without returning credentials or URL options."""
    if not isinstance(database_url, str) or not database_url.strip():
        return {
            "state": "CONFIGURED",
            "backend": "sqlite",
            "target": "configured" if sqlite_path else "default",
        }
    try:
        parsed = urlsplit(database_url.strip())
    except ValueError:
        return {"state": "INVALID_URL", "backend": "unavailable"}
    if parsed.scheme.lower() in {"postgres", "postgresql"}:
        try:
            port = parsed.port or 5432
        except ValueError:
            return {"state": "INVALID_URL", "backend": "postgresql"}
        database = unquote(parsed.path.lstrip("/"))
        if not parsed.hostname or not database:
            return {"state": "INVALID_URL", "backend": "postgresql"}
        return {
            "state": "CONFIGURED",
            "backend": "postgresql",
            "host": parsed.hostname,
            "port": port,
            "database": database,
        }
    return {
        "state": "CONFIGURED" if parsed.scheme.lower() in {"", "sqlite"} else "UNSUPPORTED_DATABASE_URL",
        "backend": "sqlite",
        "target": "configured" if sqlite_path else "default",
    }


def runtime_identity(root, environ):
    """Return local diagnostics suitable for a loopback-only health response."""
    checkout = Path(root).resolve()
    revision = environ.get("RAILWAY_GIT_COMMIT_SHA") or environ.get("COMMIT_SHA")
    revision = revision.lower() if isinstance(revision, str) and _COMMIT_RE.fullmatch(revision) else None
    mode = str(environ.get("APP_MODE", "DEVELOPMENT")).strip().upper()
    if not _LABEL_RE.fullmatch(mode):
        mode = "UNAVAILABLE"
    listener_host = str(environ.get("HOST", "0.0.0.0")).strip()
    try:
        listener_port = int(environ.get("PORT", "5000"))
        if not 1 <= listener_port <= 65535:
            listener_port = None
    except (TypeError, ValueError):
        listener_port = None
    root_fingerprint = sha256(os.path.normcase(str(checkout)).encode("utf-8")).hexdigest()[:16]
    return {
        "checkout": checkout.name,
        "checkout_fingerprint": root_fingerprint,
        "revision": revision,
        "revision_state": "AVAILABLE" if revision else "UNAVAILABLE",
        "mode": mode,
        "configured_listener": {"host": listener_host, "port": listener_port},
        "database": sanitized_database_identity(
            environ.get("DATABASE_URL", ""), environ.get("SQLITE_DB_PATH")
        ),
    }


def collector_runtime_status(root):
    """Expose only the existing lifecycle labels and heartbeat file timestamp."""
    folder = Path(root) / "runtime" / "local-swing-data" / "strategy-radar"
    lifecycle_state = "NOT_REPORTED"
    authentication_state = "UNVERIFIED"
    lifecycle_path = folder / "viewpoint-collector-lifecycle.json"
    try:
        lifecycle = json.loads(lifecycle_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        lifecycle = None
    except (OSError, UnicodeError, json.JSONDecodeError):
        lifecycle = {}
        lifecycle_state = "INVALID"
    if isinstance(lifecycle, dict):
        state = lifecycle.get("state")
        authentication = lifecycle.get("broker_authentication_state")
        if isinstance(state, str) and _LABEL_RE.fullmatch(state.upper()):
            lifecycle_state = state.upper()
        elif lifecycle is not None:
            lifecycle_state = "INVALID"
        if isinstance(authentication, str) and _LABEL_RE.fullmatch(authentication.upper()):
            authentication_state = authentication.upper()
    elif lifecycle is not None:
        lifecycle_state = "INVALID"

    heartbeat_path = folder / "viewpoint-requests" / "heartbeat"
    heartbeat_state = "MISSING"
    heartbeat_updated_at = None
    try:
        stat = heartbeat_path.stat()
    except FileNotFoundError:
        pass
    except OSError:
        heartbeat_state = "UNAVAILABLE"
    else:
        heartbeat_state = "PRESENT"
        heartbeat_updated_at = datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat()
    return {
        "lifecycle_state": lifecycle_state,
        "broker_authentication_state": authentication_state,
        "heartbeat_state": heartbeat_state,
        "heartbeat_updated_at": heartbeat_updated_at,
    }


def validate_isolated_database_environment(environ, settings, checkout_root, runtime_directory):
    """Reject local launcher configuration that crosses checkout or DB identity."""
    checkout = Path(checkout_root).resolve()
    runtime = Path(runtime_directory).resolve()
    try:
        runtime.relative_to(checkout)
    except ValueError as exc:
        raise ValueError("Local runtime directory must remain inside this checkout") from exc
    if runtime == checkout:
        raise ValueError("Local runtime directory must be below this checkout")

    database_url = environ.get("DATABASE_URL", "")
    try:
        parsed = urlsplit(database_url)
        port = parsed.port
    except (TypeError, ValueError) as exc:
        raise ValueError("Local dashboard database identity is invalid") from exc
    database = unquote(parsed.path.lstrip("/"))
    user = unquote(parsed.username or "")
    password = unquote(parsed.password or "")
    try:
        expected_port = int(settings["port"])
        expected_database = settings["database"]
        expected_user = settings["user"]
        expected_password = settings["password"]
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("Isolated database identity is unavailable") from exc
    if (
        parsed.scheme.lower() not in {"postgres", "postgresql"}
        or parsed.hostname not in _LOOPBACK_HOSTS
        or parsed.query
        or parsed.fragment
        or port != expected_port
        or database != expected_database
        or user != expected_user
        or password != expected_password
    ):
        raise ValueError("Dashboard database URL does not match the isolated local database")
    return sanitized_database_identity(database_url)


def validate_loopback_listener(environ):
    """Ensure the fresh local dashboard remains bound to its loopback interface."""
    host = environ.get("HOST", "127.0.0.1")
    if host != "127.0.0.1":
        raise ValueError("Local dashboard must bind to loopback")
    try:
        port = int(environ.get("PORT", "5000"))
    except (TypeError, ValueError) as exc:
        raise ValueError("Local dashboard port is invalid") from exc
    if not 1 <= port <= 65535:
        raise ValueError("Local dashboard port is invalid")
    return host, port
