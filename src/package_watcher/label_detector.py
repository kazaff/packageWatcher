import os

import numpy as np
from ultralytics import YOLO


class LabelDetector:
    def __init__(self, model_path: str, confidence: float = 0.5):
        if not os.path.isfile(model_path):
            raise FileNotFoundError(f"Model file not found: {model_path}")
        self._model = YOLO(model_path)
        self._confidence = confidence

    def detect(self, image: np.ndarray) -> list[dict]:
        """Detect package labels. Returns [{"bbox": (x,y,w,h), "confidence": f}, ...]."""
        results = self._model(image, verbose=False)
        detections = []

        for r in results:
            boxes = r.boxes
            if boxes is None:
                continue
            for box in boxes:
                conf = float(box.conf[0])
                if conf < self._confidence:
                    continue
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                bbox = (int(x1), int(y1), int(x2 - x1), int(y2 - y1))
                detections.append({"bbox": bbox, "confidence": conf})

        return detections
