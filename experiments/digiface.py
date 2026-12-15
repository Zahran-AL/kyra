"""Non-commercial DigiFace-1M research. See docs/EXPERIMENTS.md before running."""

import hashlib
import io
import itertools
import json
import os
import platform
import time
import uuid
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import onnxruntime as ort
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from app.core.face import InvalidImage, decode, preprocess
from app.core.verification import cosine, embed, paths
from experiments.evaluate import metrics, select_threshold
from experiments.optimize import optimize

URL = "https://facesyntheticspubwedata.z6.web.core.windows.net/wacv-2023/subjects_0-1999_72_imgs.zip"
ETAG = '"0x8DD0F91A114C3C7"'
SIZE = 2938553163
SEED = 42
MODELS = ("fp32", "int8")


class RemoteArchive(io.RawIOBase):
    """Seekable range reader. Cache one contiguous block in RAM, never write images."""

    def __init__(self):
        self.http = requests.Session()
        self.http.mount(
            "https://",
            HTTPAdapter(
                max_retries=Retry(
                    total=4,
                    backoff_factor=1,
                    status_forcelist=[429, 500, 502, 503, 504],
                )
            ),
        )
        self.pos = self.start = 0
        self.block = b""

    def close(self):
        self.http.close()
        super().close()

    def seekable(self):
        return True

    def seek(self, offset, whence=0):
        self.pos = (0, self.pos, SIZE)[whence] + offset
        return self.pos

    def tell(self):
        return self.pos

    def read(self, n=-1):
        end = SIZE if n < 0 else min(self.pos + n, SIZE)
        if end <= self.pos:
            return b""
        if not self.start <= self.pos <= end <= self.start + len(self.block):
            stop = min(SIZE, max(end, self.pos + 4 * 1024**2))
            headers = {"Range": f"bytes={self.pos}-{stop - 1}", "If-Match": ETAG}
            with self.http.get(URL, headers=headers, stream=True, timeout=60) as r:
                if (
                    r.status_code != 206
                    or r.headers.get("Content-Range")
                    != f"bytes {self.pos}-{stop - 1}/{SIZE}"
                    or r.headers.get("ETag") != ETAG
                ):
                    raise IOError(
                        f"Unexpected DigiFace archive or range: {r.status_code}"
                    )
                self.block = r.content
                if len(self.block) != stop - self.pos:
                    raise IOError("Incomplete range")
                self.start = self.pos
        begin = self.pos - self.start
        self.pos = end
        return self.block[begin : end - self.start]


def prepare():
    rng = np.random.default_rng(SEED)
    groups = []
    inputs = []
    seen = set()
    rejected = 0
    digest = hashlib.sha256()
    with RemoteArchive() as stream, ZipFile(stream) as archive:
        subjects = {}
        for item in sorted(archive.infolist(), key=lambda z: z.header_offset):
            if item.filename.endswith(".png"):
                subject, view = item.filename.split("/")
                subjects.setdefault(subject, []).append(item)
        if len(subjects) != 2000:
            raise ValueError("Unexpected number of subjects")
        for subject, items in itertools.islice(subjects.items(), 80):
            if len(items) != 72:
                raise ValueError("Unexpected views")
            # Read in archive order to minimize seeks, then sample without replacement.
            views = [archive.read(item) for item in items]
            group = []
            for i in rng.permutation(72):
                raw = views[i]
                key = hashlib.sha256(raw).digest()
                if key in seen:
                    raise ValueError("Duplicate image")
                seen.add(key)
                try:
                    x = preprocess(decode(raw))
                except InvalidImage:
                    rejected += 1
                    continue
                digest.update(x.tobytes())
                group.append(len(inputs))
                inputs.append(x)
                if len(group) == 5:
                    break
            if len(group) != 5:
                raise ValueError(f"Too few valid views for {subject}")
            groups.append(group)
            if len(groups) % 10 == 0:
                print("subjects", len(groups), "rejected", rejected, flush=True)
    return (
        inputs,
        groups,
        dict(rejected_views=rejected, input_sha256=digest.hexdigest()),
    )


