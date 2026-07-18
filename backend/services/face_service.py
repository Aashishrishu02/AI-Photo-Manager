import os
import torch
import numpy as np
from PIL import Image
from facenet_pytorch import MTCNN, InceptionResnetV1
from sklearn.cluster import DBSCAN

class FaceService:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(FaceService, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        
        # Configure model cache paths
        model_storage = os.getenv("TORCH_HOME", "/root/.cache/torch")
        os.makedirs(model_storage, exist_ok=True)
        
        print("Loading face detection (MTCNN) model...")
        self.mtcnn = MTCNN(
            image_size=160, 
            margin=20, 
            keep_all=True, 
            post_process=True, 
            device='cpu'
        )
        
        print("Loading face embedding (InceptionResnetV1) model...")
        self.resnet = InceptionResnetV1(pretrained='vggface2', device='cpu').eval()
        print("Face models loaded successfully.")
        
        self._initialized = True

    def detect_and_extract_embeddings(self, image_path: str) -> list:
        """Detect all faces in an image and generate 512-dimensional face embeddings.
        Returns:
            list of dicts: [
                {
                    "embedding": [float, ...],
                    "box": [x1, y1, x2, y2]  # Normalized coordinates (0.0 to 1.0)
                },
                ...
            ]
        """
        if not os.path.exists(image_path):
            return []
            
        try:
            with Image.open(image_path) as img:
                # Ensure image is RGB
                if img.mode != 'RGB':
                    img = img.convert('RGB')

                width, height = img.size

                # 1. Detect faces bounding boxes and probabilities
                boxes, probs = self.mtcnn.detect(img)
                
                if boxes is None or len(boxes) == 0:
                    return []

                # 2. Extract cropped face images as preprocessed PyTorch tensors
                faces_tensors = self.mtcnn(img)
                
                if faces_tensors is None or len(faces_tensors) == 0:
                    return []

                # 3. Generate embeddings
                with torch.no_grad():
                    embeddings = self.resnet(faces_tensors)
                    # L2 normalize embeddings
                    embeddings = torch.nn.functional.normalize(embeddings, p=2, dim=1)
                    embeddings = embeddings.numpy()

                results = []
                for i, box in enumerate(boxes):
                    # Filter low confidence face detections
                    if probs[i] < 0.85:
                        continue
                    
                    x1, y1, x2, y2 = box
                    norm_box = [
                        max(0.0, float(x1) / width),
                        max(0.0, float(y1) / height),
                        min(1.0, float(x2) / width),
                        min(1.0, float(y2) / height)
                    ]
                    
                    results.append({
                        "embedding": embeddings[i].tolist(),
                        "box": norm_box
                    })

                return results
        except Exception as e:
            print(f"Error detecting/embedding faces for {image_path}: {e}")
            return []

    def cluster_face_embeddings(self, face_ids: list, embeddings: list, eps: float = 0.55, min_samples: int = 1) -> dict:
        """Run DBSCAN clustering on a list of face embeddings to group them into individuals.
        Returns:
            dict mapping face_id (UUID string) to cluster_id (int)
        """
        if not embeddings:
            return {}

        X = np.array(embeddings)
        clustering = DBSCAN(eps=eps, min_samples=min_samples, metric='euclidean')
        labels = clustering.fit_predict(X)

        results = {}
        for i, face_id in enumerate(face_ids):
            results[face_id] = int(labels[i])
            
        return results

# Singleton instance export
face_service = FaceService()
