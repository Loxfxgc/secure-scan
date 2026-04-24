"""
SecureScan — Quick Launcher
Run this from the project root:
    python run.py
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

# Patch server.py paths to resolve from project root
os.chdir(os.path.dirname(os.path.abspath(__file__)))

from server import app

if __name__ == "__main__":
    import webbrowser, threading
    def _open():
        import time; time.sleep(1.2)
        webbrowser.open("http://localhost:5500")
    threading.Thread(target=_open, daemon=True).start()

    print("\n" + "━"*55)
    print("  SecureScan  |  Enterprise System Monitor")
    print("━"*55)
    print("  Dashboard → http://localhost:5500")
    print("  Press Ctrl+C to quit")
    print("━"*55 + "\n")

    app.run(host="0.0.0.0", port=5500, debug=False, threaded=True)