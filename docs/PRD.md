# Product Requirements Document (PRD)

# AI-Powered e-KYC Verification & Analytics System

| Information          | Details                                 |
| -------------------- | --------------------------------------- |
| Project name         | VerifiKYC                               |
| Version              | 1.1 — MVP                               |
| Development duration | 24–48 hours                             |
| Project type         | Applied AI & Data Analytics             |
| Target industry      | Banking & Financial Technology          |
| Target portfolio     | GoTo Financial & Bank Syariah Indonesia |
| Development approach | Research-driven, modular, API-first     |

## 1. Product Overview

### 1.1 Background

Financial technology platforms and banking institutions require reliable identity verification systems to prevent identity fraud and unauthorized account access.

Deep learning-based facial verification can support this process by comparing a user's selfie with a reference identity photo. However, deploying deep learning models introduces challenges related to computational efficiency, inference latency, model size, and verification accuracy.

VerifiKYC is an experimental e-KYC prototype that combines deep learning-based facial verification, model optimization, API deployment, and business intelligence analytics within an integrated system.

### 1.2 Problem Statement

- Facial verification requires accurate similarity measurements between two facial images.

- Deep learning models may require significant computational resources.

- Model optimization may introduce trade-offs between accuracy and inference efficiency.

- Verification performance must be measurable and accessible through analytical dashboards.

### 1.3 Product Objectives

- Implement facial verification using a pretrained PyTorch model.

- Compare FP32 and INT8 model performance.

- Evaluate verification accuracy and computational efficiency.

- Expose verification functionality through a REST API.

- Store and analyze verification experiment results.

- Present technical and business-oriented insights through Power BI.

- Demonstrate software engineering practices through testing, modular architecture, and documentation.

## 2. Product Scope

### 2.1 MVP — Must Have

| ID  | Feature                           | Priority |
| --- | --------------------------------- | -------- |
| F01 | Image upload                      | P0       |
| F02 | Face detection                    | P0       |
| F03 | Image preprocessing               | P0       |
| F04 | Facial embedding extraction       | P0       |
| F05 | Facial similarity calculation     | P0       |
| F06 | Verification decision             | P0       |
| F07 | FP32 model inference              | P0       |
| F08 | INT8 model optimization           | P0       |
| F09 | Model evaluation and benchmarking | P0       |
| F10 | FastAPI REST API                  | P0       |
| F11 | PostgreSQL data storage               | P0       |
| F12 | Excel data export                 | P0       |
| F13 | Power BI dashboard                | P0       |
| F14 | Unit testing                      | P0       |
| F15 | Technical documentation           | P0       |
| F16 | React verification interface      | P0       |

### 2.2 Should Have

- Advanced React benchmark and history pages; basic verification UI is P0.

- Docker containerization.

- Figma interface design.

- Configurable verification threshold.

- Verification history.

### 2.3 Out of Scope

- Real-world identity authentication.

- KTP OCR and document validation.

- Liveness detection and anti-spoofing.

- Training deep learning models from scratch.

- Production banking integration.

- Cloud infrastructure at scale.

- User authentication and authorization.

- Storage of actual identity documents.

These features may be considered in future versions.

## 3. System Architecture

```mermaid
flowchart TD
    A[Reference Face Image] --> S[React Frontend]
    B[Selfie Image] --> S
    S --> API[FastAPI REST API]
    API --> C[Image Validation]
    C --> D[Face Detection]
    D --> E[Face Alignment and Preprocessing]
    E --> F[Face Embedding Model]
    F --> G{Model Variant}
    G --> H[FP32 Model]
    G --> I[INT8 Model]
    H --> J[Facial Embeddings]
    I --> J
    J --> K[Cosine Similarity]
    K --> L[Decision Threshold]
    L --> M[Verification Result]
    M --> N[FastAPI Response]
    N --> S
    M --> O[PostgreSQL Database]
    O --> P[Excel Export]
    P --> Q[Power BI Dashboard]
    R[Evaluation and Benchmarking] --> O
```

### 3.1 Architecture Layers

