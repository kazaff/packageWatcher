"""StationManager: orchestrates per-station hardware and recording."""
from package_watcher.config import AppConfig
from package_watcher.hardware_controller import HardwareController
from package_watcher.recording_manager import RecordingManager


class Station:
    def __init__(
        self,
        station_id: str,
        camera_rtsp: str,
        light_port: str,
        light_channel: int,
        output_dir: str,
    ):
        self.station_id = station_id
        self.hardware = HardwareController(port=light_port, channel=light_channel)
        self.recording = RecordingManager(
            rtsp_url=camera_rtsp, output_dir=output_dir
        )

    def start_recording(self, tracking_no: str) -> None:
        self.recording.start(tracking_no)

    def stop_recording(self) -> dict:
        return self.recording.stop()

    @property
    def is_recording(self) -> bool:
        return self.recording.is_recording

    def close(self) -> None:
        self.hardware.close()


class StationManager:
    def __init__(self, config: AppConfig):
        self._stations: dict[str, Station] = {}
        output_dir = config["output_dir"]
        for sid, sc in config["stations"].items():
            self._stations[sid] = Station(
                station_id=sid,
                camera_rtsp=sc["camera_rtsp"],
                light_port=sc["light_port"],
                light_channel=sc["light_channel"],
                output_dir=output_dir,
            )

    def get_station(self, station_id: str) -> Station:
        if station_id not in self._stations:
            raise ValueError(f"Unknown station: {station_id}")
        return self._stations[station_id]

    def list_stations(self) -> list[str]:
        return list(self._stations.keys())

    def close_all(self) -> None:
        for station in self._stations.values():
            station.close()