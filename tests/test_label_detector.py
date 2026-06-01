import numpy as np
import pytest
from package_watcher.label_detector import LabelDetector


class TestLabelDetector:
    def test_init_with_nonexistent_model_raises(self):
        with pytest.raises(FileNotFoundError):
            LabelDetector("nonexistent.pt")

    def test_detect_on_dummy_image_returns_list(self):
        import os
        if not os.path.isfile("models/label_detector.pt"):
            pytest.skip("Model file not found, skipping integration test")

        detector = LabelDetector("models/label_detector.pt")
        image = np.zeros((640, 640, 3), dtype=np.uint8)
        results = detector.detect(image)
        assert isinstance(results, list)
        for r in results:
            assert "bbox" in r
            assert "confidence" in r
            assert len(r["bbox"]) == 4
            assert 0 <= r["confidence"] <= 1
