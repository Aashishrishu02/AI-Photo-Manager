# AI-Powered Photo Management Platform

A production-grade, highly scalable, and visually stunning AI-powered Photo Management Platform matching modern applications like Google Photos. It connects to local storage directories and Google Photos, scales to 100,000+ images, and integrates advanced AI processing pipelines.

## Tech Stack
- **Frontend**: React (Vite) + TypeScript + Tailwind CSS + Framer Motion
- **Backend**: FastAPI (Python)
- **Database**: PostgreSQL (metadata) + ChromaDB (CLIP vector store)
- **Task Queue & Caching**: Celery + Redis
- **AI Models**:
  - `facenet-pytorch` (MTCNN + FaceNet InceptionResnetV1) for 512-dim face recognition
  - `sentence-transformers` (CLIP ViT-B-32) for zero-shot categorization & semantic search
  - `easyocr` for text indexing on documents, invoices, and receipts
  - `opencv-python` for blur detection (Laplacian variance) and dominant color extraction
- **Containerization**: Docker & Docker Compose

---

## Architecture Overview

Refer to [Architecture.md](docs/Architecture.md) for full folder maps and a detailed flow diagram.

```
├── frontend/             # Vite + React + Tailwind + Framer Motion
├── backend/              # FastAPI Application (clean sub-architecture)
│   ├── api/              # REST Endpoints
│   ├── database/         # PostgreSQL & ChromaDB connections
│   ├── models/           # SQLAlchemy DB models
│   ├── repositories/     # Abstraction repositories layer
│   ├── services/         # AI Model Pipelines (CLIP, Face, OCR, Quality)
│   └── workers/          # Celery background tasks
├── docs/                 # Detailed manuals & specifications
├── tests/                # Automated unit & integration tests
└── docker-compose.yml    # Root multi-container composer file
```

---

## One-Command Deployment

The entire stack is configured to build and spin up automatically with a single command.

### Prerequisites
- Install [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/install/).

### Launching the Stack
Run the following command in the project root:
```bash
docker compose up --build
```
This command starts:
1. `db`: PostgreSQL database with `pgvector` enabled (Port `5432`).
2. `redis`: Message broker and task state cache (Port `6379`).
3. `api`: FastAPI application (Port `8000`).
4. `celery_worker`: Background job runner executing CLIP, OCR, and Face recognition pipelines.
5. `frontend`: React SPA served via Nginx (Port `8080`).

Access the web interface at: **[http://localhost:8080](http://localhost:8080)**.
Access the interactive OpenAPI Swagger documentation at: **[http://localhost:8000/docs](http://localhost:8000/docs)**.

---

## Developer Sync Simulator (Easy Evaluation)

To test the application instantly without configuring Google Photos API credentials:
1. Open **[http://localhost:8080/settings](http://localhost:8080/settings)**.
2. Click **Simulate Google Photos Import**.
3. This seeds a diverse mock dataset representing selfies, landscapes, travel shots, receipts, and medical documents.
4. Celery workers will immediately process them, performing face clustering, OCR extraction, color indices, and CLIP classification.
5. Go to the **Dashboard** and **Photos** galleries to watch them populate in real-time.

---

## REST API List

Detailed payloads and response formats can be found in [API.md](docs/API.md).

- `POST /import/local` - Scan local directories.
- `POST /import/google` - Import Google Photos.
- `GET /photos` - Retrieve galleries.
- `GET /duplicates` - Retrieve identical and similar groups.
- `DELETE /duplicate?photo_id=...` - Move photo to trash.
- `GET /documents` - Retrieve document specific photos.
- `GET /people` - Retrieve face clusters.
- `GET /search` - Semantic text and color search.
- `GET /timeline` - Date grouping categories.
- `GET /stats` - Dashboard statistics.

---

## Running Automated Tests

Pytest unit and integration test suites run automatically inside the containers or can be run locally:
```bash
# Install testing client dependencies
pip install pytest pytest-mock httpx

# Run tests
pytest tests/
```
Tests mock the heavy neural networks (CLIP, MTCNN, InceptionResnetV1, EasyOCR) to execute fully local in under 2 seconds without model weights download requirements.

---

## Detailed Manuals & Guides
- [Architecture & Folder Layout](docs/Architecture.md)
- [Design Decisions & Models Choices](docs/DesignDecisions.md)
- [REST API Endpoint Parameters Reference](docs/API.md)
- [Developer Setup Guide (Host Machine)](docs/Setup.md)
- [Production Deployment Guide (Docker & Volumes)](docs/Deployment.md)

