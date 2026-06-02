import re
import numpy as np


class BarcodeReader:
    """Decodes barcodes from images and extracts tracking numbers.

    Uses OpenCV barcode detector (primary) with pyzbar as fallback.
    Image is automatically upscaled if too small for reliable detection.
    """

    # Minimum dimension for reliable barcode detection
    MIN_DIMENSION = 500

    # Tracking number patterns to match in barcode output
    TRACKING_PATTERNS: list[tuple[str, str]] = [
        (r"SF\s*\d{12,14}", "shunfeng"),
        (r"YT\d{12,14}", "yuantong"),
        (r"JDV?\d{12,14}", "jingdong"),
        (r"ZTO\d{8,14}", "zhongtong"),
        (r"ZT0\d{8,14}", "zhongtong"),
        (r"\d{2,4}-[A-Za-z]\d{1,3}-\d{1,4}\s?\d{2,4}(?!\d)", "international-waybill"),
        (r"7\d{11,17}", "sto-express"),
        (r"4\d{11,17}", "yunda"),
        (r"\d{12,18}", "generic-num"),
    ]

    def __init__(self):
        self._cv2_bd: object | None = None

    def _lazy_init(self):
        if self._cv2_bd is None:
            import cv2
            self._cv2_bd = cv2.barcode.BarcodeDetector()

    def read_barcodes(self, image: np.ndarray) -> list[str]:
        """Decode all barcodes found in the image.

        Returns a list of decoded text strings.
        """
        self._lazy_init()
        results: list[str] = []

        processed = self._prepare_image(image)

        # Try OpenCV barcode detector
        for img in processed:
            ret, info, _tp = self._cv2_bd.detectAndDecode(img)
            if ret and info:
                results.append(info)

        # Try pyzbar as fallback if OpenCV found nothing
        if not results:
            try:
                from pyzbar.pyzbar import decode as zbar_decode
                for img in processed:
                    decoded = zbar_decode(img)
                    for d in decoded:
                        text = d.data.decode("utf-8", errors="ignore")
                        if text:
                            results.append(text)
            except Exception:
                pass

        return results

    def _prepare_image(self, image: np.ndarray) -> list[np.ndarray]:
        """Preprocess image for barcode detection.

        Returns list of image variants to try.
        """
        variants: list[np.ndarray] = []
        h, w = image.shape[:2]
        min_dim = min(h, w)

        # Upscale if image is too small
        scale = max(1, self.MIN_DIMENSION // min_dim)
        if scale > 1:
            import cv2
            scaled = cv2.resize(
                image,
                (w * scale, h * scale),
                interpolation=cv2.INTER_CUBIC,
            )
            variants.append(scaled)

            # Also try 2x the upscaled version
            scaled2 = cv2.resize(
                image,
                (w * scale * 2, h * scale * 2),
                interpolation=cv2.INTER_CUBIC,
            )
            variants.append(scaled2)
        else:
            variants.append(image)

        return variants

    def extract_tracking_number(self, image: np.ndarray) -> str | None:
        """Decode barcodes and extract a tracking number from results.

        Returns the first tracking number matched, or None.
        """
        texts = self.read_barcodes(image)
        for text in texts:
            for pattern, _desc in self.TRACKING_PATTERNS:
                m = re.fullmatch(pattern, text)
                if m:
                    return m.group(0)
        return None
