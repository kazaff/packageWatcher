import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    with tempfile.TemporaryDirectory() as tmp:
        import yaml

        config_path = Path(tmp) / "config.yaml"
        config_path.write_text(
            f"""
stations:
  s1:
    camera_rtsp: rtsp://localhost/s1
    light_port: COM3
    light_channel: 1
output_dir: {tmp}
database_path: {tmp}/test.db
""",
            encoding="utf-8",
        )

        with (
            patch(
                "package_watcher.server.load_config"
            ) as mock_load,
            patch(
                "package_watcher.server.init_db"
            ) as mock_init,
            patch(
                "package_watcher.server.StationManager"
            ) as mock_sm_class,
        ):
            from package_watcher.config import load_config

            mock_load.return_value = load_config(str(config_path))

            mock_station = MagicMock()
            mock_station.is_recording = False
            mock_station.stop_recording.return_value = {
                "file": "output/test.mp4",
                "size": 1000,
                "duration_ms": 5000,
                "started_at": "2026-01-01T00:00:00",
                "stopped_at": "2026-01-01T00:00:05",
            }
            mock_sm = MagicMock()
            mock_sm.get_station.return_value = mock_station
            mock_sm.list_stations.return_value = [
                {
                    "station_id": "s1",
                    "camera_rtsp": "rtsp://localhost/s1",
                    "light_port": "COM3",
                    "light_channel": 1,
                }
            ]
            mock_sm_class.return_value = mock_sm

            conn = sqlite3.connect(":memory:", check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("""
                CREATE TABLE trackings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tracking_no TEXT NOT NULL UNIQUE,
                    status TEXT NOT NULL DEFAULT 'new',
                    videos TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            conn.execute(
                "CREATE INDEX idx_tracking_no ON trackings(tracking_no)"
            )
            mock_init.return_value = conn

            import package_watcher.server as server_mod

            server_mod._config = mock_load.return_value
            server_mod._station_manager = mock_sm
            server_mod._db = conn

            from package_watcher.server import app

            with TestClient(app) as c:
                yield c


def test_list_stations(client):
    resp = client.get("/api/stations")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["station_id"] == "s1"
    assert data[0]["camera_rtsp"] == "rtsp://localhost/s1"


def test_check_new_tracking(client):
    resp = client.post("/api/check", json={"tracking_no": "SF123"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "new"


def test_start_and_stop(client):
    resp = client.post(
        "/api/start",
        json={"station_id": "s1", "tracking_no": "SF123"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "recording"

    resp = client.post(
        "/api/stop",
        json={"station_id": "s1", "tracking_no": "SF123"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "done"


def test_list_trackings(client):
    resp = client.get("/api/trackings")
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data
    assert "total" in data
