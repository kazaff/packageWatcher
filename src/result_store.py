import json
import os
from typing import Any

import cv2
import numpy as np


class ResultStore:
    DEDUP_WINDOW_SEC = 30.0

    def __init__(self, output_dir: str = "output"):
        self._dir = output_dir
        self._json_path = os.path.join(output_dir, "results.json")
        self._screenshot_dir = os.path.join(output_dir, "screenshots")
        os.makedirs(self._screenshot_dir, exist_ok=True)

    def save(self, result: dict[str, Any]) -> bool:
        """Save a result, skipping if dedup matches. Returns True if saved."""
        existing = self.load_all()

        for prev in existing:
            if prev.get("tracking_number") == result.get("tracking_number"):
                delta = abs(
                    prev.get("timestamp_sec", 0) - result.get("timestamp_sec", 0)
                )
                if delta <= self.DEDUP_WINDOW_SEC:
                    return False

        existing.append(result)
        with open(self._json_path, "w", encoding="utf-8") as f:
            json.dump(existing, f, ensure_ascii=False, indent=2)
        return True

    def load_all(self) -> list[dict[str, Any]]:
        if not os.path.isfile(self._json_path):
            return []
        with open(self._json_path, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []

    def save_screenshot(
        self, image: np.ndarray, tracking_number: str, timestamp_sec: float
    ) -> str:
        filename = f"{tracking_number}_{timestamp_sec:.1f}.jpg"
        path = os.path.join(self._screenshot_dir, filename)
        cv2.imwrite(path, image)
        return path
