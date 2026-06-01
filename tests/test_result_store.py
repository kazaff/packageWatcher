import json
import os
import tempfile
from datetime import datetime
from package_watcher.result_store import ResultStore


class TestResultStore:
    def setup_method(self):
        self.tmpdir = tempfile.mkdtemp()
        self.store = ResultStore(output_dir=self.tmpdir)

    def teardown_method(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_save_and_load(self):
        result = {
            "tracking_number": "SF1234567890123",
            "video_file": "test.mp4",
            "timestamp_sec": 125.5,
            "time_str": "00:02:05",
            "real_time": "2026-06-01 14:02:05",
            "roi_name": "door",
            "confidence": 0.92,
            "screenshot": "output/screenshots/SF1234567890123_125.5.jpg",
        }
        self.store.save(result)
        loaded = self.store.load_all()
        assert len(loaded) == 1
        assert loaded[0]["tracking_number"] == "SF1234567890123"

    def test_save_multiple(self):
        r1 = {"tracking_number": "A", "video_file": "t.mp4", "timestamp_sec": 10.0}
        r2 = {"tracking_number": "B", "video_file": "t.mp4", "timestamp_sec": 20.0}
        self.store.save(r1)
        self.store.save(r2)
        assert len(self.store.load_all()) == 2

    def test_dedup_same_tracking_number_within_30s(self):
        r1 = {
            "tracking_number": "SF1234567890123",
            "video_file": "test.mp4",
            "timestamp_sec": 100.0,
        }
        r2 = {
            "tracking_number": "SF1234567890123",
            "video_file": "test.mp4",
            "timestamp_sec": 115.0,
        }
        self.store.save(r1)
        self.store.save(r2)
        assert len(self.store.load_all()) == 1

    def test_no_dedup_same_tracking_number_after_30s(self):
        r1 = {
            "tracking_number": "SF1234567890123",
            "video_file": "test.mp4",
            "timestamp_sec": 100.0,
        }
        r2 = {
            "tracking_number": "SF1234567890123",
            "video_file": "test.mp4",
            "timestamp_sec": 140.0,
        }
        self.store.save(r1)
        self.store.save(r2)
        assert len(self.store.load_all()) == 2

    def test_no_dedup_different_tracking_number(self):
        r1 = {
            "tracking_number": "SF1234567890123",
            "video_file": "test.mp4",
            "timestamp_sec": 100.0,
        }
        r2 = {
            "tracking_number": "YT9876543210987",
            "video_file": "test.mp4",
            "timestamp_sec": 101.0,
        }
        self.store.save(r1)
        self.store.save(r2)
        assert len(self.store.load_all()) == 2

    def test_save_screenshot(self):
        import numpy as np
        img = np.zeros((100, 100, 3), dtype=np.uint8)
        path = self.store.save_screenshot(img, "TEST123", 50.0)
        assert os.path.isfile(path)
        assert path.endswith(".jpg")
