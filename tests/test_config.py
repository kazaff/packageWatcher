import tempfile
from pathlib import Path
from package_watcher.config import load_config


def test_load_config_returns_typed_dict():
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".yaml", delete=False, encoding="utf-8"
    ) as f:
        f.write("""
stations:
  s1:
    camera_rtsp: rtsp://localhost/stream
    light_port: COM1
    light_channel: 1
output_dir: out/
database_path: db/test.db
""")
        f.flush()
        config = load_config(f.name)

    assert config["stations"]["s1"]["camera_rtsp"] == "rtsp://localhost/stream"
    assert config["stations"]["s1"]["light_channel"] == 1
    assert config["output_dir"] == "out/"
    assert config["database_path"] == "db/test.db"


def test_load_config_missing_file_raises():
    try:
        load_config("nonexistent.yaml")
        assert False, "Expected FileNotFoundError"
    except FileNotFoundError:
        pass
