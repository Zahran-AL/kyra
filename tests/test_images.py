import os
from io import BytesIO

import pytest
from PIL import Image

from app.core.face import InvalidImage, decode, preprocess


def encoded(image, fmt):
    out = BytesIO()
    image.save(out, fmt)
    return out.getvalue()


def test_files():
    plain = Image.new("RGB", (160, 160))
    for fmt in ["PNG", "JPEG"]:
        data = encoded(plain, fmt)
        assert decode(data).shape == (160, 160, 3)
        with pytest.raises(InvalidImage):
            decode(data[:40])
    with pytest.raises(InvalidImage):
        decode(encoded(plain, "GIF"))
    with pytest.raises(InvalidImage):
        decode(encoded(plain.resize((30, 30)), "PNG"))
    with pytest.raises(InvalidImage, match="No face"):
        preprocess(decode(encoded(plain, "PNG")))


@pytest.mark.skipif(
    not os.getenv("SYNTHETIC_SHEET"), reason="External synthetic input required"
)
def test_real_multiple():
    import numpy as np

    from experiments.prepare_dataset import tiles

    a, b, *_ = tiles()
    with pytest.raises(InvalidImage, match="Multiple"):
        preprocess(np.concatenate([decode(a), decode(b)], axis=1))
