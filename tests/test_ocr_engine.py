import numpy as np
import pytest
from package_watcher.ocr_engine import OCREngine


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
        assert self.engine._match_tracking_number("1234567890123") == "1234567890123"

    def test_extract_from_noisy_text(self):
        result = self.engine._match_tracking_number("text SF1234567890123 noise")
        assert result == "SF1234567890123"

    def test_no_match_returns_none(self):
        assert self.engine._match_tracking_number("no tracking here") is None

    def test_too_short_numeric(self):
        assert self.engine._match_tracking_number("12345") is None
