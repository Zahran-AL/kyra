import hashlib
import time
from functools import lru_cache
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch
from facenet_pytorch import InceptionResnetV1

from app.core.face import decode, preprocess

torch.set_num_threads(4)
paths = {
    "pytorch": Path("models/facenet.pt"),
    "fp32": Path("models/fp32.onnx"),
    "int8": Path("models/int8.onnx"),
}


@lru_cache
def encoder(model):
    path = paths[model]
    if model == "pytorch":
        if (
            hashlib.sha256(path.read_bytes()).hexdigest()
            != "281cebca8662831adb987a874bdcb36e73f5b1c6dc5ee5878f305e985625d99b"
        ):
            raise RuntimeError("Invalid checkpoint checksum")
        net = InceptionResnetV1(num_classes=8631, classify=False)
        weights = torch.load(path, map_location="cpu", weights_only=True)
        net.logits = torch.nn.Linear(512, 8631)
        net.load_state_dict(weights)
        return net.eval()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    return ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


@torch.inference_mode()
def embed(model, x):
    session = encoder(model)
    if model == "pytorch":
        out = session(torch.from_numpy(x)).numpy()
    else:
        out = session.run(None, {"face": x})[0]
    if out.shape != (1, 512) or not np.isfinite(out).all():
        raise RuntimeError("Invalid model output")
    return out[0]


def cosine(a, b):
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if not np.isfinite(denom) or denom == 0:
        raise ValueError("Invalid norm")
    return float(np.clip(np.dot(a, b) / denom, -1, 1))


def decision(score, threshold):
    return "VERIFIED" if score >= threshold else "REJECTED"


def verify(reference, comparison, model, threshold):
    images = [preprocess(decode(data)) for data in (reference, comparison)]
    encoder(model)
    start = time.perf_counter()
    a, b = [embed(model, x) for x in images]
    latency = (time.perf_counter() - start) * 1000
    score = cosine(a, b)
    return dict(
        model_type=model,
        similarity_score=score,
        threshold=threshold,
        decision=decision(score, threshold),
        inference_latency_ms=latency,
    )
