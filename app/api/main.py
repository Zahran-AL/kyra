from threading import Lock

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.formparsers import MultiPartParser

from analytics.export_excel import benchmark, tables, workbook
from app.api.schemas import (
    Benchmark,
    Catalog,
    Decision,
    History,
    Model,
    Summary,
    Verification,
)
from app.config import settings
from app.core.face import LIMIT, InvalidImage
from app.core.verification import paths, verify
from app.database import repository
from app.database.connection import engine

app = FastAPI(
    title="VerifiKYC",
    description="Local research only. Submit authorized portraits only. Cosine is not an identity probability.",
)
lock = Lock()
MAX_BODY = 2 * LIMIT + 65536
MultiPartParser.spool_max_size = MAX_BODY + 1


@app.middleware("http")
async def bound(request: Request, call_next):
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if (
            not size.isdecimal()
            or len(size) > 9
            or int(size) > MAX_BODY
            or "transfer-encoding" in request.headers
        ):
            return JSONResponse(
                {"detail": "Provide a bounded request up to 10 MiB plus form headers."},
                413,
            )
        if (
            not request.headers.get("content-type", "")
            .lower()
            .startswith("multipart/form-data")
        ):
            return JSONResponse({"detail": "Use multipart/form-data."}, 415)
    return await call_next(request)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse(
        {"detail": "Check the required fields, filters and model selection."}, 422
    )


@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    return JSONResponse(
        {"detail": "Database unavailable. Check PostgreSQL and migrations."}, 503
    )


@app.get("/health")
def health() -> dict[str, str]:
    with engine.connect() as conn:
        conn.execute(text("select 1 from verification_logs limit 1"))
    return {"status": "ok"}


@app.get("/models")
def models() -> Catalog:
    return Catalog(
        available=[m for m in ("fp32", "int8", "pytorch") if paths[m].is_file()],
        threshold=settings.threshold,
    )


@app.post("/verify", response_model=Verification)
def compare(
    reference: bytes = File(), comparison: bytes = File(), model: Model = Form()
):
    if model not in models().available:
        raise HTTPException(503, "Model unavailable.")
    if max(len(reference), len(comparison)) > LIMIT:
        raise HTTPException(413, "Maximum 5 MiB per image.")
    try:
        with lock:
            values = verify(reference, comparison, model, settings.threshold)
    except InvalidImage as e:
        raise HTTPException(422, str(e)) from e
    except Exception as e:
        raise HTTPException(503, "Inference failed. Check the model files.") from e
    return repository.save(values)


@app.get("/history", response_model=History)
def history(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    model: Model | None = None,
    decision: Decision | None = None,
):
    return repository.history(page, size, model, decision)


@app.get("/analytics/summary", response_model=Summary)
def summary():
    return repository.summary()


@app.get("/analytics/benchmark", response_model=Benchmark)
def results():
    return benchmark()


@app.get("/export/excel")
def excel():
    return Response(
        workbook(tables()),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": "attachment; filename=verification_analytics.xlsx",
            "Cache-Control": "no-store",
        },
    )
