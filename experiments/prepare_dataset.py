import json
import os
from io import BytesIO
from pathlib import Path

from PIL import Image

from app.core.face import decode, preprocess


def tiles():
    with Image.open(os.environ["SYNTHETIC_SHEET"]) as image:
        for j in range(4):
            for i in range(4):
                stream = BytesIO()
                image.crop(
                    tuple(round(x * image.width / 4) for x in (i, j, i + 1, j + 1))
                ).save(stream, "PNG")
                yield stream.getvalue()


def prepare(manifest=None):
    if manifest:
        data = json.loads(Path(manifest).read_text())
        source = data["source"]
        splits = data["splits"]

        def read(key):
            return (Path(manifest).parent / key).read_bytes()
    else:
        source = "Synthetic 4x4 contact sheet, intended identity labels, smoke only"
        raw = list(tiles())
        splits = {
            "calibration": [[0, 1], [2, 3]],
            "validation": [[4, 5], [6, 7]],
            "test": [[i, i + 1] for i in range(8, 16, 2)],
        }
        read = raw.__getitem__
    import hashlib

    seen = set()
    inputs = {}
    for name in ("calibration", "validation", "test"):
        groups = splits[name]
        if len(groups) < 2:
            raise ValueError("Need two or more identities per split")
        for group in groups:
            if len(group) != 2:
                raise ValueError("Supply two views per identity")
            for key in group:
                content = read(key)
                digest = hashlib.sha256(content).hexdigest()
                if digest in seen:
                    raise ValueError("Repeated image")
                seen.add(digest)
                inputs[key] = preprocess(decode(content))
    return source, splits, inputs
