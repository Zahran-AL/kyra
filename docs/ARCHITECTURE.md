# Kyra boundaries
```mermaid
flowchart LR
Web[React] -->|same origin| Proxy[Nginx]
Proxy -->|/api prefix removed| API[FastAPI]
API --> RAM[Validate and align via MTCNN]
RAM --> Encoder[FaceNet Torch or ONNX]
Encoder --> Decision[Cosine and threshold]
Decision --> Repo[SQLAlchemy]
Research[Offline benchmark] --> Repo
Repo --> PG[(PostgreSQL)]
PG --> Reports[Pandas and Excel]
Reports --> BI[Power BI]
```
Run locally with one API process. Keep model sessions in process, serialize inference and pass only scalar decisions to the repository. Bound the multipart body before parsing and keep files in memory. No filenames, images or feature vectors in storage or logs. Offline experiments share the preprocessing code and write aggregate reports and pseudonymous test decisions.

## Compose topology

The frontend container serves the Vite build and forwards requests under `/api/` to `backend:8000`. Uvicorn uses the external root path for Swagger. Nginx streams uploads with request buffering disabled and a memory limit sized for the two-file contract. Both application containers run as non-root users with read-only root filesystems and temporary storage in memory.

PostgreSQL stores metadata in the named `pgdata` volume. Compose starts the API after database readiness. Alembic upgrades the database before the API accepts traffic. The API health check queries the migrated table. The frontend health check requires the SPA and the proxied API to respond. The model catalog is a separate check because authorized weights are supplied locally.

The backend has read-only access to the model directory and the aggregate benchmark JSON. Offline model optimization, benchmark runs, local analytics exports and Power BI authoring remain separate from the serving containers. The DigiFace study publishes aggregate results without creating history rows.
