# PackageWatcher 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建离线视频分析工具，检测快递面单并 OCR 识别单号，记录真实时间戳到 JSON

**Architecture:** 单向流水线：抽帧 → ROI 裁剪 → YOLO 面单检测 → PaddleOCR 识别 → JSON 存储。CLI 入口统一编排，所有配置来自 YAML。

**Tech Stack:** Python 3.12, uv, OpenCV, YOLOv8 (ultralytics), PaddleOCR, PyYAML, pytest

---

### Task 1: 项目脚手架

**Files:**
- Create: `pyproject.toml`
- Modify: `.gitignore`

- [ ] **Step 1: 创建 pyproject.toml**

```toml
[project]
name = "package-watcher"
version = "0.1.0"
description = "Analyze video to detect package labels and OCR tracking numbers"
requires-python = ">=3.12"
dependencies = [
    "opencv-python>=4.8",
    "ultralytics>=8.0",
    "paddlepaddle>=2.6",
    "paddleocr>=2.7",
    "numpy>=1.24",
    "pyyaml>=6.0",
]

[project.scripts]
package-watcher = "src.main:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.pytest.ini_options]
testpaths = ["tests"]

[tool.uv]
dev-dependencies = [
    "pytest>=8.0",
]
```

- [ ] **Step 2: 更新 .gitignore**

在现有内容末尾追加：

```
# Test artifacts
.pytest_cache/
tests/__pycache__/
```

- [ ] **Step 3: 初始化 uv 环境并安装依赖**

```bash
uv sync
```

Expected: 依赖安装成功，无报错

- [ ] **Step 4: 创建目录结构**

```bash
mkdir src tests output\screenshots
```

- [ ] **Step 5: 提交**

```bash
git add pyproject.toml .gitignore uv.lock src tests
git commit -m "scaffold: uv project init with dependencies"
```

---

### Task 2: config.yaml 默认配置

**Files:**
- Create: `config.yaml`

- [ ] **Step 1: 创建 config.yaml**

```yaml
video:
  sample_interval: 10

rois:
  - name: "门口"
    x: 200
    y: 100
    width: 400
    height: 300

yolo:
  model_path: "models/label_detector.pt"
  confidence: 0.5

ocr:
  min_confidence: 0.7

output:
  dir: "output"
  save_screenshots: true
```

- [ ] **Step 2: 提交**

```bash
git add config.yaml
git commit -m "feat: add default config.yaml"
```

---

### Task 3: video_reader.py — 视频读取 + 文件名时间解析

**Files:**
- Create: `src/video_reader.py`
- Create: `tests/test_video_reader.py`
- Create: `src/__init__.py`

- [ ] **Step 1: 写时间解析的失败测试**

```python
# tests/test_video_reader.py
import pytest
from datetime import datetime
from src.video_reader import VideoReader


class TestParseFilenameTime:
    def test_underscore_format(self):
        result = VideoReader.parse_filename_time("camera1_20260601_140000.mp4")
        assert result == datetime(2026, 6, 1, 14, 0, 0)

    def test_compact_format(self):
        result = VideoReader.parse_filename_time("cam_20260601140000.mp4")
        assert result == datetime(2026, 6, 1, 14, 0, 0)

    def test_full_path_underscore(self):
        result = VideoReader.parse_filename_time(
            "D:/videos/camera1_20260601_140000.mp4"
        )
        assert result == datetime(2026, 6, 1, 14, 0, 0)

    def test_no_time_in_filename(self):
        result = VideoReader.parse_filename_time("camera1.mp4")
        assert result is None

    def test_filename_with_extra_chars(self):
        result = VideoReader.parse_filename_time("cam_123_20260601_140000_extra.mp4")
        assert result == datetime(2026, 6, 1, 14, 0, 0)
```

- [ ] **Step 2: 运行测试确认失败**

```bash
uv run pytest tests/test_video_reader.py -v
```

Expected: 5 tests FAIL (module not found / class not defined)

- [ ] **Step 3: 实现 parse_filename_time**

