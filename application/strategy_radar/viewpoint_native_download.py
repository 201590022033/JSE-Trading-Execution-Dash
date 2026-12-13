"""Observe native Edge downloads without overriding the owner's download folder."""
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import re
from time import monotonic

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError


@dataclass(frozen=True)
class NativeBrowserDownload:
    suggested_filename: str
    path: Path
    download_event_observed_at_utc: str
    download_completed_at_utc: str
    export_to_download_event_seconds: float
    download_event_to_file_complete_seconds: float
    file_identity: tuple

    def remove_if_unchanged(self):
        """Leave the file alone if another process has replaced or edited it."""
        try:
            if _file_identity(self.path) == self.file_identity:
                self.path.unlink(missing_ok=True)
        except FileNotFoundError:
            pass


def _file_identity(path):
    stat = path.lstat()
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns


def _download_frame_id(page):
    """Browser download events span all tabs. Pin this page before clicking."""
    page_session = page.context.new_cdp_session(page)
    try:
        tree = page_session.send('Page.getFrameTree')
        frame_id = tree.get('frameTree', {}).get('frame', {}).get('id')
        if not isinstance(frame_id, str) or not frame_id:
            raise ValueError('CDP_DOWNLOAD_FRAME_UNAVAILABLE')
        return frame_id
    finally:
        page_session.detach()


def _validated_path(file_path, suggested):
    if not isinstance(file_path, str) or not file_path:
        raise ValueError('CDP_DOWNLOAD_PATH_UNAVAILABLE')
    path = Path(file_path)
    if not path.is_absolute() or path.is_symlink() or not path.is_file():
        raise ValueError('CDP_DOWNLOAD_FILE_UNAVAILABLE')
    # Edge appends a collision index when the original filename already exists.
    name = Path(suggested)
    pattern = re.escape(name.stem) + r'(?: \([1-9]\d*\))?' + re.escape(name.suffix)
    if not re.fullmatch(pattern, path.name):
        raise ValueError('CDP_DOWNLOAD_FILENAME_MISMATCH')
    return path


def capture_native_edge_download(browser, page, trigger, *, expected_filename,
                                 timeout_ms=10000, fallback=None,
                                 cancel_on_failure=False):
    """Capture one download using CDP events while retaining Edge's default behavior.

    Browser.setDownloadBehavior with behavior=default keeps Edge's own save
    policy and directory. Enabling CDP events is scoped to this short-lived
    browser session and is disabled before returning. Do not use Playwright's
    expect_download on a no_defaults=True attachment: that mode deliberately
    leaves acceptDownloads at the browser default and emits no Playwright
    Download events.
    """
    if type(timeout_ms) is not int or not 1 <= timeout_ms <= 30000:
        raise ValueError('CDP_DOWNLOAD_TIMEOUT_INVALID')
    frame_id = _download_frame_id(page)
    session = browser.new_browser_cdp_session()
    beginnings = []
    progress_by_guid = {}
    observed_at = {}
    behavior_enabled = False
    completed_successfully = False
    export_started = monotonic()

    def on_download_begin(payload):
        if not isinstance(payload, dict) or payload.get('frameId') != frame_id:
            return
        guid = payload.get('guid')
        filename = payload.get('suggestedFilename')
        if (isinstance(guid, str) and guid and isinstance(filename, str)
                and filename and expected_filename(filename)):
            beginnings.append(payload)
            observed_at[guid] = (datetime.now(timezone.utc).isoformat(), monotonic())

    def on_download_progress(payload):
        if (isinstance(payload, dict) and isinstance(payload.get('guid'), str)
                and payload['guid'] in observed_at):
            progress_by_guid[payload['guid']] = payload

    session.on('Browser.downloadWillBegin', on_download_begin)
    session.on('Browser.downloadProgress', on_download_progress)
    try:
        # "default" preserves Edge's existing save location and user policy;
        # eventsEnabled only exposes the CDP download lifecycle to this session.
        session.send('Browser.setDownloadBehavior', {
            'behavior': 'default',
            'eventsEnabled': True,
        })
        behavior_enabled = True

        trigger_error = None
        try:
            trigger()
        except Exception as exc:
            trigger_error = exc

        deadline = monotonic() + timeout_ms / 1000
        fallback_at = monotonic() + min(7.0, timeout_ms / 2000)
        fallback_error = None
        fallback_attempted = False
        while monotonic() < deadline:
            if len(beginnings) > 1:
                raise ValueError('CDP_DOWNLOAD_EVENT_AMBIGUOUS')
            if beginnings:
                selected = beginnings[0]
                guid = selected.get('guid')
                progress = progress_by_guid.get(guid)
                if progress and progress.get('state') == 'canceled':
                    raise ValueError('CDP_DOWNLOAD_CANCELED')
                if progress and progress.get('state') == 'completed':
                    path = _validated_path(progress.get('filePath'), selected['suggestedFilename'])
                    begin_stamp, begin_clock = observed_at[guid]
                    completed_stamp = datetime.now(timezone.utc).isoformat()
                    result = NativeBrowserDownload(
                        suggested_filename=selected.get('suggestedFilename', ''),
                        path=path,
                        file_identity=_file_identity(path),
                        download_event_observed_at_utc=begin_stamp,
                        download_completed_at_utc=completed_stamp,
                        export_to_download_event_seconds=max(
                            0.0, begin_clock - export_started),
                        download_event_to_file_complete_seconds=max(
                            0.0, monotonic() - begin_clock),
                    )
                    completed_successfully = True
                    return result
            if (not beginnings and fallback is not None and not fallback_attempted
                    and monotonic() >= fallback_at):
                fallback_attempted = True
                try:
                    fallback()
                except Exception as exc:
                    fallback_error = exc
            page.wait_for_timeout(min(100, max(1, int((deadline - monotonic()) * 1000))))

        if trigger_error is not None:
            raise trigger_error
        if fallback_error is not None:
            raise fallback_error
        raise PlaywrightTimeoutError('CDP download event timed out')
    finally:
        if cancel_on_failure and not completed_successfully and len(beginnings) == 1:
            guid = beginnings[0]['guid']
            if progress_by_guid.get(guid, {}).get('state') == 'inProgress':
                try:
                    session.send('Browser.cancelDownload', {'guid': guid})
                except Exception:
                    pass
        if behavior_enabled:
            try:
                session.send('Browser.setDownloadBehavior', {
                    'behavior': 'default',
                    'eventsEnabled': False,
                })
            except Exception:
                pass
        try:
            session.detach()
        except Exception:
            pass
