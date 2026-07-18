# System Architecture

The AI-Powered Photo Management Platform uses a decoupled Clean Architecture where business rules are decoupled from REST endpoints, databases, and frameworks.

## Mermaid Architecture Diagram

```mermaid
graph TD
    %% User/Client Tier
    User((User Interface)) -->|HTTP Requests| WebServer[Nginx Reverse Proxy]
    
    %% Web Tier
    WebServer -->|Client App Static Assets| ReactApp[Vite + React SPA]
    WebServer -->|API Proxy /api| FastApi[FastAPI REST Backend]

    %% Backend Tier
    subgraph FastAPI Backend App
        FastApi -->|API Routers| Controllers[REST Endpoints]
        Controllers -->|Access Logic| Repositories[Repositories Layer]
        Controllers -->|Business Logic| Services[Business Services]
        Services -->|Query Embeddings| ChromaDB[(ChromaDB Vector Store)]
        Services -->|Crop/PIL/Laplacian| OpenCV[Image Processing Engine]
        Repositories -->|SQL Queries| Postgres[(PostgreSQL Database)]
    end

    %% Async Worker Tier
    subgraph Background Processing Tier
        Redis{Redis Message Broker} -->|Dequeues Jobs| Celery[Celery Workers]
        Controllers -->|Enqueue Background Job| Redis
        
        Celery -->|hashing/pHash| HashingService[Hashing Engine]
        Celery -->|1. Predict Category / 2. Embed CLIP| CLIPModel[CLIP transformer Model]
        Celery -->|Extract Bounding Box / Face Embed| MTCNNFaceNet[MTCNN + FaceNet Model]
        Celery -->|OCR Text Search Extractor| EasyOCR[EasyOCR Model]
        Celery -->|Group Faces via DBSCAN| ScikitLearn[DBSCAN Clustering Engine]
        
        Celery -->|Upsert Vectors| ChromaDB
        Celery -->|Save Details & Crop Relations| Postgres
    end

    %% External Connections
    Celery -->|Import Local directories| LocalFiles[(Local Folders)]
    Celery -->|1. OAuth Authentication / 2. Sync Media| GooglePhotosAPI[Google Photos API]
```

## Folder Structure Mapping

- **`frontend/`**: Vite + React single page app styled with Tailwind CSS and Shadcn UI.
- **`backend/`**: FastAPI REST backend:
  - **`api/`**: API routes handling input mapping and validation.
  - **`database/`**: Database connection pool and ORM base declarative setups.
  - **`models/`**: Declarative models mapping to SQL columns and Pydantic schemas.
  - **`repositories/`**: Clean SQL encapsulation layer separating business rules from SQL syntax.
  - **`services/`**: AI pipeline managers and service singletons (CLIP, MTCNN/FaceNet, EasyOCR, Laplacians, dominant colors).
- **`workers/`**: Background Celery jobs execution tasks.
- **`tests/`**: Unit and integration test files.
