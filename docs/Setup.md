# Developer Setup Guide

Follow this guide to set up the development environment locally on your host machine without Docker.

## 1. Prerequisites
- **Python**: Version 3.10 to 3.14.
- **Node.js & NPM**: Node.js v18+ and NPM v9+.
- **Database**: PostgreSQL with the `pgvector` extension installed.
- **Cache / Broker**: Redis server running.

---

## 2. Backend Installation

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
3. Install package dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configuration: Copy the environment template or create a `.env` file:
   ```ini
   DATABASE_URL=postgresql://postgres:password@localhost:5432/photomanager
   REDIS_URL=redis://localhost:6379/0
   UPLOAD_DIR=./data/uploads
   MODEL_CACHE_DIR=./data/models
   CHROMA_PATH=./data/chroma
   ```
5. Initialize the database and pre-download the AI model weights:
   ```bash
   # Pre-populate MTCNN, FaceNet, CLIP, and EasyOCR cache directories
   python3 download_models.py
   ```
6. Start the FastAPI API server:
   ```bash
   uvicorn main:app --host 127.0.0.1 --port 8000 --reload
   ```

---

## 3. Celery Worker Setup

Open a new terminal window, activate the virtual environment, and run the background task processor:
```bash
cd backend
source venv/bin/activate
celery -A workers.celery_app worker --loglevel=info --concurrency=1
```

---

## 4. Frontend Installation

1. Navigate to the frontend directory:
   ```bash
   cd ../frontend
   ```
2. Install npm packages:
   ```bash
   npm install
   ```
3. Start the Vite React development server:
   ```bash
   npm run dev
   ```
   The development app will be running at **[http://localhost:5185/](http://localhost:5185/)**.