| Layer           | Responsibility                              |
| --------------- | ------------------------------------------- |
| Presentation    | Image upload and result visualization       |
| API             | Request validation and endpoint management  |
| Computer Vision | Face detection and preprocessing            |
| Deep Learning   | Facial embedding extraction                 |
| Decision Engine | Similarity scoring and thresholding         |
| Optimization    | Model quantization                          |
| Data            | Experiment metadata and result storage      |
| Analytics       | Evaluation, benchmarking, and visualization |

## 4. Technology Stack

| Component             | Technology                  |
| --------------------- | --------------------------- |
| Programming language  | Python 3.11                 |
| Deep learning         | PyTorch                     |
| Pretrained model      | FaceNet / InceptionResnetV1 |
| Face detection        | MTCNN                       |
| Computer vision       | OpenCV, Pillow              |
| Model optimization    | ONNX Runtime                |
| Numerical computation | NumPy                       |
| Evaluation            | Scikit-learn                |
| Backend               | FastAPI                     |
| Frontend              | React + Vite + TypeScript |
| Database              | PostgreSQL                  |
| ORM / driver          | SQLAlchemy + psycopg        |
| Migrations            | Alembic                     |
| Data processing       | Pandas                      |
| Data export           | Microsoft Excel             |
| Business intelligence | Power BI Desktop            |
| UI/UX design          | Figma                       |
| Testing               | Pytest                      |
| Containerization      | Docker Compose              |
| Version control       | Git & GitHub                |

## 5. Functional Requirements

### FR-01 — Image Input

The system shall accept two facial images:

- Reference image.

- Selfie or comparison image.

Supported formats: JPG, JPEG, and PNG.

The system must reject invalid files, unsupported formats, oversized images, and corrupted images.

### FR-02 — Face Detection

The system shall detect a face in each input image using MTCNN.

Acceptance criteria:

- Detect and crop a single face.

- Reject images containing no detectable faces.

- Reject ambiguous inputs containing multiple faces.

- Produce meaningful error messages.

### FR-03 — Image Preprocessing

The system shall transform detected faces into the input format required by the pretrained model.

Processing steps:

1. Face detection.

2. Face cropping and alignment.

3. Resize to 160 × 160 pixels.

4. Pixel standardization according to model requirements.

5. Tensor conversion.

6. Batch dimension preparation.

### FR-04 — Facial Embedding Extraction

The system shall use a pretrained FaceNet-based model to transform each facial image into a numerical feature representation.

```text
Face Image
    ↓
Pretrained Neural Network
    ↓
512-dimensional Embedding
```

The embeddings represent facial features that can be compared mathematically.

The model must operate in evaluation mode during inference.

### FR-05 — Similarity Calculation

The system shall calculate cosine similarity between the reference embedding and the selfie embedding.

[\
S(A,B)=\frac{A\cdot B}{|A||B|}\
]

Where:

- A = reference facial embedding.

- B = comparison facial embedding.

- S = similarity score.

A higher similarity score indicates greater similarity between facial representations.

The similarity score must not be presented as a calibrated probability of identity.

### FR-06 — Verification Decision

The system shall compare the similarity score against a configurable threshold.

```python
if similarity >= threshold:
    decision = "VERIFIED"
else:
    decision = "REJECTED"
```

The threshold must be selected using validation data rather than arbitrarily chosen for the final evaluation.

An optional manual review category may be implemented using a separate lower threshold.

### FR-07 — Model Quantization

The system shall provide two model configurations:

| Configuration | Description                   |
| ------------- | ----------------------------- |
| FP32          | Original floating-point model |
| INT8          | Quantized model               |

Implementation workflow:

```text
Pretrained PyTorch Model
        ↓
Export to ONNX
        ↓
Validate ONNX FP32 Output
        ↓
INT8 Quantization
        ↓
ONNX Runtime Inference
        ↓
Performance Comparison
```

Static quantization with representative calibration images is preferred for convolution-heavy models.

If unsupported operators or runtime compatibility prevent full INT8 execution, document the limitation and use supported mixed-precision quantization.

The system must not claim full INT8 quantization unless verified.

### FR-08 — Model Benchmarking

The system shall benchmark both model variants using identical input data and hardware.

Required metrics:

- Model size.

- Mean inference latency.

- Median inference latency.

- P95 inference latency.

