"""Check the saved DigiFace exports against the report, timings and README."""

import json
from math import isclose
from pathlib import Path

import pandas as pd

FIELDS = {
    "size_mb": ".2f",
    "mean_ms": ".2f",
    "median_ms": ".2f",
    "p95_ms": ".2f",
    "threshold": ".6f",
    "accuracy": ".1%",
    "far": ".1%",
    "frr": ".1%",
    "roc_auc": ".4f",
    "eer": ".1%",
}


def verify(root=Path(".")):
    folder = root / "results"
    report = json.loads((folder / "benchmark.json").read_text(encoding="utf8"))
    config = report["config"]
    expected = pd.DataFrame(report["models"]).set_index("model").sort_index()
    pd.testing.assert_frame_equal(
        expected, pd.read_csv(folder / "benchmark.csv").set_index("model").sort_index()
    )
    for field in ("experiment_id", "test_genuine", "test_impostor", "rejected_views"):
        expected[field] = config[field]
    book = pd.read_excel(folder / "verification_analytics.xlsx", sheet_name=None)
    csv = pd.read_csv(folder / "private/Evaluation.csv")
    readme = (root / "README.md").read_text(encoding="utf8")
    timings = pd.read_csv(folder / "latency.csv")
    for name, table in [
        ("Excel", book["Evaluation"]),
        ("Power BI", csv),
        ("Power BI snapshot", pd.read_csv(root / "analytics/powerbi/Evaluation.csv")),
    ]:
        rows = table.set_index("model", verify_integrity=True).sort_index()
        pd.testing.assert_frame_equal(rows, expected, rtol=1e-12, atol=1e-12)
        for model, label in [("fp32", "FP32"), ("int8", "Mixed INT8")]:
            row = rows.loc[model]
            displayed = [format(row[key], fmt) for key, fmt in FIELDS.items()]
            if "| " + " | ".join([label, *displayed]) + " |" not in readme.splitlines():
                raise ValueError(f"{name} {model} differs from README table")
            if row.pairs != 1000 or row.test_genuine != 500 or row.test_impostor != 500:
                raise ValueError(f"{name} unexpected class counts")
            for prefix in ("", "fixed_"):
                fa, fr = row[prefix + "false_accepts"], row[prefix + "false_rejects"]
                for field, value in {
                    "far": fa / row.test_impostor,
                    "frr": fr / row.test_genuine,
                    "accuracy": 1 - (fa + fr) / row.pairs,
                }.items():
                    if not isclose(row[prefix + field], value):
                        raise ValueError(
                            f"{name} {model} {prefix}{field} inconsistent with counts"
                        )
            ms = timings.loc[timings.model == model, "ms"]
            if len(ms) != 1000 or not (ms > 0).all():
                raise ValueError("Expected 1,000 positive measurements per model")
            for field, value in zip(
                ("mean_ms", "median_ms", "p95_ms"),
                (ms.mean(), ms.median(), ms.quantile(0.95)),
            ):
                if not isclose(row[field], value):
                    raise ValueError(
                        f"{name} {model} {field} inconsistent with timings"
                    )
        fp, quant = rows.loc["fp32"], rows.loc["int8"]
        for claim in [
            f"{1 - quant.size_mb / fp.size_mb:.1%}",
            f"{quant.mean_ms / fp.mean_ms - 1:.1%}",
            f"At the shared FP32 cutoff, INT8 accuracy was {quant.fixed_accuracy:.1%}",
            f"Both models got {int(round(fp.pairs * fp.accuracy))} pairs right",
            f"Mixed INT8 recorded {quant.false_accepts} false accepts and {quant.false_rejects} false rejects, compared with {fp.false_accepts} and {fp.false_rejects}",
        ]:
            if claim not in readme:
                raise ValueError(f"README differs from {name}: {claim}")
        print(
            f"{name} matches the README, source metrics, error counts and timing samples."
        )


if __name__ == "__main__":
    verify()
