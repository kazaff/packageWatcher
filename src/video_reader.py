import re
import os
from datetime import datetime, timedelta
from typing import Generator

import cv2
import numpy as np


class VideoReader:
    def __init__(
        self,
        video_path: str,
        sample_interval: int = 10,
        start_time: datetime | None = None,
    ):
        if not os.path.isfile(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")

        self._video_path = video_path
        self._sample_interval = sample_interval
        self._start_time = start_time or self.parse_filename_time(video_path)

        if self._start_time is None:
            raise ValueError(
                "Cannot determine start time from filename. "
                "Use --start-time to specify manually."
            )

    @staticmethod
    def parse_filename_time(filename: str) -> datetime | None:
        basename = filename.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
        m = re.search(r"(\d{8})_(\d{6})", basename)
        if m:
            return datetime.strptime(f"{m.group(1)}{m.group(2)}", "%Y%m%d%H%M%S")
        m = re.search(r"(\d{14})", basename)
        if m:
            return datetime.strptime(m.group(1), "%Y%m%d%H%M%S")
        return None

    def frames(self) -> Generator[tuple[np.ndarray, int, float, datetime], None, None]:
        cap = cv2.VideoCapture(self._video_path)
        try:
            frame_index = 0
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                if frame_index % self._sample_interval == 0:
                    timestamp_ms = cap.get(cv2.CAP_PROP_POS_MSEC)
                    timestamp_sec = timestamp_ms / 1000.0
                    real_time = self._compute_real_time(timestamp_sec)
                    yield frame, frame_index, timestamp_sec, real_time

                frame_index += 1
        finally:
            cap.release()

    def _compute_real_time(self, offset_seconds: float) -> datetime:
        return self._start_time + timedelta(seconds=offset_seconds)

    @property
    def start_time(self) -> datetime:
        return self._start_time
