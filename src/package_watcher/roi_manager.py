from dataclasses import dataclass
from typing import Any

import numpy as np
import yaml


@dataclass
class ROIConfig:
    name: str
    x: int
    y: int
    width: int
    height: int

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "ROIConfig":
        return cls(
            name=str(d["name"]),
            x=int(d["x"]),
            y=int(d["y"]),
            width=int(d["width"]),
            height=int(d["height"]),
        )


class ROIManager:
    def __init__(self, config_path: str):
        with open(config_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)

        rois_raw = config.get("rois", [])
        self.rois = [ROIConfig.from_dict(r) for r in rois_raw]

    def crop_rois(self, frame: np.ndarray) -> list[tuple[str, np.ndarray]]:
        """Crop each ROI from frame, clamping to frame bounds."""
        h, w = frame.shape[:2]
        results = []
        for roi in self.rois:
            x1 = max(0, roi.x)
            y1 = max(0, roi.y)
            x2 = min(w, roi.x + roi.width)
            y2 = min(h, roi.y + roi.height)
            crop = frame[y1:y2, x1:x2]
            results.append((roi.name, crop))
        return results
