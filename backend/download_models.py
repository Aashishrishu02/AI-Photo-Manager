import os
import torch

print("Pre-downloading AI models to cache...")

# Configure cache paths so Docker caches them inside the image
os.environ["TORCH_HOME"] = "/root/.cache/torch"
os.environ["HF_HOME"] = "/root/.cache/huggingface"
os.environ["SENTENCE_TRANSFORMERS_HOME"] = "/root/.cache/sentence_transformers"
os.environ["EASYOCR_DOWNLOAD_PATH"] = "/root/.cache/easyocr"

# 1. Download facenet-pytorch models (MTCNN & InceptionResnetV1)
from facenet_pytorch import MTCNN, InceptionResnetV1
print("Downloading MTCNN face detector weights...")
mtcnn = MTCNN(device='cpu')
print("Downloading InceptionResnetV1 face embedder weights...")
resnet = InceptionResnetV1(pretrained='vggface2', device='cpu').eval()

# 2. Download CLIP model
from sentence_transformers import SentenceTransformer
print("Downloading CLIP ViT-B-32 transformer weights...")
clip_model = SentenceTransformer('clip-ViT-B-32')

# 3. Download EasyOCR English model weights
import easyocr
print("Downloading EasyOCR English detection and recognition models...")
# Initialize Reader which downloads models to download_path
reader = easyocr.Reader(['en'], download_enabled=True, model_storage_directory="/root/.cache/easyocr")

print("All models downloaded and cached successfully!")
