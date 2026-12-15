# Kyra

A local facial verification research workspace for comparing the storage, latency and verification errors of FaceNet encoders. On 1,000 labeled DigiFace-1M pairs, mixed INT8 reduced the ONNX file size by **74.0%** and increased mean latency by **79.4%** on a Ryzen 7 5700U. Both models achieved **89.8% accuracy** at independently selected thresholds.

![Verification workspace](docs/workspace.png)

Use only authorized or synthetic portraits. A similarity score cannot establish legal identity. This prototype has no liveness checks, authentication or production hardening.

## Frontend design review

The three previews replace the shield and workspace banner with a Kyra wordmark. The same header carries navigation, API health and the documentation link across all three pages. On phones the navigation moves below the wordmark.

![Kyra headers from top to bottom in Cassette, Flat and Craft](docs/designs/headers.png)

| Direction | Verification | Benchmark | History |
|---|---|---|---|
| Cassette Futurism · tactile keys and a status display | [Open](http://127.0.0.1:8080/?design=cassette) · [Screenshot](docs/designs/cassette-workspace.png) | [Open](http://127.0.0.1:8080/benchmark?design=cassette) · [Screenshot](docs/designs/cassette-benchmark.png) | [Open](http://127.0.0.1:8080/history?design=cassette) |
| Flat Design · blue type and an active underline | [Open](http://127.0.0.1:8080/?design=flat) · [Screenshot](docs/designs/flat-workspace.png) | [Open](http://127.0.0.1:8080/benchmark?design=flat) · [Screenshot](docs/designs/flat-benchmark.png) | [Open](http://127.0.0.1:8080/history?design=flat) |
| Criatividade Artesanal e Pessoal · handwriting and marker strokes | [Open](http://127.0.0.1:8080/?design=craft) · [Screenshot](docs/designs/craft-workspace.png) | [Open](http://127.0.0.1:8080/benchmark?design=craft) · [Screenshot](docs/designs/craft-benchmark.png) | [Open](http://127.0.0.1:8080/history?design=craft) |

Start Compose as described below to use the links. Adjust port 8080 if you changed it. Navigation preserves the design query. Remove it to return to the original layout. The previews use the same API and database, so submitting a comparison creates a real history entry. Fonts are bundled locally.

**Review plan.** Compare how quickly you can find the active page and read API status. Try the two uploads on mobile, compare FP32 and INT8 figures, then filter the history table. After choosing a direction, promote that header and page styling to the default, remove unused preview assets and rerun the browser checks.

For a repeatable browser check, set `KYRA_DESIGN` to `cassette`, `flat` or `craft` when running `node smoke.mjs` from `frontend` with the test stack and synthetic sheet. This saves the empty verification page and benchmark charts under `docs/designs/`. History remains a live preview to keep individual records out of the screenshots.

## System

```mermaid
flowchart LR
    UI[React build served by Nginx] -->|/api| API[FastAPI]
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

## Run Kyra with Docker Compose

Use Docker Desktop with Linux containers on x86-64 and Compose v2 or later. Run the following from the repository root in PowerShell. Host Python and Node are optional for running the app. The first build downloads the locked CPU inference dependencies.

1. Generate local credentials once. Keep your existing `.env` and password if you already have a database.

```powershell
if (!(Test-Path .env)) {
    docker run --rm --mount "type=bind,source=$PWD,target=/work" -w /work python:3.11-slim-bookworm python scripts/setup_env.py
}
```

2. Review the [checkpoint terms](#weights) and use only authorized weights. Skip the download if the checkpoint is present.

```powershell
New-Item -ItemType Directory -Force models | Out-Null
if (!(Test-Path models/facenet.pt)) {
    curl.exe -fL https://github.com/timesler/facenet-pytorch/releases/download/v2.2.9/20180402-114759-vggface2.pt -o models/facenet.pt
}
if ((Get-FileHash models/facenet.pt).Hash -ne '281CEBCA8662831ADB987A874BDCB36E73F5B1C6DC5EE5878F305E985625D99B') {
    throw 'Unexpected FaceNet checkpoint'
}
```

3. Start the three services and verify readiness.

```powershell
docker compose config --quiet
docker compose up -d --build --wait --wait-timeout 180
docker compose ps
Invoke-RestMethod http://127.0.0.1:8080/api/health
Invoke-RestMethod http://127.0.0.1:8080/api/models
```

Open [Kyra](http://localhost:8080), [Benchmark](http://localhost:8080/benchmark), [History and Excel](http://localhost:8080/history) or [Swagger](http://localhost:8080/api/docs). Browser requests go to the same origin under `/api`. Prepend that prefix to the API paths listed below. The host development commands are unnecessary for Compose.

| Service | Runtime and storage |
|---|---|
| frontend | Node 22 builds the Vite client. Nginx serves its static files, handles React Router deep links and forwards API calls. Host port `KYRA_HTTP_PORT` defaults to 8080 on loopback. |
| backend | Python 3.11, CPU PyTorch and ONNX Runtime. After PostgreSQL is healthy, Alembic upgrades to head before Uvicorn starts. Port 8000 stays inside Compose. The API reads `models/` and `results/benchmark.json` from read-only mounts. |
| db | PostgreSQL 16 on the Compose network at `db:5432`. Named volume `kyra_pgdata` persists metadata. Loopback port `KYRA_DB_PORT` defaults to 55432 for host tools. |

Use the generated hexadecimal password. Compose uses POSTGRES_PASSWORD to connect internally. The root DATABASE_URL and VITE_API_URL are for host development only. If changing the published database port, also adjust the host DATABASE_URL. THRESHOLD applies to both modes. Changing POSTGRES_PASSWORD does not rotate an existing volume's credentials.

The checkpoint enables PyTorch. Optional `models/fp32.onnx` and `models/int8.onnx` enable the other encoders. The benchmark dashboard reads the saved report independently. The image excludes model files, private exports, development tools and the offline experiment runner. Run research scripts in the host environment. Restart the backend after updating weights. Use `docker compose logs --tail 60 backend` to troubleshoot startup, `docker compose stop` to pause and `docker compose down` to remove containers while retaining the database. Avoid `down -v` on a database you intend to keep.

## Run locally without application containers

Verified on Windows x64 with PowerShell, uv, Node 22.19, npm 10 and Docker Desktop using Linux containers. Start in the repository root. Use an empty PostgreSQL volume on first setup. Keep the generated .env private. The setup script refuses to overwrite an existing file.

```powershell
uv venv --python 3.11
.\.venv\Scripts\Activate.ps1
uv pip install --dry-run -r requirements.txt
uv pip install -r requirements.txt
uv pip check
python scripts/setup_env.py
docker compose up -d --wait db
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

The last command should print False. PyTorch can serve comparisons immediately. Generate the two ONNX variants using the optional local manifest workflow below before starting the API if you want all three models.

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

## Reproduce the DigiFace-1M benchmark

[Microsoft’s DigiFace-1M](https://github.com/microsoft/DigiFace1M) supplies labeled synthetic identities. The [R-UDA license](https://github.com/microsoft/DigiFace1M/blob/main/LICENSE) limits the data to non-commercial computational research and prohibits commercial use of the results. Review the terms before running.

After installing the checkpoint, run `python -m experiments.digiface` from the root. The script streams archive ranges into memory, exports FP32, checks PyTorch parity, calibrates mixed INT8 and evaluates both encoders. It writes research graphs to ignored `models/digiface/` and replaces the benchmark reports. The live API models, default cutoff and PostgreSQL history stay unchanged.

### Measured results on 1,000 held-out pairs

The study used 10 synthetic identities for calibration, 20 for threshold validation and 50 for testing. Each model scored the same 500 genuine and 500 impostor pairs. Latencies cover 1,000 single-image encoder calls per model on ONNX Runtime CPU with four threads.

| ONNX model | Size (MB) | Mean (ms) | Median (ms) | P95 (ms) | Cutoff | Accuracy | FAR | FRR | ROC-AUC | EER |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| FP32 | 93.96 | 18.10 | 17.36 | 23.23 | 0.406007 | 89.8% | 4.4% | 16.0% | 0.9572 | 10.0% |
| Mixed INT8 | 24.43 | 32.46 | 31.55 | 38.57 | 0.383416 | 89.8% | 6.2% | 14.2% | 0.9531 | 10.8% |

Both models got 898 pairs right at their own validation cutoffs. Mixed INT8 recorded 31 false accepts and 71 false rejects, compared with 22 and 80 for FP32. At the shared FP32 cutoff, INT8 accuracy was 89.2%. **FP32 was faster in all four passes.**

The pipeline skipped 21 of 421 candidate images during preprocessing. Repeated use of the remaining images makes pairs dependent. These measurements apply to accepted synthetic faces and cannot predict customer outcomes.

[Experiment report](docs/EXPERIMENTS.md) · [JSON](results/benchmark.json) · [CSV](results/benchmark.csv) · [Timings](results/latency.csv) · [Dashboard screenshot](docs/benchmark.png)

### Optional local API models and analytics

Use the [local manifest workflow](docs/EXPERIMENTS.md#other-workflows) to generate the API’s ONNX files with separately authorized inputs. Alternatively, set SYNTHETIC_SHEET to the external 4×4 synthetic contact sheet described in the linked pilot and run `python -m experiments.benchmark --persist`. This alternative replaces the latest benchmark reports and adds labeled rows to PostgreSQL.

Run `python -m analytics.export_excel` for results/verification_analytics.xlsx and four CSVs in results/private. The Evaluation sheet shows the latest offline benchmark. Verifications contains only persisted comparisons. Acceptance covers completed comparisons, while accuracy uses labeled rows. See the [Power BI dictionary, DAX and layout](analytics/powerbi/README.md). No PBIX is included.

## Power BI dashboard

Open the [two-page Power BI project](analytics/powerbi/Kyra.pbip) and refresh the included aggregate snapshot. **Verification Overview** covers 50 historical comparisons. **Model Performance** compares both ONNX variants on 1,000 held-out synthetic pairs. The populations stay separate. See the [offline browser preview](analytics/powerbi/Preview.html) or [Desktop setup and refresh instructions](analytics/powerbi/README.md). The project was checked structurally and still needs native Desktop validation.

## Verify the installation

```powershell
python -m pytest -q
ruff check app tests analytics scripts experiments alembic
npm.cmd --prefix frontend run build
Set-Location frontend
node smoke.mjs
```

Use migrated local PostgreSQL. TestClient inserts roll back. Real inference checks require the checkpoint and SYNTHETIC_SHEET. The browser test requires Chrome, both servers, the activated Python environment and the sheet. It saves one unlabeled comparison, checks history, Excel download, charts and mobile widths, and updates portrait-free screenshots. It checks pagination when there are enough rows. Run `python -m analytics.export_excel` from the root to refresh local exports.

### Isolated container smoke test

Run from the project root with host test dependencies installed and the virtual environment active. Set SYNTHETIC_SHEET to an authorized external 4×4 sheet in the [pilot layout](docs/EXPERIMENTS.md#other-workflows). Use a separate Compose project because this test writes real comparisons. The first two tiles should show the same fictional subject and the third a different subject.

```powershell
$env:KYRA_DB_PORT = '55433'
$env:KYRA_HTTP_PORT = '18080'
$env:KYRA_URL = 'http://127.0.0.1:18080'
docker compose -p kyra-check up -d --build --wait --wait-timeout 180
docker compose -p kyra-check exec -T backend alembic check
python -m pytest -q tests/test_compose.py
Push-Location frontend
node smoke.mjs
Pop-Location
docker compose -p kyra-check down
Remove-Item Env:KYRA_URL, Env:KYRA_DB_PORT, Env:KYRA_HTTP_PORT
```

The test database has its own named volume. The live API test verifies the saved 1,000-pair report, two real comparisons per installed encoder, rejected requests, history filters, SQL counts and the downloaded workbook.

## Privacy and limitations

Use a trusted local machine. Model files, .env, private reports and image inputs must remain outside Git. The application bounds requests and keeps multipart files in memory. It stores scalar metadata only, including scores and times. Treat those records and exports as sensitive. The local history and export routes have no authentication. Do not expose the servers publicly. No OCR, customer ID processing, anti-spoofing or fraud adjudication is included. The dependency lock targets the tested Windows CPU environment and an older FaceNet stack. Revalidate dependencies before changing platforms.

Further work includes independent evaluation across more identities and capture conditions, more varied calibration inputs, error analysis across capture conditions, repeated hardware trials and operator profiling.

## Portfolio summary

Built a React and FastAPI facial verification prototype with PostgreSQL experiment tracking, Excel reporting and Power BI import datasets. Benchmarked FP32 and mixed INT8 on 1,000 labeled synthetic pairs, quantifying a 74% storage reduction, a 79% latency increase and the change in false accepts and false rejects.
