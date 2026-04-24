"""
SecureScan | Core Monitoring Engine
=====================================
Thread-safe activity capture: keyboard, mouse, screenshots, system info.
Emits real-time events via a shared queue consumed by the Flask server.
"""

import os
import queue
import socket
import platform
import threading
import datetime
import time
import json

from PIL import ImageGrab
from pynput import keyboard, mouse

# ── Shared state ───────────────────────────────────────────────────────────────

event_queue: queue.Queue = queue.Queue(maxsize=5000)
_running = threading.Event()
_stats = {
    "keystrokes": 0,
    "mouse_clicks": 0,
    "mouse_moves": 0,
    "screenshots": 0,
    "session_start": None,
}
_stats_lock = threading.Lock()


# ── Helpers ────────────────────────────────────────────────────────────────────

def _emit(kind: str, data: dict):
    payload = {"type": kind, "ts": datetime.datetime.now().isoformat(), **data}
    try:
        event_queue.put_nowait(payload)
    except queue.Full:
        event_queue.get_nowait()   # drop oldest
        event_queue.put_nowait(payload)


def get_stats() -> dict:
    with _stats_lock:
        s = dict(_stats)
    elapsed = 0
    if s["session_start"]:
        elapsed = (datetime.datetime.now() - s["session_start"]).total_seconds()
        s["session_start"] = s["session_start"].isoformat()
    s["elapsed_seconds"] = int(elapsed)
    return s


# ── System Fingerprint ─────────────────────────────────────────────────────────

def collect_system_info() -> dict:
    try:
        ip = socket.gethostbyname(socket.gethostname())
    except Exception:
        ip = "unavailable"
    return {
        "hostname":    platform.node(),
        "ip_address":  ip,
        "os":          f"{platform.system()} {platform.release()}",
        "os_version":  platform.version(),
        "processor":   platform.processor() or platform.machine(),
        "architecture":platform.machine(),
        "python":      platform.python_version(),
        "captured_at": datetime.datetime.now().isoformat(),
    }


# ── Keyboard ───────────────────────────────────────────────────────────────────

def _on_press(key):
    if not _running.is_set():
        return False
    try:
        k = key.char or str(key)
    except AttributeError:
        k = str(key)
    with _stats_lock:
        _stats["keystrokes"] += 1
    _emit("key", {"event": "press", "key": k})


def _on_release(key):
    if not _running.is_set():
        return False
    try:
        k = key.char or str(key)
    except AttributeError:
        k = str(key)
    _emit("key", {"event": "release", "key": k})


# ── Mouse ──────────────────────────────────────────────────────────────────────

_last_move_time = 0

def _on_move(x, y):
    global _last_move_time
    if not _running.is_set():
        return
    now = time.time()
    if now - _last_move_time < 0.1:   # throttle to 10 fps
        return
    _last_move_time = now
    with _stats_lock:
        _stats["mouse_moves"] += 1
    _emit("mouse", {"event": "move", "x": x, "y": y})


def _on_click(x, y, button, pressed):
    if not _running.is_set():
        return
    with _stats_lock:
        _stats["mouse_clicks"] += 1
    _emit("mouse", {
        "event":   "click",
        "x": x, "y": y,
        "button":  str(button).split(".")[-1],
        "pressed": pressed,
    })


def _on_scroll(x, y, dx, dy):
    if not _running.is_set():
        return
    _emit("mouse", {"event": "scroll", "x": x, "y": y, "dx": dx, "dy": dy})


# ── Screenshot ─────────────────────────────────────────────────────────────────

def _screenshot_loop(shots_dir: str, interval: int):
    while _running.is_set():
        try:
            ts   = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            path = os.path.join(shots_dir, f"shot_{ts}.png")
            img  = ImageGrab.grab()
            img.save(path)
            with _stats_lock:
                _stats["screenshots"] += 1
            _emit("screenshot", {"path": path, "filename": f"shot_{ts}.png"})
        except Exception as e:
            _emit("error", {"msg": str(e)})
        time.sleep(interval)


# ── Public API ─────────────────────────────────────────────────────────────────

_kb_listener:    keyboard.Listener | None = None
_mouse_listener: mouse.Listener   | None = None
_shot_thread:    threading.Thread | None = None


def start(shots_dir: str = "screenshots", screenshot_interval: int = 30):
    global _kb_listener, _mouse_listener, _shot_thread
    if _running.is_set():
        return
    _running.set()
    with _stats_lock:
        _stats["session_start"] = datetime.datetime.now()
        _stats["keystrokes"]    = 0
        _stats["mouse_clicks"]  = 0
        _stats["mouse_moves"]   = 0
        _stats["screenshots"]   = 0

    os.makedirs(shots_dir, exist_ok=True)

    _kb_listener = keyboard.Listener(on_press=_on_press, on_release=_on_release)
    _mouse_listener = mouse.Listener(on_move=_on_move, on_click=_on_click, on_scroll=_on_scroll)
    _shot_thread = threading.Thread(target=_screenshot_loop, args=(shots_dir, screenshot_interval), daemon=True)

    _kb_listener.start()
    _mouse_listener.start()
    _shot_thread.start()

    _emit("system", {"status": "started", "info": collect_system_info()})


def stop():
    _running.clear()
    if _kb_listener:
        _kb_listener.stop()
    if _mouse_listener:
        _mouse_listener.stop()
    _emit("system", {"status": "stopped"})