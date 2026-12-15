# VerifiKYC boundaries
```mermaid
flowchart LR
Web[React] -->|multipart or JSON| API[FastAPI]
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
