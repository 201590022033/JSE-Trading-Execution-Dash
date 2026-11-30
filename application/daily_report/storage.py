"""Private runtime artifacts, with a digest over the exact snapshot bytes."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path


def write_report(root, report, plain, html):
    root = Path(root)
    stamp = datetime.fromisoformat(report['generated_at']).strftime('%Y%m%dT%H%M%S%f')
    folder = root / (report['session'] + '-' + stamp)
    folder.mkdir(parents=True, exist_ok=False)
    data = (json.dumps(report, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',', ':')) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    (folder / 'snapshot.json').write_bytes(data)
    (folder / 'snapshot.sha256').write_text(digest + '\n', encoding='ascii')
    text_bytes, html_bytes = plain.encode('utf-8'), html.encode('utf-8')
    (folder / 'report.txt').write_bytes(text_bytes)
    (folder / 'report.html').write_bytes(html_bytes)
    (folder / 'report.txt.sha256').write_text(sha256(text_bytes).hexdigest() + '\n', encoding='ascii')
    (folder / 'report.html.sha256').write_text(sha256(html_bytes).hexdigest() + '\n', encoding='ascii')
    return folder, digest


def last_snapshot(root):
    root = Path(root)
    if not root.exists():
        return None
    for path in sorted(root.glob('*/snapshot.json'), reverse=True):
        try:
            raw = path.read_bytes()
            digest = sha256(raw).hexdigest()
            if (len(raw) > 16_000_000 or digest != path.with_name('snapshot.sha256').read_text(encoding='ascii').strip()
                    or digest != path.with_name('delivered.sha256').read_text(encoding='ascii').strip()):
                continue
            data = json.loads(raw)
            if data.get('schema') == 'daily-report-v1' and not data.get('dashboard_unreachable'):
                return data
        except (OSError, ValueError, TypeError):
            continue
    return None


def delivered_snapshots(root):
    """Read only digest-verified, successfully delivered snapshots."""
    items = []
    for path in sorted(Path(root).glob('*/snapshot.json')):
        try:
            raw = path.read_bytes()
            digest = sha256(raw).hexdigest()
            if (len(raw) > 16_000_000 or digest != path.with_name('snapshot.sha256').read_text(encoding='ascii').strip()
                    or digest != path.with_name('delivered.sha256').read_text(encoding='ascii').strip()):
                continue
            data = json.loads(raw)
            if data.get('schema') == 'daily-report-v1' and not data.get('dashboard_unreachable'):
                items.append(data)
        except (OSError, ValueError, TypeError):
            continue
    return items


def latest_preview(root):
    """Return a preview only when its accompanying snapshot hash matches."""
    for path in sorted(Path(root).glob('*/snapshot.json'), reverse=True):
        try:
            raw = path.read_bytes()
            if len(raw) > 16_000_000 or sha256(raw).hexdigest() != path.with_name('snapshot.sha256').read_text(encoding='ascii').strip():
                continue
            text_file = path.with_name('report.txt')
            if text_file.stat().st_size > 4_000_000:
                continue
            content = text_file.read_bytes()
            if sha256(content).hexdigest() != path.with_name('report.txt.sha256').read_text(encoding='ascii').strip():
                continue
            return content.decode('utf-8')
        except (OSError, ValueError, UnicodeError):
            continue
    return None
