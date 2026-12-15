"""Offline checks for the portable Power BI project. No Desktop or private data required."""

import csv
import itertools
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "analytics/powerbi"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def project():
    report = ROOT / read(ROOT / "VerifiKYC.pbip")["artifacts"][0]["report"]["path"]
    model = (
        report / read(report / "definition.pbir")["datasetReference"]["byPath"]["path"]
    )
    assert (model / "definition.pbism").is_file()
    return report / "definition", read(model / "model.bim")["model"]["tables"]


def snapshot(table):
    lines = table["partitions"][0]["source"]["expression"]
    start = next(i for i, line in enumerate(lines) if "Snapshot = #table(" in line)
    end = next(i for i, line in enumerate(lines) if line.strip() == "}),")

    def parse(row):
        return json.loads(row.strip().rstrip(",").replace("{", "[").replace("}", "]"))

    names = parse(lines[start].split("#table(")[1].rsplit(", {", 1)[0])
    return [
        dict(zip(names, parse(line), strict=True)) for line in lines[start + 1 : end]
    ]


def test_snapshot():
    _, tables = project()
    data = {t["name"]: snapshot(t) for t in tables}
    history = data["History"]
    assert sum(row["row_count"] for row in history) == 50
    assert (
        sum(row["row_count"] for row in history if row["decision"] == "VERIFIED") == 14
    )
    for column in ("labeled", "correct"):
        assert sum(row[column] for row in history) == 48
    with (ROOT / "Evaluation.csv").open(encoding="utf8") as f:
        expected = {r["model"]: r for r in csv.DictReader(f)}
    assert {r["model"] for r in data["Evaluation"]} == set(expected) == {"fp32", "int8"}
    for row in data["Evaluation"]:
        for field, value in row.items():
            if field != "model":
                assert float(expected[row["model"]][field]) == value


def test_report_bindings_and_positions():
    report, tables = project()
    fields = {
        (t["name"], kind, item["name"])
        for t in tables
        for kind in ("Column", "Measure")
        for item in t[kind.lower() + "s"]
    }
    pages = report / "pages"
    order = read(pages / "pages.json")["pageOrder"]
    assert [read(pages / p / "page.json")["displayName"] for p in order] == [
        "Verification Overview",
        "Model Performance",
    ]
    for page, entity in zip(order, ["History", "Evaluation"], strict=True):
        props = read(pages / page / "page.json")
        rects = []
        for path in (pages / page / "visuals").glob("*/visual.json"):
            spec = read(path)
            assert spec["name"] == path.parent.name
            pos = spec["position"]
            x, y = pos["x"], pos["y"]
            right, bottom = x + pos["width"], y + pos["height"]
            assert (
                0 <= x < right <= props["width"] and 0 <= y < bottom <= props["height"]
            )
            rects.append((x, y, right, bottom))
            query = spec["visual"].get("query")
            if query is None:
                assert spec["visual"]["visualType"] == "textbox"
                continue
            for role in query["queryState"].values():
                for projection in role["projections"]:
                    [(kind, ref)] = projection["field"].items()
                    assert ref["Expression"]["SourceRef"]["Entity"] == entity
                    assert (entity, kind, ref["Property"]) in fields
        assert len(rects) >= 10
        for (x, y, r, b), (u, v, w, h) in itertools.combinations(rects, 2):
            assert r <= u or w <= x or b <= v or h <= y
