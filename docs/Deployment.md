# Production Deployment Guide

This document describes how to deploy the AI Photo Management Platform in production using Docker Compose, Nginx, and cloud volume mount strategies.

## 1. Production Architecture

In production, the services are structured inside multi-stage Docker containers communicating through a isolated bridge network:

```
[Client Browser] ──> [Port 80/8080: Nginx Frontend] ──Proxy /api──> [Port 8000: FastAPI API]
                                                                        │      │
                                                                 Metadata   Tasks
                                                                        │      │
                                                                        ▼      ▼
                                                                 [PostgreSQL] [Redis Broker]
                                                                               ▲
                                                                               │
                                                                         [Celery Worker]
                                                                               │
                                                                               ▼
                                                                          [ChromaDB]
```

---

## 2. Docker Compose Deployment

The application compiles into production ready assets using the root `docker-compose.yml` file.

### Environment Configuration
Create a `.env` file in the project root:
```ini
# PostgreSQL credentials
POSTGRES_DB=photomanager
POSTGRES_USER=postgres
POSTGRES_PASSWORD=secure_prod_password

# Database URLs pointing to compose hosts
DATABASE_URL=postgresql://postgres:secure_prod_password@db:5432/photomanager
REDIS_URL=redis://redis:6379/0

# Storage Directories inside containers
UPLOAD_DIR=/app/data/uploads
MODEL_CACHE_DIR=/app/data/models
CHROMA_PATH=/app/data/chroma
```

### Starting the Stack
Build and launch all services in detached mode:
```bash
docker compose up -d --build
```

---

## 3. Persistent Storage and Volume Mounts

It is critical to mount persistent volumes for model weights and photos data to prevent data loss when updating containers:

- **`uploads` Volume**: Stores all local files, scanned directories, and cached Google Photos downloads.
- **`models` Volume**: Caches heavy AI models (CLIP transformer, InceptionResnetV1, EasyOCR) so they are not re-downloaded if the workers restart.
- **`chroma` Volume**: Stores ChromaDB vector indexing.
- **`pgdata` Volume**: PostgreSQL database storage.

Ensure that the hosts have sufficient disk space (typically $\ge 50$ GB depending on the size of the photo gallery).

---

## 4. Hardware Optimization (GPU Support)

By default, the containers run AI inference using the CPU. For high-volume galleries ($\ge 100,000$ photos), it is highly recommended to enable NVIDIA GPU acceleration.

### Docker CUDA configuration
1. Install the [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html) on the host machine.
2. Modify the `docker-compose.yml` backend and celery worker service configurations:
   ```yaml
   deploy:
     resources:
       reservations:
         devices:
           - driver: nvidia
             count: 1
             capabilities: [gpu]
   ```
3. Set PyTorch device to `cuda` in environmental configurations.