- Verification accuracy.

- False Acceptance Rate (FAR).

- False Rejection Rate (FRR).

- ROC-AUC.

- Equal Error Rate (EER).

Benchmarking must include warm-up runs and repeated measurements.

### FR-09 — REST API

The system shall expose the following endpoints:

| Method | Endpoint           | Description                    |
| ------ | ------------------ | ------------------------------ |
| GET    | /health            | Check API availability         |
| GET    | /models            | List available model variants  |
| POST   | /verify            | Perform facial verification    |
| GET    | /history           | Retrieve verification records  |
| GET    | /analytics/summary | Retrieve aggregated statistics |
| GET    | /export/excel      | Export experiment records      |

Example verification response:

```json
{
  "verification_id": "demo-001",
  "model": "fp32",
  "similarity_score": 0.82,
  "threshold": 0.70,
  "decision": "VERIFIED",
  "inference_latency_ms": 45.2
}
```

The values above are illustrative and must not be presented as experimental results.

### FR-10 — Data Storage

The system shall store verification metadata in PostgreSQL using SQLAlchemy and psycopg. Configure the connection via DATABASE_URL, use Alembic for schema migrations, and run PostgreSQL locally via Docker Compose. Never commit credentials.

Table: verification_logs

| Column               | Type             |
| -------------------- | ---------------- |
| id                   | TEXT PRIMARY KEY |
| experiment_id        | TEXT             |
| pair_id              | TEXT             |
| timestamp            | TIMESTAMPTZ      |
| model_type           | TEXT             |
| similarity_score     | REAL             |
| threshold            | REAL             |
| ground_truth         | INTEGER NULL     |
| decision             | TEXT             |
| inference_latency_ms | REAL             |
| is_correct           | INTEGER NULL     |

Raw facial images and biometric embeddings shall not be stored in the database.

### FR-11 — Excel Export

The system shall generate an Excel workbook containing:

- Verification records.

- Model performance summary.

- Latency statistics.

- Evaluation metrics.

Output:

```text
results/verification_analytics.xlsx
```

### FR-12 — Power BI Dashboard

The dashboard shall contain two pages.

**Page 1: Verification Overview**

- Total verification attempts.

- Verification acceptance rate.

- Verification accuracy for labeled samples.

- Verified versus rejected distribution.

- Similarity score distribution.

- Model selection filter.

**Page 2: Model Performance**

- FP32 versus INT8 model size.

- Mean and P95 inference latency.

- FAR and FRR comparison.

- ROC-AUC comparison.

- Accuracy versus latency trade-off.

The dashboard must distinguish acceptance rate from verification accuracy.

## 6. Research and Experimental Design

### 6.1 Research Question

How does INT8 quantization affect the verification accuracy and computational efficiency of a deep learning-based facial verification system?

### 6.2 Hypotheses

H1: INT8 quantization reduces model storage requirements.

H2: INT8 quantization improves inference efficiency on supported hardware.

H3: INT8 quantization maintains comparable facial verification performance.

These hypotheses must be evaluated experimentally rather than assumed to be true.

### 6.3 Dataset

Recommended candidate: Labeled Faces in the Wild (LFW), subject to applicable access and usage terms.

The dataset provides labeled facial image pairs suitable for verification experiments.

Two pair categories:

- Genuine pair: two images of the same person.

- Impostor pair: images of different people.

Target MVP evaluation: 500–1,000 labeled pairs, depending on available computing resources.

Use separate validation and test pairs. Avoid identity overlap between splits where feasible.

Record dataset source, sample size, random seed, and selection methodology.

### 6.4 Experimental Variables

| Variable type | Description                                                            |
| ------------- | ---------------------------------------------------------------------- |
| Independent   | Model precision: FP32 vs INT8                                          |
| Dependent     | Accuracy, FAR, FRR, latency, model size                                |
| Controlled    | Dataset, preprocessing, hardware, runtime configuration and batch size |

### 6.5 Evaluation Metrics

**Accuracy**

[\
Accuracy=\frac{TP+TN}{TP+TN+FP+FN}\
]

Measures the proportion of correct verification decisions.

**False Acceptance Rate**

[\
FAR=\frac{FP}{FP+TN}\
]

