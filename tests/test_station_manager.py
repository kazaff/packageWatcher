from package_watcher.station_manager import StationManager


def make_config(stations=None):
    if stations is None:
        stations = {
            "s1": {
                "camera_rtsp": "rtsp://localhost/s1",
                "light_port": "COM3",
                "light_channel": 1,
            },
            "s2": {
                "camera_rtsp": "rtsp://localhost/s2",
                "light_port": "COM3",
                "light_channel": 2,
            },
        }
    return {
        "stations": stations,
        "output_dir": "/tmp/test",
        "database_path": "/tmp/test.db",
    }


def test_list_stations_returns_ids():
    sm = StationManager(make_config())
    stations = sm.list_stations()
    assert len(stations) == 2
    assert {s["station_id"] for s in stations} == {"s1", "s2"}
    assert stations[0]["camera_rtsp"] == "rtsp://localhost/s1"
    assert stations[0]["light_port"] == "COM3"
    assert stations[0]["light_channel"] == 1


def test_get_station_returns_station():
    sm = StationManager(make_config())
    s = sm.get_station("s1")
    assert s.station_id == "s1"
    assert s.camera_rtsp == "rtsp://localhost/s1"
    assert s.light_port == "COM3"
    assert s.light_channel == 1


def test_get_unknown_station_raises():
    sm = StationManager(make_config())
    try:
        sm.get_station("nonexistent")
        assert False, "Expected ValueError"
    except ValueError:
        pass

from unittest.mock import MagicMock


def test_close_when_recording_stops_and_turns_off_light():
    """close() with active recording: stop → light_off → close"""
    sm = StationManager(make_config())
    station = sm.get_station("s1")

    mock_hardware = MagicMock()
    mock_recording = MagicMock()
    mock_recording.is_recording = True
    station.hardware = mock_hardware
    station.recording = mock_recording

    station.close()

    # 1. recording.stop() called
    mock_recording.stop.assert_called_once()
    # 2. hardware.light_off() called
    mock_hardware.light_off.assert_called_once()
    # 3. hardware.close() called
    mock_hardware.close.assert_called_once()

    # Verify strict order: stop → light_off → close
    calls = mock_hardware.method_calls
    light_off_idx = next(i for i, c in enumerate(calls) if c[0] == "light_off")
    close_idx = next(i for i, c in enumerate(calls) if c[0] == "close")
    assert light_off_idx < close_idx, "light_off must be called before close"


def test_close_when_idle_skips_stop():
    """close() without active recording: light_off → close, no stop"""
    sm = StationManager(make_config())
    station = sm.get_station("s1")

    mock_hardware = MagicMock()
    mock_recording = MagicMock()
    mock_recording.is_recording = False
    station.hardware = mock_hardware
    station.recording = mock_recording

    station.close()

    # recording.stop() NOT called
    mock_recording.stop.assert_not_called()
    # hardware.light_off() called
    mock_hardware.light_off.assert_called_once()
    # hardware.close() called
    mock_hardware.close.assert_called_once()

    # Verify order: light_off → close
    calls = mock_hardware.method_calls
    light_off_idx = next(i for i, c in enumerate(calls) if c[0] == "light_off")
    close_idx = next(i for i, c in enumerate(calls) if c[0] == "close")
    assert light_off_idx < close_idx, "light_off must be called before close"
