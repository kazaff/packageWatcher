# AGENTS.md - PackageWatcher

> AI agent instructions for the PackageWatcher codebase.

## Project Summary

PackageWatcher is a multi-station package recording system. An Android app scans package tracking numbers via barcode/OCR, a Python FastAPI backend controls RTSP cameras and USB relay lights, and records video segments bound to each tracking number.

## Tech Stack

- **Python** 3.12+ with **uv** for dependency management
- **FastAPI** for REST API backend
- **SQLite** for data persistence
- **pyserial** for USB relay light control
- **ffmpeg** (subprocess) for RTSP video recording
- **pytest** for testing
- **Android**: Kotlin, CameraX, ML Kit Barcode Scanning, Retrofit

## Code Architecture

```
Android App (Kotlin)          Python Backend (FastAPI)
─────────────────────         ────────────────────────
StationSelectFragment ──GET /api/stations──►
ScanFragment          ──POST /api/check ──►  SQLite (trackings)
                      ──POST /api/start ──►  StationManager
RecordingFragment     ──POST /api/stop ───►    ├─ HardwareController (relay)
                                              └─ RecordingManager (ffmpeg)
```

### Backend Modules (`src/package_watcher/`)

| Module | Class | Responsibility |
|--------|-------|----------------|
| `config.py` | - | Load `config.yaml`, return typed `AppConfig` |
| `db.py` | - | SQLite init, CRUD for `trackings` table |
| `models.py` | (Pydantic) | API request/response models |
| `hardware_controller.py` | `HardwareController` | USB relay light on/off via pyserial |
| `recording_manager.py` | `RecordingManager` | ffmpeg subprocess RTSP recording |
| `station_manager.py` | `StationManager`, `Station` | Per-station orchestration |
| `server.py` | (FastAPI routes) | API endpoints, wiring |

### Android Modules (`android/`)

| File | Responsibility |
|------|---------------|
| `MainActivity.kt` | App entry, fragment navigation |
| `StationSelectFragment.kt` | Station list + selection |
| `ScanFragment.kt` | Camera preview + barcode scanning |
| `RecordingFragment.kt` | Recording status + stop button |
| `ApiService.kt` | Retrofit API interface |
| `RetrofitClient.kt` | Retrofit singleton |
| `models/Models.kt` | Kotlin data classes |

## Coding Conventions

- **Python 3.12+ type hints required** on all public method signatures.
- **Single-responsibility classes**: each module owns one concept.
- **No hardcoded paths**: all paths from `config.yaml`.
- **Lazy initialization**: serial port opened on first use.
- **Tests use `tmp_path`/`tempfile`**: never write to real paths.
- **Import style**: `from package_watcher.xxx import ClassName`.
- **ffmpeg graceful stop**: send `q` to stdin, wait 10s, force kill on timeout.

## Key Design Decisions

1. **Station is hardware routing only**: station_id only in start/stop APIs, not in data model.
2. **Light as recording indicator**: light_on() after recording confirmed; light_off() after video bound.
3. **RTSP cameras**: network cameras over RTSP, not USB direct.
4. **USB relay module**: multi-channel relay on one COM port, each channel = one station light.
5. **ffmpeg over OpenCV**: more reliable for RTSP streams, graceful stop via stdin.

## Config Format (`config.yaml`)

```yaml
stations:
  station-1:
    camera_rtsp: "rtsp://192.168.1.10:554/stream"
    light_port: COM3
    light_channel: 1
  station-2:
    camera_rtsp: "rtsp://192.168.1.11:554/stream"
    light_port: COM3
    light_channel: 2

output_dir: output/
database_path: data/trackings.db
```

## Running Commands

```bash
# Install dependencies
uv sync

# Run all tests
uv run pytest tests/ -v

# Start backend server
uv run uvicorn package_watcher.server:app --host 0.0.0.0 --port 8000

# Test API
curl http://localhost:8000/api/stations
curl -X POST http://localhost:8000/api/check -H "Content-Type: application/json" -d '{"tracking_no":"TEST001"}'
```
