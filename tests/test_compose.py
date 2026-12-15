"""Opt-in live smoke test. Writes two comparison rows per installed encoder."""

import os
from io import BytesIO

import pytest
import requests
from openpyxl import load_workbook

from experiments.prepare_dataset import tiles


@pytest.mark.skipif(
    not os.getenv("KYRA_URL") or not os.getenv("SYNTHETIC_SHEET"),
    reason="Requires an isolated Compose stack and authorized synthetic sheet",
)
def test_compose():
    origin = os.environ["KYRA_URL"].rstrip("/")
    api = origin + "/api"
    session = requests.Session()
    session.trust_env = False

    def get(path):
        response = session.get(api + path, timeout=30)
        response.raise_for_status()
        return response

    assert get("/health").json()["status"] == "ok"
    assert "/api/openapi.json" in get("/docs").text
    spec = get("/openapi.json").json()
    assert spec["info"]["title"] == "Kyra"
    assert {"url": "/api"} in spec["servers"]
    for path in ("/", "/history", "/benchmark"):
        assert "<title>Kyra" in session.get(origin + path, timeout=10).text
    report = get("/analytics/benchmark").json()
    assert {row["model"]: row["pairs"] for row in report["models"]} == {
        "fp32": 1000,
        "int8": 1000,
    }
    models = get("/models").json()["available"]
    assert models, "Mount at least one encoder under models/"
    before = get("/analytics/summary").json()
    reference, genuine, impostor, *_ = tiles()

    def compare(model, data):
        return session.post(
            api + "/verify",
            files={"reference": ("a.png", reference), "comparison": ("b.png", data)},
            data={"model": model},
            timeout=120,
        )

    assert compare(models[0], b"invalid").status_code == 422
    assert compare(models[0], bytes(11 * 1024 * 1024)).status_code == 413
    ids = set()
    for model in models:
        scores = []
        for image in (genuine, impostor):
            response = compare(model, image)
            assert response.status_code == 200, response.text
            row = response.json()
            assert row["model"] == model
            scores.append(row["similarity_score"])
            assert (row["decision"] == "VERIFIED") == (scores[-1] >= row["threshold"])
            ids.add(row["verification_id"])
            history = get(
                f"/history?model={model}&decision={row['decision']}&size=1"
            ).json()
            assert history["items"][0] == row
        assert scores[0] > scores[1]
    after = get("/analytics/summary").json()
    assert after["attempts"] == before["attempts"] + len(ids)
    assert len(ids) == 2 * len(models)
    assert after["labeled"] == before["labeled"]
    book = load_workbook(BytesIO(get("/export/excel").content), read_only=True)
    assert ids <= {row[0] for row in book["Verifications"].values}
    assert book["Evaluation"].max_row == 3
    assert all(row[5] == 1000 for row in list(book["Evaluation"].values)[1:])
