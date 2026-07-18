# Architectural Design Decisions

This document details the choice of libraries, models, and algorithms used to satisfy the project requirements.

## 1. Choice of AI Models

- **Face Detection & Recognition**: We chose **MTCNN + FaceNet (InceptionResnetV1)** via `facenet-pytorch`.
  - *Rationale*: Pre-trained FaceNet models achieve over 99.6% accuracy on standard benchmarks. Using a PyTorch-based model avoids compilation issues common with C++ bindings (e.g. `dlib` inside `face_recognition` or `insightface`), guaranteeing that our Docker containers compile cleanly on all host machines.
- **Image Embeddings & Classification**: We chose **CLIP (ViT-B-32)** via `sentence-transformers`.
  - *Rationale*: CLIP matches images to natural language text embeddings with high zero-shot accuracy. This single model implements BOTH natural language semantic search and zero-shot categorization (using 15 descriptive text prompt prompts), reducing memory footprints.
- **OCR Text Extraction**: We chose **EasyOCR**.
  - *Rationale*: EasyOCR is a pure Python PyTorch-based reader. This avoids requiring system installations of binary executables (such as Tesseract OCR) inside the Docker image, keeping compilation clean.

## 2. Vector Indexing and Search

- **ChromaDB**: We chose ChromaDB as the primary vector store.
  - *Rationale*: ChromaDB stores CLIP embeddings (512-dimensions) and executes cosine similarity searches. It runs in-process using `PersistentClient` in a mounted container volume, eliminating the overhead of managing a separate heavy vector search server (like Qdrant or Milvus) during local deployment.
- **FAISS Fallback**: We implement a Python/NumPy fallback using cosine distance calculation for SQLite test environments.
  - *Rationale*: This ensures developer tests can be run fully local without requiring a Postgres or ChromaDB setup.

## 3. Duplicate and Near-Duplicate Detection

- **Exact Match (SHA256)**: We calculate the SHA256 file hash on disk.
- **Near-Duplicate (pHash + CLIP)**:
  - *pHash*: We calculate Perceptual Hashes (dHash/pHash) via the `imagehash` library. A Hamming distance of $\le 8$ groups images that have been resized, compressed, or slightly modified.
  - *CLIP Similarity*: To catch burst shots (photos taken in rapid succession from slightly different angles), we calculate the cosine similarity between their normalized CLIP embeddings. A cosine similarity of $\ge 0.93$ groups them.
- **Duplicate Resolution Policies**:
  - `keep_best_quality`: We calculate sharpness (Laplacian variance) and contrast to rank duplicates and keep the sharpest one.
  - `keep_newest`/`keep_oldest`: We parse captured date / creation times and keep the matching photo.
  - Resolving duplicates soft-deletes files by moving them to the Trash folder.

## 4. Face Clustering

- **Clustering Algorithm**: We chose **DBSCAN** from `scikit-learn`.
  - *Rationale*: DBSCAN does not require predefining the number of clusters (which is impossible as we do not know how many unique people exist in the user's gallery).
  - *Parameterization*: We configure `eps=0.55` and `min_samples=1`. Since face embeddings are unit L2-normalized, Euclidean distance corresponds directly to cosine similarity. `eps=0.55` corresponds to an embedding distance threshold of roughly 0.7 cosine similarity, preventing merging of different people. `min_samples=1` ensures even single face detections get a cluster rather than being marked as noise, matching standard photos apps.
