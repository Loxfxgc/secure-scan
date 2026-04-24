"""
SecureScan | Flask API Server
==============================
REST + Server-Sent Events backend.
Serves the dashboard and streams live monitoring events to the browser.
"""

import os
import csv
import json
import time
import datetime
import threading
from pathlib import Path

from flask import Flask, Response, jsonify, request, send_from_directory, stream_with_context
from flask_cors import CORS

import monitor

# ── App setup ──────────────────────────────────────────────────────────────────

BASE_DIR     = Path(__file__).parent.parent
LOGS_DIR     = BASE_DIR / "logs"
SHOTS_DIR    = BASE_DIR / "screenshots"
FRONTEND_DIR = BASE_DIR / "frontend"

LOGS_DIR.mkdir(exist_ok=True)
SHOTS_DIR.mkdir(exist_ok=True)

app = Flask(__name__, static_folder=str(FRONTEND_DIR))
CORS(app)

# In-memory log buffer (last 2000 events)
_log_buffer: list[dict] = []
_log_lock = threading.Lock()

# CSV writers
_csv_handles = {}


def _get_csv(name: str):
    if name not in _csv_handles:
        path = LOGS_DIR / f"{name}.csv"
        exists = path.exists()
        f = open(path, "a", newline="")
        _csv_handles[name] = (f, csv.writer(f))
        if not exists:
            headers = {
                "keys":   ["timestamp", "event", "key"],
                "mouse":  ["timestamp", "event", "x", "y", "button", "pressed", "dx", "dy"],
                "system": ["timestamp", "status", "hostname", "ip", "os", "processor"],
                "shots":  ["timestamp", "filename", "path"],
            }
            _csv_handles[name][1].writerow(headers.get(name, []))
    return _csv_handles[name][1]


def _persist(event: dict):
    t = event.get("type")
    ts = event.get("ts", "")
    try:
        if t == "key":
            _get_csv("keys").writerow([ts, event.get("event"), event.get("key")])
            _csv_handles["keys"][0].flush()
        elif t == "mouse":
            _get_csv("mouse").writerow([
                ts, event.get("event"),
                event.get("x"), event.get("y"),
                event.get("button"), event.get("pressed"),
                event.get("dx"), event.get("dy"),
            ])
            _csv_handles["mouse"][0].flush()
        elif t == "screenshot":
            _get_csv("shots").writerow([ts, event.get("filename"), event.get("path")])
            _csv_handles["shots"][0].flush()
        elif t == "system":
            info = event.get("info", {})
            _get_csv("system").writerow([
                ts, event.get("status"),
                info.get("hostname"), info.get("ip_address"),
                info.get("os"), info.get("processor"),
            ])
            _csv_handles["system"][0].flush()
    except Exception:
        pass


def _event_pump():
    """Background thread: drain monitor queue → buffer + CSV."""
    while True:
        try:
            evt = monitor.event_queue.get(timeout=1)
            _persist(evt)
            with _log_lock:
                _log_buffer.append(evt)
                if len(_log_buffer) > 2000:
                    _log_buffer.pop(0)
        except Exception:
            pass


threading.Thread(target=_event_pump, daemon=True).start()


# ── SSE ────────────────────────────────────────────────────────────────────────

def _sse_format(data: dict) -> str:
    return f"data: {json.dumps(data)}\n\n"


@app.route("/api/stream")
def stream():
    def generate():
        idx = 0
        while True:
            with _log_lock:
                chunk = _log_buffer[idx:]
            for evt in chunk:
                yield _sse_format(evt)
            idx += len(chunk)
            # heartbeat
            yield _sse_format({"type": "ping", "ts": datetime.datetime.now().isoformat(),
                                "stats": monitor.get_stats()})
            time.sleep(0.5)
    return Response(stream_with_context(generate()),
                    mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ── REST endpoints ─────────────────────────────────────────────────────────────

@app.route("/api/status")
def status():
    return jsonify({
        "running": monitor._running.is_set(),
        "stats":   monitor.get_stats(),
        "sysinfo": monitor.collect_system_info(),
    })


@app.route("/api/start", methods=["POST"])
def start():
    interval = request.json.get("interval", 30) if request.is_json else 30
    monitor.start(shots_dir=str(SHOTS_DIR), screenshot_interval=interval)
    return jsonify({"ok": True, "message": "Monitoring started"})


@app.route("/api/stop", methods=["POST"])
def stop():
    monitor.stop()
    return jsonify({"ok": True, "message": "Monitoring stopped"})


@app.route("/api/events")
def events():
    limit = int(request.args.get("limit", 200))
    etype = request.args.get("type")
    with _log_lock:
        evts = list(_log_buffer)
    if etype:
        evts = [e for e in evts if e.get("type") == etype]
    return jsonify(evts[-limit:])


@app.route("/api/screenshots")
def screenshots():
    files = sorted(SHOTS_DIR.glob("*.png"), reverse=True)
    return jsonify([
        {"filename": f.name, "size": f.stat().st_size,
         "created": datetime.datetime.fromtimestamp(f.stat().st_ctime).isoformat()}
        for f in files[:50]
    ])


@app.route("/api/screenshots/<filename>")
def get_screenshot(filename):
    return send_from_directory(str(SHOTS_DIR), filename)


@app.route("/api/logs/download/<name>")
def download_log(name):
    allowed = {"keys", "mouse", "system", "shots"}
    if name not in allowed:
        return jsonify({"error": "not found"}), 404
    return send_from_directory(str(LOGS_DIR), f"{name}.csv", as_attachment=True)


@app.route("/api/sysinfo")
def sysinfo():
    return jsonify(monitor.collect_system_info())


# ── Frontend ───────────────────────────────────────────────────────────────────

@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def serve_frontend(path):
    if path and (FRONTEND_DIR / path).exists():
        return send_from_directory(str(FRONTEND_DIR), path)
    return send_from_directory(str(FRONTEND_DIR), "index.html")


if __name__ == "__main__":
    print("\n" + "=" * 55)
    print("  SecureScan Server  →  http://localhost:5500")
    print("=" * 55 + "\n")
    app.run(host="0.0.0.0", port=5500, debug=False, threaded=True)