```python
# src/video_reader.py
import re
from datetime import datetime
from typing import Generator


class VideoReader:
    @staticmethod
    def parse_filename_time(filename: str) -> datetime | None:
        """Extract datetime from filename patterns:
        - YYYYMMDD_HHMMSS (underscore separated)
        - YYYYMMDDHHMMSS (compact)
        """
        basename = filename.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]

        # Pattern 1: YYYYMMDD_HHMMSS
        m = re.search(r"(\d{8})_(\d{6})", basename)
        if m:
            return datetime.strptime(f"{m.group(1)}{m.group(2)}", "%Y%m%d%H%M%S")

        # Pattern 2: YYYYMMDDHHMMSS (no separator)
        m = re.search(r"(\d{14})", basename)
        if m:
            return datetime.strptime(m.group(1), "%Y%m%d%H%M%S")

        return None
```

```python
# src/__init__.py
"""PackageWatcher - Video analysis for package label detection."""
```

- [ ] **Step 4: 运行测试确认通过**

```bash
uv run pytest tests/test_video_reader.py -v
```

Expected: 5 tests PASS

- [ ] **Step 5: 扩展 VideoReader，写视频读取测试**

```python
# tests/test_video_reader.py (追加)
class TestVideoReaderInit:
    def test_missing_video_raises(self):
        with pytest.raises(FileNotFoundError):
            VideoReader("nonexistent.mp4")

    def test_no_time_in_filename_raises_without_start_time(self):
        with pytest.raises(ValueError, match="start_time"):
            VideoReader("camera1.mp4")

    def test_no_time_in_filename_ok_with_start_time(self):
        reader = VideoReader(
            "camera1.mp4", start_time=datetime(2026, 6, 1, 14, 0, 0)
        )
        assert reader._start_time == datetime(2026, 6, 1, 14, 0, 0)
```

- [ ] **Step 6: 运行测试确认失败**

```bash
uv run pytest tests/test_video_reader.py::TestVideoReaderInit -v
```

Expected: 3 tests FAIL

- [ ] **Step 7: 实现 VideoReader.__init__ 和 frames**

```python
# src/video_reader.py (替换 / 追加)
import re
import os
from datetime import datetime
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
        from datetime import timedelta
        return self._start_time + timedelta(seconds=offset_seconds)

    @property
    def start_time(self) -> datetime:
        return self._start_time
```

- [ ] **Step 8: 运行测试确认通过**

```bash
uv run pytest tests/test_video_reader.py -v
```

Expected: 8 tests PASS

- [ ] **Step 9: 提交**

```bash
git add src/__init__.py src/video_reader.py tests/test_video_reader.py
git commit -m "feat: add video reader with filename time parsing"
```

---

### Task 4: roi_manager.py — ROI 配置加载与裁剪

**Files:**
- Create: `src/roi_manager.py`
- Create: `tests/test_roi_manager.py`

- [ ] **Step 1: 写测试**

```python
# tests/test_roi_manager.py
import numpy as np
import pytest
import tempfile
import os
from src.roi_manager import ROIManager, ROIConfig


class TestROIConfig:
    def test_from_dict(self):
        d = {"name": "test", "x": 10, "y": 20, "width": 100, "height": 200}
        roi = ROIConfig.from_dict(d)
        assert roi.name == "test"
        assert roi.x == 10
        assert roi.y == 20
        assert roi.width == 100
        assert roi.height == 200


class TestROIManager:
    def _write_config(self, content: str) -> str:
        tmp = tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False, encoding="utf-8"
        )
        tmp.write(content)
        tmp.close()
        return tmp.name

    def test_load_rois(self):
        yaml_content = """
rois:
  - name: "door"
    x: 10
    y: 20
    width: 100
    height: 50
  - name: "shelf"
    x: 200
    y: 300
    width: 80
    height: 60
"""
        config_path = self._write_config(yaml_content)
        try:
            mgr = ROIManager(config_path)
            assert len(mgr.rois) == 2
            assert mgr.rois[0].name == "door"
            assert mgr.rois[1].name == "shelf"
        finally:
            os.unlink(config_path)

    def test_crop_rois_returns_correct_count(self):
        yaml_content = """
rois:
  - name: "door"
    x: 0
    y: 0
    width: 50
    height: 50
  - name: "shelf"
    x: 50
    y: 0
    width: 50
    height: 50
"""
        config_path = self._write_config(yaml_content)
        try:
            mgr = ROIManager(config_path)
            frame = np.zeros((100, 100, 3), dtype=np.uint8)
            crops = mgr.crop_rois(frame)
            assert len(crops) == 2
            assert crops[0][0] == "door"
            assert crops[1][0] == "shelf"
            assert crops[0][1].shape == (50, 50, 3)
            assert crops[1][1].shape == (50, 50, 3)
        finally:
            os.unlink(config_path)

    def test_crop_clamps_to_frame_bounds(self):
        yaml_content = """
rois:
  - name: "overflow"
    x: 80
    y: 80
    width: 50
    height: 50
"""
        config_path = self._write_config(yaml_content)
        try:
            mgr = ROIManager(config_path)
            frame = np.zeros((100, 100, 3), dtype=np.uint8)
            crops = mgr.crop_rois(frame)
            assert crops[0][1].shape == (20, 20, 3)
        finally:
            os.unlink(config_path)
```

