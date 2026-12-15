from functools import lru_cache
from io import BytesIO

import cv2
import numpy as np
import torch
from facenet_pytorch import MTCNN
from PIL import Image, ImageOps

LIMIT = 5 * 1024 * 1024


class InvalidImage(ValueError):
    pass


def decode(data: bytes):
    if len(data) > LIMIT:
        raise InvalidImage("Image exceeds 5 MiB.")
    try:
        with Image.open(BytesIO(data), formats=["PNG", "JPEG"]) as image:
            if (
                image.width * image.height > 12000000
                or min(image.size) < 40
                or getattr(image, "n_frames", 1) != 1
            ):
                raise InvalidImage(
                    "Use a single still image between 40 px per side and 12 MP."
                )
            image.verify()
        with Image.open(BytesIO(data)) as image:
            rgb = ImageOps.exif_transpose(image).convert("RGB")
            rgb.thumbnail((1024, 1024))
            return np.array(rgb)
    except InvalidImage:
        raise
    except (
        OSError,
        ValueError,
        SyntaxError,
        Image.DecompressionBombError,
        OverflowError,
    ) as e:
        raise InvalidImage("Upload a valid JPEG or PNG.") from e


@lru_cache
def detector():
    return MTCNN(thresholds=[0.6, 0.7, 0.9], keep_all=True, device="cpu").eval()


@torch.inference_mode()
def preprocess(rgb):
    boxes, _, points = detector().detect(rgb, landmarks=True)
    if boxes is None or not len(boxes):
        raise InvalidImage("No face detected.")
    if len(boxes) != 1:
        raise InvalidImage("Multiple faces detected. Use one face per image.")
    target = np.float32([[50, 60], [110, 60], [80, 90], [56, 119], [104, 119]])
    matrix, _ = cv2.estimateAffinePartial2D(
        np.float32(points[0]), target, method=cv2.LMEDS
    )
    if matrix is None:
        raise InvalidImage("Cannot align this face.")
    crop = cv2.warpAffine(rgb, matrix, (160, 160), borderMode=cv2.BORDER_REPLICATE)
    return np.ascontiguousarray(
        ((crop.astype(np.float32) - 127.5) / 128).transpose(2, 0, 1)[None]
    )
