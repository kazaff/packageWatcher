"""RTSP video recording via ffmpeg subprocess."""
import subprocess
from datetime import datetime, timezone
from pathlib import Path


class RecordingManager:
    def __init__(self, rtsp_url: str, output_dir: str = "output/"):
        self._rtsp_url = rtsp_url
        self._output_dir = Path(output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)
        self._process: subprocess.Popen | None = None
        self._output_file: Path | None = None
        self._started_at: str | None = None

    def start(self, tracking_no: str) -> None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self._output_file = self._output_dir / f"{timestamp}_{tracking_no}.mp4"
        self._started_at = datetime.now(timezone.utc).isoformat()

        self._process = subprocess.Popen(
            [
                "ffmpeg",
                "-rtsp_transport", "tcp",
                "-i", self._rtsp_url,
                "-c:v", "libx264", "-preset", "ultrafast",
                "-c:a", "aac",
                "-f", "mp4",
                "-y",
                str(self._output_file),
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def stop(self) -> dict:
        if self._process is None:
            raise RuntimeError("No recording in progress")

        stopped_at = datetime.now(timezone.utc).isoformat()

        try:
            if self._process.stdin:
                try:
                    self._process.stdin.write(b"q\n")
                    self._process.stdin.flush()
                except OSError:
                    pass
            self._process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self._process.kill()
            self._process.wait()

        self._process = None

        file_size = 0
        if self._output_file and self._output_file.exists():
            file_size = self._output_file.stat().st_size

        started = (
            datetime.fromisoformat(self._started_at)
            if self._started_at
            else datetime.now(timezone.utc)
        )
        stopped = datetime.fromisoformat(stopped_at)
        duration_ms = int(
            (stopped - started).total_seconds() * 1000
        )

        return {
            "file": str(self._output_file) if self._output_file else "",
            "size": file_size,
            "duration_ms": duration_ms,
            "started_at": self._started_at or "",
            "stopped_at": stopped_at,
        }

    @property
    def is_recording(self) -> bool:
        return self._process is not None and self._process.poll() is None