- [ ] **Step 2: 运行测试确认失败**

```bash
uv run pytest tests/test_roi_manager.py -v
```

Expected: 4 tests FAIL

- [ ] **Step 3: 实现 ROI 模块**

```python
# src/roi_manager.py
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
```

- [ ] **Step 4: 运行测试确认通过**

```bash
uv run pytest tests/test_roi_manager.py -v
```

Expected: 4 tests PASS

- [ ] **Step 5: 提交**

```bash
git add src/roi_manager.py tests/test_roi_manager.py
git commit -m "feat: add ROI manager with config loading and cropping"
```

---

### Task 5: result_store.py — JSON 结果存储

**Files:**
- Create: `src/result_store.py`
- Create: `tests/test_result_store.py`

- [ ] **Step 1: 写测试**

```python
# tests/test_result_store.py
import json
import os
import tempfile
from datetime import datetime
from src.result_store import ResultStore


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
```

- [ ] **Step 2: 运行测试确认失败**

```bash
uv run pytest tests/test_result_store.py -v
```

Expected: 6 tests FAIL

- [ ] **Step 3: 实现 ResultStore**

```python
# src/result_store.py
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
```

- [ ] **Step 4: 运行测试确认通过**

```bash
uv run pytest tests/test_result_store.py -v
```

Expected: 6 tests PASS

- [ ] **Step 5: 提交**

```bash
git add src/result_store.py tests/test_result_store.py
git commit -m "feat: add result store with JSON persistence and dedup"
```

---

### Task 6: label_detector.py — YOLO 面单检测

**Files:**
- Create: `src/label_detector.py`
- Create: `tests/test_label_detector.py`

- [ ] **Step 1: 写测试**

```python
# tests/test_label_detector.py
import numpy as np
import pytest
from src.label_detector import LabelDetector


class TestLabelDetector:
    def test_init_with_nonexistent_model_raises(self):
        with pytest.raises(FileNotFoundError):
            LabelDetector("nonexistent.pt")

    def test_detect_on_dummy_image_returns_list(self):
        """With a real model, at minimum returns a list (even if empty)."""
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
```

- [ ] **Step 2: 运行测试（model not found test 通过，integration skip）**

```bash
uv run pytest tests/test_label_detector.py -v
```

Expected: 1 PASS, 1 SKIP

- [ ] **Step 3: 实现 LabelDetector**

```python
# src/label_detector.py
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
```

- [ ] **Step 4: 运行测试确认通过**

```bash
uv run pytest tests/test_label_detector.py -v
```

Expected: 1 PASS, 1 SKIP

- [ ] **Step 5: 提交**

```bash
git add src/label_detector.py tests/test_label_detector.py
git commit -m "feat: add YOLO label detector"
```

---

### Task 7: ocr_engine.py — PaddleOCR 单号识别

**Files:**
- Create: `src/ocr_engine.py`
- Create: `tests/test_ocr_engine.py`

- [ ] **Step 1: 写测试**

```python
# tests/test_ocr_engine.py
import numpy as np
import pytest
from src.ocr_engine import OCREngine


class TestTrackingPatterns:
    def setup_method(self):
        self.engine = OCREngine(min_confidence=0.7)

    def test_sf_express(self):
        assert self.engine._match_tracking_number("SF1234567890123") == "SF1234567890123"

    def test_yto_express(self):
        assert self.engine._match_tracking_number("YT1234567890123") == "YT1234567890123"

    def test_jd_express(self):
        assert self.engine._match_tracking_number("JD1234567890123") == "JD1234567890123"

    def test_numeric_only(self):
        assert self.engine._match_tracking_number("1234567890123456") == "1234567890123456"

    def test_extract_from_noisy_text(self):
        result = self.engine._match_tracking_number("text SF1234567890123 noise")
        assert result == "SF1234567890123"

    def test_no_match_returns_none(self):
        assert self.engine._match_tracking_number("no tracking here") is None

    def test_too_short_numeric(self):
        assert self.engine._match_tracking_number("12345") is None
```

