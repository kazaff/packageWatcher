import re
from typing import Any

import numpy as np

from package_watcher.barcode_reader import BarcodeReader


class OCREngine:
    PATTERNS: list[tuple[str, str]] = [
        (r"SF\s*\d{12,14}", "shunfeng"),
        (r"YT\d{12,14}", "yuantong"),
        (r"JDV?\d{12,14}", "jingdong"),
        (r"ZTO\d{8,14}", "zhongtong"),
        (r"ZT0\d{8,14}", "zhongtong"),  # common OCR misread: O->0
        (r"\d{2,4}-[A-Za-z]\d{1,3}-\d{1,4}\s?\d{2,4}(?!\d)", "international-waybill"),
        (r"7\d{11,13}", "zhongtong-num"),
        (r"4\d{11,13}", "yunda"),
        (r"\d{12,18}", "generic-num"),
    ]

    def __init__(self, min_confidence: float = 0.7):
        self._min_confidence = min_confidence
        self._ocr: Any = None
        self._barcode_reader: BarcodeReader | None = None

    def _lazy_init_ocr(self):
        if self._ocr is None:
            import torch  # must import before paddleocr on Windows (DLL load order)
            from paddleocr import PaddleOCR

            self._ocr = PaddleOCR(lang="ch", use_angle_cls=True)

    def _lazy_init_barcode(self):
        if self._barcode_reader is None:
            self._barcode_reader = BarcodeReader()

    def extract_tracking_number(self, image: np.ndarray) -> str | None:
        # Try barcode first
        self._lazy_init_barcode()
        barcode_result = self._barcode_reader.extract_tracking_number(image)
        if barcode_result is not None:
            return barcode_result

        # Fall back to OCR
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
        for pattern, _desc in self.PATTERNS:
            m = re.search(pattern, text)
            if m:
                return m.group(0)
        return None