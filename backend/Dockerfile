FROM python:3.10-slim

# Install system dependencies required for OpenCV, PyTorch, PostgreSQL, and general compilation
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    ffmpeg \
    libsm6 \
    libxext6 \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements file first to leverage Docker cache
COPY requirements.txt .

# Install PyTorch CPU first, then install requirements
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir -r requirements.txt

# Create directories for app data, models, and uploads
RUN mkdir -p /app/data/models /app/data/uploads /root/.cache

# Copy the model download script and run it during build to cache weights inside the image
COPY download_models.py .
ENV TORCH_HOME=/root/.cache/torch
ENV HF_HOME=/root/.cache/huggingface
ENV SENTENCE_TRANSFORMERS_HOME=/root/.cache/sentence_transformers
ENV EASYOCR_DOWNLOAD_PATH=/root/.cache/easyocr
RUN python download_models.py

# Copy the rest of the application
COPY . .

# Expose API port
EXPOSE 8000

# Run FastAPI app by default
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