- [ ] **Step 2: 运行测试确认失败**

```bash
uv run pytest tests/test_ocr_engine.py -v
```

Expected: 7 tests FAIL

- [ ] **Step 3: 实现 OCREngine**

```python
# src/ocr_engine.py
import re
from typing import Any

import numpy as np


class OCREngine:
    # Common Chinese express tracking number patterns
    PATTERNS: list[tuple[str, str]] = [
        # (regex, description)
        (r"SF\d{12,14}", "顺丰"),
        (r"YT\d{12,14}", "圆通"),
        (r"JDV?\d{12,14}", "京东"),
        (r"ZTO\d{8,14}", "中通"),
        (r"7\d{11,13}", "中通数字"),
        (r"4\d{11,13}", "韵达"),
        (r"\d{13,18}", "通用数字串"),
    ]

    def __init__(self, min_confidence: float = 0.7):
        self._min_confidence = min_confidence
        self._ocr: Any = None  # Lazy init

    def _lazy_init_ocr(self):
        if self._ocr is None:
            from paddleocr import PaddleOCR
            self._ocr = PaddleOCR(lang="ch", use_angle_cls=True)

    def extract_tracking_number(self, image: np.ndarray) -> str | None:
        """Run OCR on image and extract tracking number."""
        self._lazy_init_ocr()
        results = self._ocr.ocr(image, cls=True)

        if results is None or results[0] is None:
            return None

        texts = []
        for line in results[0]:
            text = line[1][0]
            conf = line[1][1]
            if conf >= self._min_confidence:
                texts.append(text)

        full_text = " ".join(texts)
        return self._match_tracking_number(full_text)

    def _match_tracking_number(self, text: str) -> str | None:
        """Apply regex patterns to find tracking number."""
        for pattern, _desc in self.PATTERNS:
            m = re.search(pattern, text)
            if m:
                return m.group(0)
        return None
```

- [ ] **Step 4: 运行测试确认通过**

```bash
uv run pytest tests/test_ocr_engine.py -v
```

Expected: 7 tests PASS

- [ ] **Step 5: 提交**

```bash
git add src/ocr_engine.py tests/test_ocr_engine.py
git commit -m "feat: add PaddleOCR engine with tracking number extraction"
```

---

### Task 8: main.py — CLI 编排

**Files:**
- Create: `src/main.py`

- [ ] **Step 1: 实现 main.py**

