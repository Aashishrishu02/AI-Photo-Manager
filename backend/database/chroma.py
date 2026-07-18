import os
import chromadb
from chromadb.config import Settings

CHROMA_PATH = os.getenv("CHROMA_PATH", "/app/data/chroma")

# Initialize ChromaDB persistent client
os.makedirs(CHROMA_PATH, exist_ok=True)
chroma_client = chromadb.PersistentClient(
    path=CHROMA_PATH,
    settings=Settings(allow_reset=True)
)

def get_chroma_collection():
    """Retrieve or create the vector collection for photo CLIP embeddings."""
    return chroma_client.get_or_create_collection(
        name="photo_embeddings",
        metadata={"hnsw:space": "cosine"} # Use cosine similarity
    )
