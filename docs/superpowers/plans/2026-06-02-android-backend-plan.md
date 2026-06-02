# PackageWatcher Android Backend Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a Python FastAPI backend that manages multi-station package recording with RTSP cameras and USB relay-controlled lights, plus an Android app for barcode scanning and recording control.

**Architecture:** Monolithic FastAPI server with StationManager orchestrating per-station HardwareController (pyserial relay) and RecordingManager (ffmpeg subprocess). SQLite stores tracking numbers and video metadata as JSON. Android app communicates via REST JSON.

**Tech Stack:** Python 3.12+, FastAPI, SQLite, pyserial, ffmpeg (subprocess), pytest. Android: Kotlin, CameraX, ML Kit Barcode Scanning, Retrofit.

**Design Spec:** docs/superpowers/specs/2026-06-02-package-watcher-android-redesign.md

---
## File Structure

### Backend (src/package_watcher/)

| File | Responsibility |
|------|---------------|
| config.py | Load config.yaml |
| db.py | SQLite init, CRUD for trackings |
| models.py | Pydantic request/response models |
| hardware_controller.py | USB relay light control via pyserial |
| recording_manager.py | ffmpeg subprocess RTSP recording |
| station_manager.py | StationManager orchestrating per-station hardware |
| server.py | FastAPI app, route handlers |

### Android (android/)

| Path | Responsibility |
|------|---------------|
| MainActivity.kt | App entry, navigation |
| StationSelectFragment.kt | Station list + selection |
| ScanFragment.kt | Camera preview + barcode |
| RecordingFragment.kt | Recording status + stop button |
| ApiService.kt | Retrofit interface |
| models/Models.kt | Data classes |

---

## Backend Tasks

### Task 1: Config loading
**Files:** pyproject.toml, config.yaml, src/package_watcher/config.py, tests/test_config.py

- [ ] Add deps to pyproject.toml: fastapi>=0.115.0, uvicorn[standard]>=0.30.0, pyserial>=3.5, pyyaml>=6.0. Run uv sync.
- [ ] Update config.yaml: multi-station with camera_rtsp, light_port, light_channel per station, output_dir, database_path.
- [ ] Write config.py: TypedDict StationConfig and AppConfig, load_config() with PyYAML.
- [ ] Write test_config.py: test valid load, test FileNotFoundError.
- [ ] Run: uv run pytest tests/test_config.py -v. Expected: 2 PASS.
- [ ] Commit: git add pyproject.toml config.yaml src/package_watcher/config.py tests/test_config.py && git commit -m "feat: add config loading with multi-station support"

### Task 2: Pydantic models
**Files:** src/package_watcher/models.py

- [ ] Write CheckRequest, CheckResponse, StartRequest, StartResponse, StopRequest, StopResponse, VideoSegment, TrackingItem, TrackingListResponse.
- [ ] Commit: git add src/package_watcher/models.py && git commit -m "feat: add Pydantic API models"

### Task 3: SQLite database layer
**Files:** src/package_watcher/db.py, tests/test_db.py

- [ ] Write init_db(db_path): create trackings table with columns (id, tracking_no UNIQUE, status, videos JSON TEXT, created_at, updated_at), create index.
- [ ] Write upsert_tracking(conn, tracking_no, status): INSERT ON CONFLICT DO UPDATE.
- [ ] Write get_tracking(conn, tracking_no): SELECT by tracking_no, parse videos JSON.
- [ ] Write append_video(conn, tracking_no, video_dict): load videos JSON, append, save back.
- [ ] Write list_trackings(conn, q=None, page=1, size=20): LIKE search, ORDER BY updated_at DESC, pagination, return (items, total).
- [ ] Write get_tracking_by_id(conn, tracking_id).
- [ ] Write tests: init creates table, upsert+get, upsert updates existing, append_video, search by q, pagination (6 tests).
- [ ] Run: uv run pytest tests/test_db.py -v. Expected: 6 PASS.
- [ ] Commit.

### Task 4: HardwareController (USB relay)
**Files:** src/package_watcher/hardware_controller.py, tests/test_hardware_controller.py

- [ ] Write HardwareController(port, channel): pyserial.Serial, _ensure_connected() lazy init.
- [ ] light_on(): send bytes [0xA0, 0x01, channel, 0x01, checksum].
- [ ] light_off(): send bytes [0xA0, 0x01, channel, 0x00, checksum].
- [ ] close(): close serial if open.
- [ ] Write tests with mock: verify on/off byte sequences, close. 3 tests.
- [ ] Run: uv run pytest tests/test_hardware_controller.py -v. Expected: 3 PASS.
- [ ] Commit.

