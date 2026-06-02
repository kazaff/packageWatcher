import numpy as np
import pytest
from package_watcher.ocr_engine import OCREngine


class TestTrackingPatterns:
    def setup_method(self):
        self.engine = OCREngine(min_confidence=0.7)

    def test_sf_express(self):
        assert self.engine._match_tracking_number("SF1234567890123") == "SF1234567890123"

    def test_sf_with_spaces(self):
        assert self.engine._match_tracking_number("SF 1234567890123") == "SF 1234567890123"

    def test_yto_express(self):
        assert self.engine._match_tracking_number("YT1234567890123") == "YT1234567890123"

    def test_jd_express(self):
        assert self.engine._match_tracking_number("JD1234567890123") == "JD1234567890123"

    def test_numeric_only(self):
        assert self.engine._match_tracking_number("1234567890123") == "1234567890123"

    def test_extract_from_noisy_text(self):
        result = self.engine._match_tracking_number("text SF1234567890123 noise")
        assert result == "SF1234567890123"


    def test_international_waybill_hyphenated(self):
        assert self.engine._match_tracking_number("832-H18-00 117") == "832-H18-00 117"

    def test_international_waybill_no_space(self):
        assert self.engine._match_tracking_number("832-H18-00117") == "832-H18-00117"

    def test_no_match_returns_none(self):
        assert self.engine._match_tracking_number("no tracking here") is None

    def test_too_short_numeric(self):
        assert self.engine._match_tracking_number("12345") is None



class TestOCREngineIntegration:
    """Integration tests for OCREngine.extract_tracking_number with real PaddleOCR.

    Marked as slow - skip in CI with -m "not slow".
    """

    @pytest.fixture(autouse=True)
    def setup(self):
        self.engine = OCREngine(min_confidence=0.7)

    @pytest.mark.slow
    def test_ocr_extracts_sf_tracking_number(self, make_label_image):
        image = make_label_image("SF1234567890123")
        result = self.engine.extract_tracking_number(image)
        assert result == "SF1234567890123"

    @pytest.mark.slow
    def test_ocr_extracts_numeric_only(self, make_label_image):
        image = make_label_image("1234567890123")
        result = self.engine.extract_tracking_number(image)
        assert result == "1234567890123"

    @pytest.mark.slow
    def test_ocr_extracts_from_noisy_text(self, make_label_image):
        image = make_label_image("Order SF1234567890123 shipped")
        result = self.engine.extract_tracking_number(image)
        assert result == "SF1234567890123"

    @pytest.mark.slow
    def test_ocr_returns_none_for_no_tracking_number(self, make_label_image):
        image = make_label_image("Hello World")
        result = self.engine.extract_tracking_number(image)
        assert result is None

    @pytest.mark.slow
    def test_ocr_engine_reuses_instance(self, make_label_image):
        """Lazy init should only create PaddleOCR once."""
        img1 = make_label_image("SF1234567890123")
        img2 = make_label_image("YT1234567890123")
        r1 = self.engine.extract_tracking_number(img1)
        r2 = self.engine.extract_tracking_number(img2)
        assert r1 == "SF1234567890123"
        assert r2 == "YT1234567890123"
        assert self.engine._ocr is not None


    @pytest.mark.slow
    def test_real_test1_waybill(self):
        """Test OCR on test1.png fixture - international waybill format."""
        import os
        from PIL import Image
        import numpy as np

        fixture_path = os.path.join(
            os.path.dirname(__file__), "fixtures", "labels", "test1.png"
        )
        if not os.path.exists(fixture_path):
            pytest.skip(f"Test1 fixture not found: {fixture_path}")

        image = np.array(Image.open(fixture_path))
        result = self.engine.extract_tracking_number(image)
        print(f"OCR result: {result}")
        assert result == "832-H18-00 117", f"Expected 832-H18-00 117, got {result}"

    @pytest.mark.slow
    def test_real_sf_waybill(self):
        """Test OCR on a real SF Express waybill photo."""
        import os
        from PIL import Image
        import numpy as np

        fixture_path = os.path.join(
            os.path.dirname(__file__), "fixtures", "labels", "sf_real_waybill.jpg"
        )
        if not os.path.exists(fixture_path):
            pytest.skip(f"Real waybill fixture not found: {fixture_path}")

        image = np.array(Image.open(fixture_path))
        result = self.engine.extract_tracking_number(image)
        assert result is not None, "Should extract a tracking number from real waybill"
        assert len(result) >= 12, f"Tracking number too short: {result}"
        assert result.isdigit() or result.startswith("SF"), f"Unexpected format: {result}"