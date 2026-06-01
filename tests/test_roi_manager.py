import numpy as np
import pytest
import tempfile
import os
from package_watcher.roi_manager import ROIManager, ROIConfig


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
