import os
from io import BytesIO
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy.orm import sessionmaker

from app.api import main
from app.database import repository
from app.database.connection import engine


@pytest.fixture
def client(monkeypatch):
    # Join all repository commits to an outer transaction and roll it back.
    with engine.connect() as conn:
        txn = conn.begin()
        monkeypatch.setattr(
            repository,
            "Session",
            sessionmaker(
                conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
            ),
        )
        try:
            with TestClient(main.app) as client:
                yield client
        finally:
            txn.rollback()


def submit(client, a, b, model="pytorch"):
    return client.post(
        "/verify",
        files={"reference": ("a.png", a), "comparison": ("b.png", b)},
        data={"model": model},
    )


def test_routes(client):
    for path in [
        "/health",
        "/docs",
        "/models",
        "/analytics/summary",
        "/analytics/benchmark",
        "/openapi.json",
    ]:
        assert client.get(path).status_code == 200
    assert client.get("/history?page=0").status_code == 422
    assert submit(client, b"x", b"x", "bad").status_code == 422
    with patch.object(main.paths["pytorch"].__class__, "is_file", return_value=True):
        assert submit(client, b"x", b"x").status_code == 422
        assert submit(client, bytes(main.LIMIT + 1), b"x").status_code == 413


def test_persistence(client, monkeypatch):
    monkeypatch.setattr(
        main, "models", lambda: main.Catalog(available=["pytorch"], threshold=0.7)
    )
    before = client.get("/analytics/summary").json()
    with patch.object(
        main,
        "verify",
        return_value=dict(
            model_type="pytorch",
            decision="REJECTED",
            threshold=0.7,
            similarity_score=0.3,
            inference_latency_ms=10,
        ),
    ):
        response = submit(client, b"a", b"b")
    assert response.status_code == 200, response.text
    history = client.get("/history?decision=REJECTED&model=pytorch&size=1").json()
    assert history["items"] == [response.json()]
    after = client.get("/analytics/summary").json()
    assert (
        after["attempts"] == before["attempts"] + 1
        and after["labeled"] == before["labeled"]
    )


def test_excel(client):
    wb = load_workbook(BytesIO(client.get("/export/excel").content))
    assert wb.sheetnames == [
        "Verifications",
        "ModelSummary",
        "PairLatency",
        "Evaluation",
    ]
    assert wb["Verifications"]["A1"].value == "id"


@pytest.mark.skipif(
    not os.getenv("SYNTHETIC_SHEET"), reason="External synthetic input required"
)
def test_real_api(client):
    from experiments.prepare_dataset import tiles

    a, b, c, *_ = tiles()
    for model in client.get("/models").json()["available"]:
        res = submit(client, a, b, model)
        assert res.status_code == 200, res.text
        assert (
            res.json()["similarity_score"]
            > submit(client, a, c, model).json()["similarity_score"]
        )
