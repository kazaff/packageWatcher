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
