import json
from io import BytesIO
from pathlib import Path

import pandas as pd
from sqlalchemy import select

from app.database.connection import engine
from app.database.models import Record

folder = Path("results")


def benchmark():
    path = folder / "benchmark.json"
    return (
        json.loads(path.read_text()) if path.exists() else {"config": {}, "models": []}
    )


def tables():
    with engine.connect() as conn:
        df = pd.read_sql(select(Record).order_by(Record.timestamp, Record.id), conn)
    df["timestamp"] = pd.to_datetime(df.timestamp, utc=True).dt.tz_localize(None)
    df["accepted"] = (df.decision == "VERIFIED").astype(int)
    df["is_correct"] = df.is_correct.astype("Int64")
    group = df.groupby("model_type")
    summary = group.agg(
        attempts=("id", "size"),
        acceptance_rate=("accepted", "mean"),
        labeled=("is_correct", "count"),
        accuracy=("is_correct", "mean"),
    ).reset_index()
    latency = group.inference_latency_ms.agg(
        mean_ms="mean", median_ms="median", p95_ms=lambda x: x.quantile(0.95)
    ).reset_index()
    report = benchmark()
    metrics = (
        pd.DataFrame(report["models"])
        if report["models"]
        else pd.DataFrame(
            columns=[
                "model",
                "size_mb",
                "mean_ms",
                "median_ms",
                "p95_ms",
                "accuracy",
                "far",
                "frr",
                "roc_auc",
                "eer",
            ]
        )
    )
    for field in ("experiment_id", "test_genuine", "test_impostor", "rejected_views"):
        metrics[field] = report["config"].get(field)
    return {
        "Verifications": df,
        "ModelSummary": summary,
        "PairLatency": latency,
        "Evaluation": metrics,
    }


def workbook(frames):
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        writer.book.calculation.calcMode = "autoNoTable"
        writer.book.calculation.iterate = True
        writer.book.calculation.iterateCount = 100
        writer.book.calculation.iterateDelta = 0.001
        for name, df in frames.items():
            panes = (1, 1) if name == "Evaluation" else (1, 0)
            df.to_excel(writer, sheet_name=name, index=False, freeze_panes=panes)
            sheet = writer.sheets[name]
            sheet.auto_filter.ref = sheet.dimensions
            if name == "Evaluation":
                writer.book.active = sheet
            for col in sheet.columns:
                sheet.column_dimensions[col[0].column_letter].width = min(
                    42, max(len(str(c.value)) for c in col) + 4
                )
                if name == "Evaluation":
                    key = col[0].value.removeprefix("fixed_")
                    fmt = {
                        "threshold": "0.000000",
                        "roc_auc": "0.0000",
                        "size_mb": "0.00",
                        "mean_ms": "0.00",
                        "median_ms": "0.00",
                        "p95_ms": "0.00",
                    }.get(key, "#,##0")
                    if key in {"accuracy", "far", "frr", "eer"}:
                        fmt = "0.0%"
                    for cell in col[1:]:
                        if cell.data_type == "n":
                            cell.number_format = fmt
    return buffer.getvalue()


if __name__ == "__main__":
    out = folder / "private"
    out.mkdir(parents=True, exist_ok=True)
    frames = tables()
    for name, df in frames.items():
        df.to_csv(out / f"{name}.csv", index=False)
    (folder / "verification_analytics.xlsx").write_bytes(workbook(frames))
