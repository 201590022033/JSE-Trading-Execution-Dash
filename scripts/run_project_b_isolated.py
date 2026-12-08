"""Run the isolated Project B terminal without operational dashboard imports."""

from pathlib import Path
import os
import sys
from threading import Event, Thread

from flask import Flask, jsonify, redirect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from project_b_paper import paper_workspace  # noqa: E402
from ingest_project_b_viewpoint_alsi import ingest_available  # noqa: E402


def watch_captures(stop_event, *, poll_seconds=3):
    isolated = ROOT / "runtime" / "project-b-audit"
    folder = isolated / "source-captures"
    store = isolated / "project_b_futures.sqlite3"
    seen = {}
    while not stop_event.is_set():
        try:
            ingest_available(folder, store, seen)
        except OSError as exc:
            print(f"Isolated futures ingest folder unavailable ({type(exc).__name__})", flush=True)
        stop_event.wait(poll_seconds)


def create_app():
    app = Flask(__name__, template_folder=str(ROOT / "templates"),
                static_folder=str(ROOT / "static"))
    isolated = ROOT / "runtime" / "project-b-audit"
    app.config.update(
        PROJECT_B_STORE_PATH=isolated / "project_b_recovery.sqlite3",
        PROJECT_B_FUTURES_STORE_PATH=isolated / "project_b_futures.sqlite3",
    )
    app.register_blueprint(paper_workspace)

    @app.get("/")
    def swing_workspace():
        return redirect("http://127.0.0.1:5000/")

    @app.get("/health")
    def health():
        return jsonify(service="project-b-isolated", live_execution=False)

    return app


if __name__ == "__main__":
    port = int(os.environ.get("PROJECT_B_PORT", "5001"))
    if not 1024 <= port <= 65535:
        raise SystemExit("PROJECT_B_PORT must be between 1024 and 65535")
    stop = Event()
    watcher = Thread(target=watch_captures, args=(stop,), daemon=True,
                     name="project-b-futures-ingest")
    watcher.start()
    try:
        create_app().run(host="127.0.0.1", port=port, debug=False, use_reloader=False)
    finally:
        stop.set()
        watcher.join(timeout=5)
