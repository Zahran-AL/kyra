import argparse
import hashlib
import json
import os
import platform
import time
import uuid
from pathlib import Path

import numpy as np
import onnxruntime as ort
import pandas as pd

from app.core.verification import decision, embed, paths
from experiments.evaluate import metrics, scores, select_threshold
from experiments.optimize import optimize
from experiments.prepare_dataset import prepare


def benchmark(manifest=None, persist=False):
    source, splits, inputs = prepare(manifest)
    print("Prepared", len(inputs), "views", flush=True)
    calibration = [inputs[k] for group in splits["calibration"] for k in group]
    info = optimize(calibration)
    seed = 42
    test = splits["test"]
    keys = [k for pair in test for k in pair]
    order = np.random.default_rng(seed).permutation(len(keys) * 5) % len(keys)
    run = str(uuid.uuid4())
    info.update(
        source=source,
        experiment_id=run,
        seed=seed,
        split_identities={k: len(v) for k, v in splits.items()},
        input_sha256=hashlib.sha256(
            b"".join(x.tobytes() for x in inputs.values())
        ).hexdigest(),
        cpu=platform.processor(),
        logical_processors=os.cpu_count(),
        platform=platform.platform(),
        runtime=ort.__version__,
        threads=4,
        batch=1,
        warmup=5,
        repeats=5,
        provider="CPUExecutionProvider",
    )
    rows = []
    records = []
    timings = []
    for model in ["fp32", "int8", "pytorch"]:
        vectors = {k: embed(model, x) for k, x in inputs.items()}
        t = select_threshold(*scores(splits["validation"], vectors))
        if model == "fp32":
            fixed = t
        y, s = scores(test, vectors)
        for _ in range(5):
            embed(model, inputs[keys[0]])
        times = []
        for idx in order:
            x = inputs[keys[idx]]
            start = time.perf_counter_ns()
            embed(model, x)
            ms = (time.perf_counter_ns() - start) / 1e6
            times.append(ms)
            timings.append(dict(model=model, index=int(idx), ms=ms))
        row = dict(
            model=model,
            size_mb=paths[model].stat().st_size / 1e6,
            mean_ms=np.mean(times),
            median_ms=np.median(times),
            p95_ms=np.percentile(times, 95),
            pairs=len(y),
            **metrics(y, s, t),
        )
        row.update(
            {
                "fixed_" + k: v
                for k, v in metrics(y, s, fixed).items()
                if k in ("threshold", "accuracy", "far", "frr")
            }
        )
        print(row, flush=True)
        rows.append(row)
        for i, (label, score) in enumerate(zip(y, s)):
            a = test[i // len(test)][0]
            b = test[i % len(test)][1]
            start = time.perf_counter_ns()
            embed(model, inputs[a])
            embed(model, inputs[b])
            elapsed = (time.perf_counter_ns() - start) / 1e6
            records.append(
                dict(
                    experiment_id=run,
                    pair_id=str(i),
                    model_type=model,
                    similarity_score=float(score),
                    threshold=t,
                    decision=decision(score, t),
                    ground_truth=int(label),
                    is_correct=int((score >= t) == label),
                    inference_latency_ms=elapsed,
                )
            )
    folder = Path("results")
    folder.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(folder / "benchmark.csv", index=False)
    pd.DataFrame(timings).to_csv(folder / "latency.csv", index=False)
    (folder / "benchmark.json").write_text(
        json.dumps(dict(config=info, models=rows), indent=2)
    )
    if persist:
        from app.database.connection import Session
        from app.database.models import Record

        with Session.begin() as db:
            db.add_all(Record(**record) for record in records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest")
    parser.add_argument("--persist", action="store_true")
    benchmark(**vars(parser.parse_args()))
