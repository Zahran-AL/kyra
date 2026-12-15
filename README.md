# VerifiKYC

A local facial verification research workspace for comparing the storage, latency and verification errors of FaceNet encoders. A smaller model can still be slower. In a synthetic pilot on a Ryzen 7 5700U, static quantization reduced the ONNX file by **74.0%** and increased mean inference time by **9.3%**.

![Verification workspace](docs/workspace.png)

Use only authorized or synthetic portraits. A similarity score cannot establish legal identity. This prototype has no liveness checks, authentication or production hardening.

## System

```mermaid
flowchart LR
    UI[React + Vite] -->|REST| API[FastAPI]
    API --> CV[Pillow, MTCNN and OpenCV]
    CV --> ML[FaceNet on PyTorch or ONNX Runtime]
    ML --> Score[Cosine and threshold]
    Score --> DB[(PostgreSQL)]
    Lab[Offline experiments] --> DB
    Lab --> Reports[CSV and JSON]
    Reports --> API
    DB --> Excel[Pandas and Excel]
    Excel --> BI[Power BI import]
```

The React Router client uses TypeScript, Tailwind CSS and Recharts. The Python 3.11 modular monolith uses Pydantic, SQLAlchemy, psycopg and Alembic. NumPy and scikit-learn support evaluation. See the [PRD](docs/PRD.md), [architecture](docs/ARCHITECTURE.md), [implementation plan](docs/IMPLEMENTATION_PLAN.md) and [phase evidence](TASKS.md).

## Run locally

Verified on Windows x64 with PowerShell, uv, Node 22.19, npm 10 and Docker Desktop using Linux containers. Start in the repository root. Use an empty PostgreSQL volume on first setup. Keep the generated .env private. The setup script refuses to overwrite an existing file.

```powershell
uv venv --python 3.11
.\.venv\Scripts\Activate.ps1
uv pip install --dry-run -r requirements.txt
uv pip install -r requirements.txt
uv pip check
python scripts/setup_env.py
docker compose up -d --wait
alembic upgrade head
alembic check
npm.cmd --prefix frontend ci
```

The root [.env.example](.env.example) lists all settings. POSTGRES_PASSWORD and DATABASE_URL must agree. Compose binds PostgreSQL to 127.0.0.1 port 55432. Changing the file does not rotate an initialized database password. FRONTEND_ORIGIN allows http://localhost:5173. VITE_API_URL defaults to http://127.0.0.1:8000. Only VITE_ variables belong in browser code. THRESHOLD defaults to 0.70 for interactive demonstrations. The experiment estimates its own thresholds from validation data.

### Weights