def pairs(groups):
    # A ring of adjacent identities. Each image occurs in four positive and four negative pairs.
    positive = [
        (a, b, 1) for group in groups for a, b in itertools.combinations(group, 2)
    ]
    negative = [
        (a, groups[(i + 1) % len(groups)][(j + shift) % 5], 0)
        for i, group in enumerate(groups)
        for j, a in enumerate(group)
        for shift in (0, 1)
    ]
    return positive + negative


def score(pairs, vectors):
    return np.array(
        [(label, cosine(vectors[a], vectors[b])) for a, b, label in pairs]
    ).T


def counts(y, s, t):
    return dict(
        false_accepts=int(((s >= t) & (y == 0)).sum()),
        false_rejects=int(((s < t) & (y == 1)).sum()),
    )


def benchmark():
    inputs, groups, info = prepare()
    calibration, validation, test = groups[:10], groups[10:30], groups[30:]
    work = Path("models/digiface")
    work.mkdir(parents=True, exist_ok=True)
    for m in MODELS:
        paths[m] = work / f"{m}.onnx"
    info.update(optimize([inputs[k] for g in calibration for k in g]))
    val_pairs = pairs(validation)
    test_pairs = pairs(test)
    repeats = 4
    warmup = 10
    info.update(
        source="DigiFace-1M · synthetic · non-commercial research",
        archive=URL,
        etag=ETAG,
        seed=SEED,
        experiment_id=str(uuid.uuid4()),
        split_identities=dict(calibration=10, validation=20, test=50),
        views_per_identity=5,
        validation_pairs=len(val_pairs),
        test_genuine=500,
        test_impostor=500,
        cpu=platform.processor(),
        logical_processors=os.cpu_count(),
        platform=platform.platform(),
        runtime=ort.__version__,
        provider="CPUExecutionProvider",
        threads=4,
        batch=1,
        warmup=warmup,
        repeats=repeats,
        checkpoint_sha256=hashlib.sha256(paths["pytorch"].read_bytes()).hexdigest(),
    )
    thresholds = {}
    for m in MODELS:
        vectors = {k: embed(m, inputs[k]) for g in validation for k in g}
        thresholds[m] = select_threshold(*score(val_pairs, vectors))
        print("validation", m, thresholds[m], flush=True)
    keys = [k for g in test for k in g]
    for m in MODELS:
        for k in keys[:warmup]:
            embed(m, inputs[k])
    rng = np.random.default_rng(SEED)
    timings = []
    outputs = {m: {} for m in MODELS}
    for rep in range(repeats):
        order = rng.permutation(len(keys))
        for m in MODELS[:: 1 if rep % 2 == 0 else -1]:
            for idx in order:
                k = keys[idx]
                x = inputs[k]
                start = time.perf_counter_ns()
                vector = embed(m, x)
                ms = (time.perf_counter_ns() - start) / 1e6
                if rep == 0:
                    outputs[m][k] = vector
                timings.append(dict(model=m, repeat=rep, index=int(idx), ms=ms))
            print("completed", rep, m, flush=True)
    rows = []
    for m in MODELS:
        y, s = score(test_pairs, outputs[m])
        times = [r["ms"] for r in timings if r["model"] == m]
        t = thresholds[m]
        fixed = thresholds["fp32"]
        row = dict(
            model=m,
            size_mb=paths[m].stat().st_size / 1e6,
            mean_ms=np.mean(times),
            median_ms=np.median(times),
            p95_ms=np.percentile(times, 95),
            pairs=len(y),
            **metrics(y, s, t),
            **counts(y, s, t),
        )
        row.update(
            {
                "fixed_" + k: v
                for k, v in (metrics(y, s, fixed) | counts(y, s, fixed)).items()
                if k not in ("eer", "roc_auc")
            }
        )
        rows.append(row)
        print(row, flush=True)
    out = Path("results")
    out.mkdir(exist_ok=True)
    pd.DataFrame(timings).to_csv(out / "latency.csv", index=False)
    pd.DataFrame(rows).to_csv(out / "benchmark.csv", index=False)
    (out / "benchmark.json").write_text(
        json.dumps(dict(config=info, models=rows), indent=2, allow_nan=False) + "\n",
        encoding="utf8",
    )


if __name__ == "__main__":
    benchmark()
