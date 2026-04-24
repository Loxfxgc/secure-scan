# SecureScan — Enterprise System Monitor

> A full-stack security monitoring platform with a real-time web dashboard, live event streaming, keyboard/mouse analytics, screenshot capture, and structured CSV exports.

---

## Preview

```
http://localhost:5500  →  Live Dashboard
```

The dashboard provides:
- **Real-time event feed** via Server-Sent Events (SSE)
- **Keyboard heatmap** — per-key frequency visualization
- **Mouse movement heatmap** on a canvas renderer
- **Activity timeline** — 60-second rolling bar chart
- **Screenshot gallery** — browsable captured frames
- **System fingerprint** — IP, CPU, OS, hostname
- **CSV export** — one-click download of all log files

---

## Project Structure

```
securescan/
├── run.py                  # ← Start here
├── requirements.txt
├── backend/
│   ├── monitor.py          # Core capture engine (keyboard, mouse, screenshots)
│   └── server.py           # Flask REST + SSE API
├── frontend/
│   └── index.html          # Full dashboard SPA
├── logs/                   # Auto-created: CSV log files
│   ├── keys.csv
│   ├── mouse.csv
│   ├── system.csv
│   └── shots.csv
└── screenshots/            # Auto-created: PNG captures
```

---

## Installation

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the application
python run.py
```

The browser will open automatically at `http://localhost:5500`.

---

## Usage

### Dashboard
1. Click **▶ Start** in the top-right to begin monitoring
2. Watch the live event feed populate in real time
3. Navigate between pages using the sidebar:
   - **Dashboard** — overview stats + live feed + timeline
   - **Live Events** — filterable full event stream
   - **Keyboard** — heatmap + top-key bar chart
   - **Mouse** — movement heatmap + click distribution
   - **Screenshots** — thumbnail gallery of captures
   - **System Info** — machine fingerprint
4. Click **Export Logs** to download all CSVs
5. Click **■ Stop** to end the session

---

## API Reference

| Endpoint | Method | Description |
|---|---|---|
| `GET /api/status` | GET | Monitoring status + live stats |
| `POST /api/start` | POST | Start monitoring |
| `POST /api/stop` | POST | Stop monitoring |
| `GET /api/stream` | GET | SSE stream of all events |
| `GET /api/events` | GET | Buffered events (last 200) |
| `GET /api/screenshots` | GET | List of captured screenshots |
| `GET /api/screenshots/<file>` | GET | Serve screenshot image |
| `GET /api/logs/download/<name>` | GET | Download CSV log |
| `GET /api/sysinfo` | GET | System fingerprint JSON |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Capture Engine | Python, Pynput, PIL (Pillow) |
| Data Layer | Pandas, CSV |
| System Info | Socket, Platform |
| Backend | Flask, Flask-CORS |
| Real-time | Server-Sent Events (SSE) |
| Frontend | Vanilla JS, HTML5 Canvas |
| Fonts | IBM Plex Mono + Outfit |

---

## CSV Log Format

### `logs/keys.csv`
```
timestamp, event, key
2024-01-15T10:23:45.123, press, a
```

### `logs/mouse.csv`
```
timestamp, event, x, y, button, pressed, dx, dy
```

### `logs/system.csv`
```
timestamp, status, hostname, ip, os, processor
```

### `logs/shots.csv`
```
timestamp, filename, path
```

---

## Configuration

Edit constants in `backend/monitor.py`:

```python
# In start() call via server.py or run.py
screenshot_interval = 30   # seconds between screenshots
```

Edit `backend/server.py` for:
- Port number (default: `5500`)
- Max buffer size (default: `2000` events in memory)

---

## Ethical Use

Deploy only on systems you own or have explicit permission to monitor. This tool is built for:
- Endpoint security auditing
- Personal productivity analysis
- Security research & education
- IT compliance monitoring

> ⚠️ Unauthorized monitoring may violate local laws (GDPR, CFAA, IT Act). Always obtain consent before monitoring any system.

---

## Author

Built with Python + Flask + Vanilla JS as a business-grade security monitoring solution.# secure-scan