Review the [facenet-pytorch project](https://github.com/timesler/facenet-pytorch) and the terms for the intended use before downloading the published VGGFace2 research checkpoint. MTCNN weights ship with the package. Use the exact checkpoint below. The loader checks its SHA-256 and uses weights-only deserialization. Local weights and derived models are excluded from version control.

```powershell
New-Item -ItemType Directory -Force models
curl.exe -fL https://github.com/timesler/facenet-pytorch/releases/download/v2.2.9/20180402-114759-vggface2.pt -o models/facenet.pt
python -c "from app.core.verification import encoder; print(encoder('pytorch').training)"
```

The last command should print False. PyTorch can serve comparisons immediately. Generate the two ONNX variants using the experiment below before starting the API if you want all three models.

### Start the services

```powershell
python -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In a second terminal at the repository root, run `npm.cmd --prefix frontend run dev`. Open [Verification](http://localhost:5173), [Benchmark](http://localhost:5173/benchmark), [History](http://localhost:5173/history) or [Swagger](http://127.0.0.1:8000/docs). Stop terminal processes with Ctrl+C and use `docker compose stop` to retain metadata.

### API

| Method and path | Behavior |
|---|---|
| GET /health | Checks connectivity and the migrated table |
| GET /models | Installed model files and interactive threshold |
| POST /verify | Multipart files reference and comparison plus model equal to pytorch, fp32 or int8 |
| GET /history | Newest first. Optional model, decision, page from 1 and size from 1 to 100 |
| GET /analytics/summary | Completed attempts, labeled count, acceptance rate, labeled accuracy and mean pair latency |
| GET /analytics/benchmark | Latest offline report, independent of database history |
| GET /export/excel | Workbook of all rows, independent of history filters |

```powershell
curl.exe -F "reference=@data/a.jpg" -F "comparison=@data/b.jpg" -F "model=pytorch" http://127.0.0.1:8000/verify
```

Use a known-length multipart request with one face per still JPEG/PNG, at most 5 MiB each, at least 40 pixels per side and at most 12 MP. Invalid content or face count returns 422, unsupported request media 415, size violations 413 and unavailable services 503. The response includes a UUID, UTC timestamp, model, cosine in [−1,1], threshold, decision and paired inference time. VERIFIED means cosine ≥ threshold. No identity probability is calculated.

## Reproduce the experiment

Use the [experiment protocol and manifest](docs/EXPERIMENTS.md) with authorized local inputs. Alternatively point SYNTHETIC_SHEET to an external square PNG with the documented 4×4 arrangement. The research code reads it in memory. The source sheet is intentionally excluded, so a different sheet will not reproduce identical scores.

```powershell
$env:SYNTHETIC_SHEET = 'C:\path\to\authorized-synthetic-sheet.png'
python -m experiments.benchmark --persist
python -m analytics.export_excel
```

The first command after setting the environment variable exports ONNX, checks numerical parity, calibrates mixed INT8, evaluates both ONNX graphs and PyTorch, and inserts test metadata. Without --persist it only writes model and report files. The second generates results/verification_analytics.xlsx and four CSVs in results/private. Import them using the [Power BI field dictionary, DAX and two-page layout](analytics/powerbi/README.md). Power BI Desktop was unavailable. No PBIX is included.

### Recorded synthetic pilot

| Variant | MB | Mean ms | Median ms | P95 ms | Cutoff | Correct | FAR | FRR | AUC | EER |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ONNX FP32 | 93.96 | 43.68 | 42.50 | 52.91 | 0.5374 | 16/16 | 0/12 | 0/4 | 1.00 | 0% |
| ONNX mixed INT8 | 24.43 | 47.73 | 48.52 | 53.45 | 0.5209 | 16/16 | 0/12 | 0/4 | 1.00 | 0% |
| PyTorch FP32 | 111.90 | 143.35 | 140.70 | 176.14 | 0.5374 | 16/16 | 0/12 | 0/4 | 1.00 | 0% |

These are batch-one encoder times, with five warm-ups and 40 measurements per variant. The PyTorch checkpoint includes a classifier. ONNX Runtime used signed static QDQ quantization for convolution and matrix products. Kernel precision was not profiled. [JSON](results/benchmark.json) · [CSV](results/benchmark.csv) · [Timings](results/latency.csv) · [Dashboard screenshot](docs/benchmark.png)

The test used only four intended synthetic identities and 16 dependent pairs. The detector was adjusted after inspecting one ambiguous tile. These results show that the pipeline runs. They cannot estimate customer accuracy, demographic fairness or the safety of an operating threshold. Acceptance counts all successful requests with a VERIFIED decision, whereas accuracy counts correct predictions among labeled comparisons only.

## Verify the installation

```powershell
python -m pytest -q
ruff check app tests analytics scripts experiments alembic
npm.cmd --prefix frontend run build
Set-Location frontend
node smoke.mjs
```

Use migrated local PostgreSQL. The API tests use rollback for test inserts. Real inference tests require the checkpoint and SYNTHETIC_SHEET. Without the sheet, three tests skip. The browser smoke test requires Chrome, both servers, the activated Python environment, the sheet, and the seeded pilot with at least 11 rejected INT8 rows. It writes a real unlabeled comparison to history, checks Excel download and charts and updates portrait-free screenshots. Run `python -m analytics.export_excel` from the root again to refresh local exports.

## Privacy and limitations

Use a trusted local machine. Model files, .env, private reports and image inputs must remain outside Git. The application bounds requests and keeps multipart files in memory. It stores scalar metadata only, including scores and times. Treat those records and exports as sensitive. The local history and export routes have no authentication. Do not expose the servers publicly. No OCR, customer ID processing, anti-spoofing or fraud adjudication is included. The dependency lock targets the tested Windows CPU environment and an older FaceNet stack. Revalidate dependencies before changing platforms.

Further work includes an independently authorized 500–1,000-pair evaluation, more varied calibration inputs, error analysis across capture conditions, repeated hardware trials and operator profiling.

## Portfolio summary

Built a React and FastAPI facial verification prototype with PostgreSQL experiment tracking, Excel reporting and Power BI import datasets. Exported FaceNet to ONNX and measured a 74% file-size reduction with a 9% increase in mean CPU latency in a synthetic pilot.
