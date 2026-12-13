"""Verify the existing Edge CDP profile still supports collector downloads.

This one-shot diagnostic never launches Edge, navigates a broker tab, or closes
an Edge context. It requires remote debugging to already be enabled and uses a
temporary loopback page in the unique attached OST/ViewPoint context.
"""
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.metadata import version as package_version
import json
from pathlib import Path
import sys
from threading import Thread
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright

from application.opportunities.ost_data import atomic_json
from application.strategy_radar.viewpoint_browser_connection import (
    DOWNLOAD_CANARY_NAME,
    DOWNLOAD_CANARY_SCHEMA,
    DOWNLOAD_CANARY_PAYLOAD,
    DOWNLOAD_CANARY_PAYLOAD_SHA256,
    BrowserConnectionError,
    edge_endpoint_info,
    edge_profile_binding,
    load_edge_connection_config,
)
from application.strategy_radar.viewpoint_collector import (
    _select_attached_browser_context,
)
from application.strategy_radar.viewpoint_native_download import (
    capture_native_edge_download,
)
from scripts.local_runtime import process_lock


RUNTIME = ROOT / 'runtime' / 'local-swing-data' / 'strategy-radar'
PAYLOAD = DOWNLOAD_CANARY_PAYLOAD


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            body = (b'<a href="/canary.csv" download="'
                    + self.server.canary_filename.encode('ascii')
                    + b'">Download canary</a>')
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == '/canary.csv':
            self.send_response(200)
            self.send_header('Content-Type', 'text/csv')
            self.send_header(
                'Content-Disposition',
                f'attachment; filename="{self.server.canary_filename}"')
            self.send_header('Content-Length', str(len(PAYLOAD)))
            self.end_headers()
            self.wfile.write(PAYLOAD)
            return
        self.send_error(404)

    def log_message(self, *_args):
        return


def _write_canary_record(folder, *, browser_version, config):
    binding = edge_profile_binding(config)
    if binding is None:
        raise ValueError('EDGE_PROFILE_BINDING_UNAVAILABLE')
    record = {
        'schema': DOWNLOAD_CANARY_SCHEMA,
        'status': 'PASSED',
        'tested_at_utc': datetime.now(timezone.utc).isoformat(),
        'browser_version': browser_version,
        'playwright_version': package_version('playwright'),
        'payload_sha256': DOWNLOAD_CANARY_PAYLOAD_SHA256,
        'download_event_verified': True,
        'download_path_verified': True,
        **binding,
    }
    atomic_json(Path(folder) / DOWNLOAD_CANARY_NAME, record)
    return record


def verify_attached_download_canary(context, browser, folder, *, browser_version,
                                    config, on_stage=None):
    """Test Edge-native download events on the already attached browser socket."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    atomic_json(folder / DOWNLOAD_CANARY_NAME, {
        'schema': DOWNLOAD_CANARY_SCHEMA,
        'status': 'PENDING',
        'requested_at_utc': datetime.now(timezone.utc).isoformat(),
    })
    canary_filename = f'viewpoint-canary-{uuid4().hex}.csv'
    server = ThreadingHTTPServer(('127.0.0.1', 0), _Handler)
    server.canary_filename = canary_filename
    server_thread = Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        page = context.new_page()
        download = None
        try:
            if on_stage is not None:
                on_stage('load local download test page')
            page.goto(
                f'http://127.0.0.1:{server.server_port}/',
                wait_until='domcontentloaded', timeout=5000)
            if on_stage is not None:
                on_stage('wait for native Edge download event')
            download = capture_native_edge_download(
                browser, page,
                lambda: page.get_by_role(
                    'link', name='Download canary', exact=True
                ).click(no_wait_after=True),
                expected_filename=lambda value: value == canary_filename,
                timeout_ms=10000,
                cancel_on_failure=True,
            )
            raw = download.path.read_bytes()
            if raw != PAYLOAD:
                raise ValueError('CDP_DOWNLOAD_CONTENT_MISMATCH')
            if on_stage is not None:
                on_stage('verify native Edge download payload')
        finally:
            if download is not None:
                download.remove_if_unchanged()
            if not page.is_closed():
                page.close()
        return _write_canary_record(
            folder, browser_version=browser_version, config=config)
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=2)


def run_canary(folder=RUNTIME):
    """Standalone diagnostic; the production collector uses one attached connection."""
    folder = Path(folder)
    stage = 'acquire_collector_lock'
    try:
        with process_lock(folder / 'viewpoint-collector.lock'):
            stage = 'invalidate_previous_marker'
            atomic_json(folder / DOWNLOAD_CANARY_NAME, {
                'schema': DOWNLOAD_CANARY_SCHEMA,
                'status': 'PENDING',
                'requested_at_utc': datetime.now(timezone.utc).isoformat(),
            })
            stage = 'discover_edge_endpoint'
            config = load_edge_connection_config(folder)
            if config is None:
                return {'state': 'CDP_ENDPOINT_UNAVAILABLE'}
            stage = 'verify_edge_process_and_profile'
            state, endpoint = edge_endpoint_info(config)
            if state != 'CDP_READY':
                return {'state': state}

            stage = 'connect_over_cdp'
            with sync_playwright() as playwright:
                browser = playwright.chromium.connect_over_cdp(
                    endpoint, no_defaults=True, timeout=90000)
                stage = 'select_unique_broker_context'
                contexts = browser.contexts
                context, context_state = _select_attached_browser_context(contexts)
                if context_state != 'CDP_READY':
                    return {'state': context_state}
                stage = 'verify_attached_downloads'
                def set_stage(value):
                    nonlocal stage
                    stage = value

                verify_attached_download_canary(
                    context, browser, folder,
                    browser_version=f'Edg/{browser.version}', config=config,
                    on_stage=set_stage)
                return {'state': 'CDP_DOWNLOAD_CANARY_READY'}
    except BrowserConnectionError as exc:
        return {'state': exc.state}
    except Exception as exc:
        return {'state': 'CDP_DOWNLOAD_CANARY_FAILED',
                'stage': stage,
                'error_type': type(exc).__name__}


def main():
    result = run_canary()
    print(json.dumps(result, sort_keys=True), flush=True)
    return 0 if result.get('state') == 'CDP_DOWNLOAD_CANARY_READY' else 2


if __name__ == '__main__':
    raise SystemExit(main())
