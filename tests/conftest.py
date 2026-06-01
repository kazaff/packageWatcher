import os

import pytest
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def _get_font(size: int = 28) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    font_paths = [
        "C:\\Windows\\Fonts\\arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for path in font_paths:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


@pytest.fixture
def make_label_image():
    font = _get_font(22)

    def _make(text: str, width: int = 440, height: int = 120) -> np.ndarray:
        img = Image.new("RGB", (width, height), (250, 248, 240))
        draw = ImageDraw.Draw(img)
        draw.text((30, 40), text, fill="black", font=font)
        return np.array(img)

    return _make