Measures how frequently impostor pairs are incorrectly accepted.

**False Rejection Rate**

[\
FRR=\frac{FN}{FN+TP}\
]

Measures how frequently genuine pairs are incorrectly rejected.

**Model Size Reduction**

[\
Reduction=\frac{Size\_{FP32}-Size\_{INT8}}{Size\_{FP32}}\times100%\
]

**Inference Speedup**

[\
Speedup=\frac{Latency\_{FP32}}{Latency\_{INT8}}\
]

**Equal Error Rate**

The operating point at which FAR and FRR are approximately equal.

### 6.6 Experimental Results Template

| Metric            | FP32 | INT8 | Difference |
| ----------------- | ---- | ---- | ---------- |
| Model size (MB)   | TBD  | TBD  | TBD        |
| Mean latency (ms) | TBD  | TBD  | TBD        |
| P95 latency (ms)  | TBD  | TBD  | TBD        |
| Accuracy (%)      | TBD  | TBD  | TBD        |
| FAR (%)           | TBD  | TBD  | TBD        |
| FRR (%)           | TBD  | TBD  | TBD        |
| ROC-AUC           | TBD  | TBD  | TBD        |
| EER (%)           | TBD  | TBD  | TBD        |

All values must originate from actual experiments.

Report both fixed-threshold comparisons and separately calibrated thresholds where practical.

## 7. User Interface Requirements

The React frontend (Vite + TypeScript) should follow a clean, professional financial technology design. It shall communicate with FastAPI via REST, use multipart/form-data for image uploads, and handle loading, errors and results. Configure the API base URL and restrict CORS to the frontend origin.

### Screen 1 — Verification

- Reference image upload.

- Selfie image upload.

- Model selection.

- Verify button.

- Similarity score.

- Verification decision.

- Inference latency.

### Screen 2 — Model Benchmark

- FP32 and INT8 comparison cards.

- Model size comparison chart.

- Inference latency comparison chart.

- Accuracy and error-rate comparison.

### Screen 3 — Verification History

- Verification timestamp.

- Model type.

- Similarity score.

- Verification decision.

- Latency.

- Export button.

The interface is secondary to model correctness and experimental reproducibility.

## 8. Repository Structure

```text
verifikyc/
├── app/
│   ├── api/
│   │   ├── main.py
│   │   ├── routes.py
│   │   └── schemas.py
│   ├── core/
│   │   ├── face_detector.py
│   │   ├── preprocessing.py
│   │   ├── embedding.py
│   │   ├── similarity.py
│   │   └── verification.py
│   ├── database/
│   │   ├── connection.py
│   │   ├── models.py
│   │   └── repository.py
│   └── config.py
├── alembic/
├── alembic.ini
├── models/
├── experiments/
│   ├── prepare_dataset.py
│   ├── export_onnx.py
│   ├── quantize.py
│   ├── evaluate.py
│   └── benchmark.py
├── analytics/
│   ├── export_excel.py
│   └── powerbi/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── api/
│   │   └── App.tsx
│   ├── package.json
│   └── vite.config.ts
├── tests/
│   ├── test_preprocessing.py
│   ├── test_similarity.py
│   ├── test_verification.py
│   └── test_api.py
├── results/
├── docs/
│   ├── PRD.md
│   ├── ARCHITECTURE.md
│   └── EXPERIMENTS.md
├── .gitignore
├── compose.yaml
├── .env.example
├── Dockerfile
├── requirements.txt
├── LICENSE
└── README.md
```

## 9. Testing Requirements

| Test case                    | Expected result            |
| ---------------------------- | -------------------------- |
| Valid facial image           | Successfully preprocessed  |
| Corrupted image              | Rejected                   |
| No face detected             | Meaningful error           |
| Multiple faces               | Rejected                   |
| Identical nonzero embeddings | Similarity approximately 1 |
| Orthogonal embeddings        | Similarity approximately 0 |
| Zero-norm embedding          | Controlled error           |
| Score above threshold        | VERIFIED                   |
| Score below threshold        | REJECTED                   |
| Valid API request            | HTTP 200                   |
| Invalid API request          | Appropriate 4xx response   |
| Database insertion           | Record successfully stored |
| Excel export                 | Valid workbook generated   |