### Task 5: RecordingManager (ffmpeg)
**Files:** src/package_watcher/recording_manager.py, tests/test_recording_manager.py

- [ ] Write RecordingManager(rtsp_url, output_dir).
- [ ] start(tracking_no): subprocess.Popen ffmpeg with -rtsp_transport tcp, -i rtsp_url, -c copy, -f mp4, -y, output file named {timestamp}_{tracking_no}.mp4. stdin=PIPE, stdout/stderr=DEVNULL.
- [ ] stop(): send b"q\n" to stdin (graceful exit, ffmpeg finalizes MP4). wait(timeout=10). On timeout, kill(). Return dict with file, size, duration_ms, started_at, stopped_at.
- [ ] is_recording property: process not None and poll() is None.
- [ ] Write tests: mock Popen, verify ffmpeg args, stop sends q, is_recording state, stop without start raises. 4 tests.
- [ ] Run: uv run pytest tests/test_recording_manager.py -v. Expected: 4 PASS.
- [ ] Commit.

### Task 6: StationManager
**Files:** src/package_watcher/station_manager.py, tests/test_station_manager.py

- [ ] Write Station dataclass: station_id, hardware (HardwareController), recording (RecordingManager), start_recording, stop_recording, is_recording, close.
- [ ] Write StationManager(config): create Station per config entry. get_station(id), list_stations(), close_all().
- [ ] Tests: list stations, get station, unknown station raises ValueError. 3 tests.
- [ ] Run: uv run pytest tests/test_station_manager.py -v. Expected: 3 PASS.
- [ ] Commit.

### Task 7: FastAPI server
**Files:** src/package_watcher/server.py, src/package_watcher/__init__.py, tests/test_server.py

- [ ] Write lifespan: load config, init StationManager, init DB. Cleanup on shutdown.
- [ ] GET /api/stations: return station_manager.list_stations().
- [ ] POST /api/check: get tracking from DB, return status (new if not found).
- [ ] POST /api/start: get station, check not already recording. recording.start(tracking_no), then hardware.light_on(), then upsert status=recording.
- [ ] POST /api/stop: get station, recording.stop(), append_video + upsert status=done, then hardware.light_off().
- [ ] GET /api/trackings: q, page, size params. list_trackings from DB.
- [ ] GET /api/trackings/{id}: get_tracking_by_id.
- [ ] Write integration test with TestClient, mock StationManager, in-memory SQLite. Test: stations list, check new, start+stop flow, trackings list. 4 tests.
- [ ] Run all: uv run pytest tests/ -v -k "test_config or test_db or test_hardware or test_recording or test_station or test_server". All PASS.
- [ ] Commit.

## Android App Tasks

### Task 8: Project scaffold + API client
- [ ] Create android/ with Gradle project structure.
- [ ] Write ApiService.kt: Retrofit interface with GET /api/stations, POST /api/check, POST /api/start, POST /api/stop, GET /api/trackings.
- [ ] Write Models.kt: data classes matching Pydantic models.
- [ ] Write RetrofitClient.kt: singleton with configurable BASE_URL.
- [ ] Commit.

### Task 9: Station selection screen
- [ ] Write fragment_station_select.xml: title, RecyclerView, confirm Button.
- [ ] Write StationSelectFragment.kt: load stations from API on create, populate RecyclerView, on item select enable button, on confirm navigate to ScanFragment with station_id argument.
- [ ] Commit.

### Task 10: Barcode scanning screen
- [ ] Write ScanFragment.kt: CameraX preview + ML Kit Barcode Scanning.
- [ ] On barcode detected: call /api/check. Show button based on status: new -> "开启录制", recording -> "停止录制", done -> "重新录制".
- [ ] Start button -> POST /api/start with station_id, navigate to RecordingFragment.
- [ ] Stop button -> POST /api/stop, show result.
- [ ] Commit.

### Task 11: Recording control screen
- [ ] Write RecordingFragment.kt: show tracking_no, elapsed timer (Chronometer or Handler), stop button.
- [ ] Stop button calls /api/stop with station_id. Navigate back to ScanFragment.
- [ ] Commit.

## Integration

### Task 12: End-to-end test
- [ ] Start server: uv run uvicorn package_watcher.server:app --host 0.0.0.0 --port 8000
- [ ] curl test: GET /api/stations, POST /api/check, POST /api/start, POST /api/stop, GET /api/trackings.
- [ ] Connect Android app to backend, test: station select -> scan -> start recording -> stop recording.
- [ ] Commit any fixes.

### Task 13: Update AGENTS.md
- [ ] Replace old pipeline documentation with new Android + backend architecture.
- [ ] Add Android build instructions.
- [ ] Commit.
