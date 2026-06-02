import numpy as np
import pytest
from package_watcher.barcode_reader import BarcodeReader


class TestBarcodeReaderTrackingPatterns:
    def setup_method(self):
        self.reader = BarcodeReader()

    def test_extract_sf_express(self):
        reader = BarcodeReader()
        # Override read_barcodes to return known text
        reader.read_barcodes = lambda img: ["SF1234567890123"]
        result = reader.extract_tracking_number(np.zeros((100, 100, 3), dtype=np.uint8))
        assert result == "SF1234567890123"

    def test_extract_yto(self):
        reader = BarcodeReader()
        reader.read_barcodes = lambda img: ["YT9876543210987"]
        result = reader.extract_tracking_number(np.zeros((100, 100, 3), dtype=np.uint8))
        assert result == "YT9876543210987"

    def test_extract_numeric(self):
        reader = BarcodeReader()
        reader.read_barcodes = lambda img: ["123456789012345"]
        result = reader.extract_tracking_number(np.zeros((100, 100, 3), dtype=np.uint8))
        assert result == "123456789012345"

    def test_extract_international_waybill(self):
        reader = BarcodeReader()
        reader.read_barcodes = lambda img: ["832-H18-00 117"]
        result = reader.extract_tracking_number(np.zeros((100, 100, 3), dtype=np.uint8))
        assert result == "832-H18-00 117"

    def test_no_barcodes_returns_none(self):
        reader = BarcodeReader()
        reader.read_barcodes = lambda img: []
        result = reader.extract_tracking_number(np.zeros((100, 100, 3), dtype=np.uint8))
        assert result is None

    def test_no_tracking_number_in_barcode(self):
        reader = BarcodeReader()
        reader.read_barcodes = lambda img: ["HELLO WORLD"]
        result = reader.extract_tracking_number(np.zeros((100, 100, 3), dtype=np.uint8))
        assert result is None


class TestBarcodeReaderImagePreparation:
    def setup_method(self):
        self.reader = BarcodeReader()

    def test_small_image_upscaled(self):
        img = np.zeros((100, 100, 3), dtype=np.uint8)
        variants = self.reader._prepare_image(img)
        assert len(variants) >= 2  # Should produce 2 scaled variants
        for v in variants:
            h, w = v.shape[:2]
            assert h >= 500 or w >= 500

    def test_large_image_not_scaled(self):
        img = np.zeros((800, 800, 3), dtype=np.uint8)
        variants = self.reader._prepare_image(img)
        assert len(variants) == 1
        assert variants[0].shape == (800, 800, 3)