Use mocked inference for fast unit tests and real model inference for integration tests.

## 10. Non-Functional Requirements

| Category        | Requirement                                           |
| --------------- | ----------------------------------------------------- |
| Maintainability | Modular code and separation of concerns               |
| Reproducibility | Fixed seeds and documented dependencies               |
| Performance     | Measurable latency and resource usage                 |
| Reliability     | Graceful handling of invalid inputs                   |
| Privacy         | No persistent storage of facial images                |
| Usability       | Clear API responses and dashboard labels              |
| Portability     | Local execution with optional Docker                  |
| Documentation   | Reproducible installation and evaluation instructions |

## 11. Ethics, Privacy and Limitations

Facial verification involves sensitive biometric information.

The prototype must:

- Use appropriately authorized public or synthetic data.

- Avoid collecting real customer identity documents.

- Avoid storing biometric embeddings.

- Document potential demographic bias.

- Explain false acceptance and false rejection risks.

- Avoid exposing uploaded images or sensitive metadata in logs.

- Clearly state that facial similarity alone does not establish legal identity.

This system is a research and portfolio prototype, not a production-ready KYC solution.

## 12. Development Timeline

### Day 1 — AI Core and Experimentation

| Duration | Task                                    |
| -------- | --------------------------------------- |
| 1 hour   | Project setup and dependencies          |
| 2 hours  | Face detection and preprocessing        |
| 2 hours  | PyTorch model inference                 |
| 1 hour   | Similarity and verification logic       |
| 2 hours  | Dataset preparation and FP32 evaluation |
| 2 hours  | ONNX export and quantization            |

Expected deliverable: functioning facial verification pipeline and initial evaluation.

### Day 2 — Engineering and Analytics

| Duration | Task                                                 |
| -------- | ---------------------------------------------------- |
| 2 hours  | INT8 evaluation and benchmarking                     |
| 2 hours  | FastAPI, PostgreSQL and migrations                    |
| 2 hours  | React verification page and API integration          |
| 1 hour   | Excel export                                         |
| 2 hours  | Power BI dashboard                                   |
| 1 hour   | Unit testing                                         |
| 2 hours  | README, experiment report, and portfolio preparation |

Expected deliverable: reproducible GitHub project with experimental results, API, tests, and analytics dashboard.

The basic React verification page is required. Advanced benchmark/history UI and application containerization may be completed if time permits. PostgreSQL runs via Docker Compose from Day 1.

## 13. Definition of Done

The MVP is considered complete when:

- Two facial images can be compared successfully.

- The pretrained PyTorch model produces valid embeddings.

- Verification decisions use a documented threshold.

- FP32 and quantized model variants are evaluated, or quantization limitations are transparently documented.

- Benchmark results are reproducible.

- FastAPI endpoints are functional.

- Verification metadata is stored in PostgreSQL; migrations run successfully on a fresh database.

- React verification page uploads two images, selects an available model and displays real API results, loading and error states.

- Excel export is available.

- A Power BI dashboard presents actual experimental results.

- Core unit tests pass.

- GitHub README includes setup instructions, architecture, results, and limitations.

## 14. Final Deliverables

| Deliverable                            | Format            |
| -------------------------------------- | ----------------- |
| Source code                            | GitHub repository |
| Product requirements                   | Markdown          |
| System architecture                    | Mermaid diagram   |
| Trained/pretrained model configuration | PyTorch           |
| Optimized model                        | ONNX              |
| API documentation                      | Swagger / OpenAPI |
| Experimental results                   | CSV / JSON        |
| Analytics dataset                      | XLSX              |
| Business intelligence dashboard        | PBIX              |
| Technical report                       | Markdown          |
| Web frontend                          | React / TypeScript |
| Interface prototype (optional)         | Figma             |
| Demonstration (optional)               | Video             |

## 15. Future Development

- Transfer learning and model fine-tuning.

- OCR-based identity document extraction.

- Liveness detection.

- Presentation attack detection.

- Demographic fairness evaluation.

- Model monitoring and data drift detection.

- CI/CD automation.

- Cloud deployment.

- Human-in-the-loop verification.
