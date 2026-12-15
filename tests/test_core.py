import os

import numpy as np
import pytest

from app.core import face
from app.core.verification import cosine, decision, verify


def test_math():
    a = np.array([1, 0])
    assert cosine(a, a) == 1 and cosine(a, a[::-1]) == 0
    with pytest.raises(ValueError):
        cosine(a, a * 0)
    assert decision(0.7, 0.7) == "VERIFIED" and decision(0.6, 0.7) == "REJECTED"


@pytest.mark.parametrize("payload", [b"invalid", bytes(face.LIMIT + 1)])
def test_invalid(payload):
    with pytest.raises(face.InvalidImage):
        face.decode(payload)


@pytest.mark.parametrize("boxes", [None, [1, 2]])
def test_count(monkeypatch, boxes):
    from unittest.mock import Mock

    model = Mock()
    model.detect.return_value = boxes, None, None
    monkeypatch.setattr(face, "detector", lambda: model)
    with pytest.raises(face.InvalidImage):
        face.preprocess(None)


@pytest.mark.skipif(
    not os.getenv("SYNTHETIC_SHEET"), reason="External synthetic input required"
)
def test_real():
    from experiments.prepare_dataset import tiles

    a, b, *_ = tiles()
    assert face.preprocess(face.decode(a)).shape == (1, 3, 160, 160)
    result = verify(a, b, "pytorch", 0.7)
    assert -1 <= result["similarity_score"] <= 1
