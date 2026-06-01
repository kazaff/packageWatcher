import json
import os
from typing import Any

import cv2
import numpy as np


class ResultStore:

    def __init__(self, output_dir: str = "output"):
        self._dir = output_dir
        self._json_path = os.path.join(output_dir, "results.json")
        self._screenshot_dir = os.path.join(output_dir, "screenshots")
        os.makedirs(self._screenshot_dir, exist_ok=True)
        self._results: list[dict[str, Any]] = self._read_from_disk()
        self._seen: set[str] = {r["tracking_number"] for r in self._results}

    def save(self, result: dict[str, Any]) -> bool:
        """Save a result, skipping if tracking number already seen. Returns True if saved."""
        tracking_number = result.get("tracking_number")
        if tracking_number in self._seen:
            return False
        self._seen.add(tracking_number)
        self._results.append(result)
        with open(self._json_path, "w", encoding="utf-8") as f:
            json.dump(self._results, f, ensure_ascii=False, indent=2)
        return True

    def load_all(self) -> list[dict[str, Any]]:
        return self._results

    def _read_from_disk(self) -> list[dict[str, Any]]:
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
