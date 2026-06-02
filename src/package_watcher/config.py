"""Load configuration from config.yaml."""
from pathlib import Path
from typing import TypedDict
import yaml


class StationConfig(TypedDict):
    camera_rtsp: str
    light_port: str
    light_channel: int


class AppConfig(TypedDict):
    stations: dict[str, StationConfig]
    output_dir: str
    database_path: str


def load_config(path: str | Path = "config.yaml") -> AppConfig:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    return {
        "stations": raw["stations"],
        "output_dir": raw.get("output_dir", "output/"),
        "database_path": raw.get("database_path", "data/trackings.db"),
    }
