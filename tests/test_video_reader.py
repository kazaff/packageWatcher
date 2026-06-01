import pytest
from datetime import datetime
from package_watcher.video_reader import VideoReader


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


class TestVideoReaderInit:
    def test_missing_video_raises(self, tmp_path):
        nonexistent = str(tmp_path / "nonexistent.mp4")
        with pytest.raises(FileNotFoundError):
            VideoReader(nonexistent)

    def test_no_time_in_filename_raises_without_start_time(self, tmp_path):
        p = tmp_path / "camera1.mp4"
        p.write_bytes(b"fake")
        with pytest.raises(ValueError, match="start time"):
            VideoReader(str(p))

    def test_no_time_in_filename_ok_with_start_time(self, tmp_path):
        p = tmp_path / "camera1.mp4"
        p.write_bytes(b"fake")
        reader = VideoReader(
            str(p), start_time=datetime(2026, 6, 1, 14, 0, 0)
        )
        assert reader.start_time == datetime(2026, 6, 1, 14, 0, 0)