```python
# src/main.py
import argparse
import sys
from datetime import datetime
from pathlib import Path

import cv2

from src.video_reader import VideoReader
from src.roi_manager import ROIManager
from src.label_detector import LabelDetector
from src.ocr_engine import OCREngine
from src.result_store import ResultStore


def main():
    parser = argparse.ArgumentParser(
        description="PackageWatcher - Detect package labels and OCR tracking numbers"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # analyze subcommand
    analyze_parser = subparsers.add_parser("analyze", help="Analyze a video file")
    analyze_parser.add_argument("video", help="Path to video file")
    analyze_parser.add_argument(
        "-c", "--config", default="config.yaml", help="Path to config file"
    )
    analyze_parser.add_argument(
        "--start-time", help="Start time (YYYY-MM-DD HH:MM:SS) for videos without timestamp in filename"
    )

    args = parser.parse_args()

    if args.command == "analyze":
        return run_analyze(args)

    return 0


def run_analyze(args) -> int:
    import yaml

    config_path = args.config
    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    sample_interval = config.get("video", {}).get("sample_interval", 10)
    output_dir = config.get("output", {}).get("dir", "output")
    save_screenshots = config.get("output", {}).get("save_screenshots", True)
    yolo_model = config.get("yolo", {}).get("model_path", "models/label_detector.pt")
    yolo_conf = config.get("yolo", {}).get("confidence", 0.5)
    ocr_conf = config.get("ocr", {}).get("min_confidence", 0.7)

    # Parse start time
    start_time = None
    if args.start_time:
        start_time = datetime.strptime(args.start_time, "%Y-%m-%d %H:%M:%S")

    # Init modules
    try:
        reader = VideoReader(args.video, sample_interval, start_time)
        roi_manager = ROIManager(config_path)
        detector = LabelDetector(yolo_model, yolo_conf)
        ocr = OCREngine(ocr_conf)
        store = ResultStore(output_dir)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    video_name = Path(args.video).name
    frame_count = 0
    detection_count = 0
    ocr_success_count = 0

    print(f"Video: {video_name}")
    print(f"Start time: {reader.start_time}")
    print(f"ROIs: {[r.name for r in roi_manager.rois]}")
    print(f"Processing...")

    for frame, frame_idx, ts_sec, real_time in reader.frames():
        frame_count += 1

        # Crop ROIs
        rois = roi_manager.crop_rois(frame)

        for roi_name, roi_image in rois:
            # Detect labels
            detections = detector.detect(roi_image)

            for det in detections:
                detection_count += 1
                x, y, w, h = det["bbox"]

                # Crop label region
                label_image = roi_image[y : y + h, x : x + w]

                if label_image.size == 0:
                    continue

                # OCR
                tracking_number = ocr.extract_tracking_number(label_image)

                if tracking_number is None:
                    continue

                ocr_success_count += 1

                # Format time
                total_seconds = int(ts_sec)
                hours = total_seconds // 3600
                minutes = (total_seconds % 3600) // 60
                seconds = total_seconds % 60
                time_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"

                result = {
                    "tracking_number": tracking_number,
                    "video_file": video_name,
                    "timestamp_sec": round(ts_sec, 1),
                    "time_str": time_str,
                    "real_time": real_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "roi_name": roi_name,
                    "confidence": round(det["confidence"], 2),
                    "screenshot": "",
                }

                # Save screenshot
                if save_screenshots:
                    ss_path = store.save_screenshot(
                        label_image, tracking_number, ts_sec
                    )
                    result["screenshot"] = ss_path

                saved = store.save(result)
                if saved:
                    print(f"  {tracking_number} @ {time_str} [{roi_name}]")

    print(f"\nDone. Frames: {frame_count}, Detections: {detection_count}, OCR hits: {ocr_success_count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 2: 验证 CLI 参数解析**

```bash
uv run python -m src.main --help
uv run python -m src.main analyze --help
```

Expected: 帮助文本正常输出

- [ ] **Step 3: 提交**

```bash
git add src/main.py
git commit -m "feat: add CLI entry point with analyze command"
```

---

### Task 9: 端到端验证

**Files:**
- Create: (None, manual test)

- [ ] **Step 1: 创建测试视频（1 秒黑帧）**

```bash
uv run python -c "
import cv2, numpy as np
fourcc = cv2.VideoWriter_fourcc(*'mp4v')
out = cv2.VideoWriter('test_20260601_140000.mp4', fourcc, 10.0, (640, 480))
for i in range(10):
    out.write(np.zeros((480, 640, 3), dtype=np.uint8))
out.release()
print('Test video created')
"
```

- [ ] **Step 2: 运行 analyze（无模型时面单检测为空，但不崩溃）**

```bash
uv run python -m src.main analyze test_20260601_140000.mp4
```

Expected: 正常完成，输出 "Done."（0 次检测，因为没有模型）

- [ ] **Step 3: 验证错误处理 — 不存在的文件**

```bash
uv run python -m src.main analyze nonexistent.mp4
```

Expected: 输出错误信息并退出（exit code 1）

- [ ] **Step 4: 验证错误处理 — 无时间戳文件名**

```bash
uv run python -c "
import cv2, numpy as np
fourcc = cv2.VideoWriter_fourcc(*'mp4v')
out = cv2.VideoWriter('no_time.mp4', fourcc, 10.0, (640, 480))
for i in range(10):
    out.write(np.zeros((480, 640, 3), dtype=np.uint8))
out.release()
"
uv run python -m src.main analyze no_time.mp4
```

Expected: 输出错误信息并退出（exit code 1）

- [ ] **Step 5: 验证 --start-time 兜底**

```bash
uv run python -m src.main analyze no_time.mp4 --start-time "2026-06-01 14:00:00"
```

Expected: 正常完成

- [ ] **Step 6: 清理测试文件并提交**

```bash
rm test_20260601_140000.mp4 no_time.mp4
git add -A
git commit -m "verify: end-to-end smoke test"
```
