# syntax=docker/dockerfile:1
FROM python:3.11-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /srv/kyra
COPY requirements*.txt ./
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m pip install --only-binary=:all: --dry-run -r requirements.docker.txt && \
    python -m pip install --only-binary=:all: -r requirements.docker.txt && \
    python -m pip check && \
    python -c "import cv2, torch, torchvision, facenet_pytorch, onnxruntime, psycopg; assert torch.version.cuda is None"
COPY alembic.ini ./
COPY alembic/ alembic/
COPY app/ app/
COPY analytics/__init__.py analytics/export_excel.py analytics/
COPY results/benchmark.json results/benchmark.json
USER 10001:10001
EXPOSE 8000
CMD ["sh", "-ec", "alembic upgrade head && exec python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --no-access-log --root-path /api"]
