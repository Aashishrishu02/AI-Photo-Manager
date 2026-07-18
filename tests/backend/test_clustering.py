import pytest
import numpy as np
from services.face_service import FaceService

def test_cluster_face_embeddings():
    service = FaceService()
    
    # Generate 5 fake face embeddings representing 2 distinct people
    # Person A (3 items close to base vector 1)
    # Person B (2 items close to base vector 2)
    p1 = np.zeros(512)
    p1[0:10] = 1.0
    p1 = p1 / np.linalg.norm(p1)
    
    p2 = np.zeros(512)
    p2[10:20] = 1.0
    p2 = p2 / np.linalg.norm(p2)
    
    embeddings = [
        (p1 + np.random.normal(0, 0.01, 512)).tolist(),
        (p1 + np.random.normal(0, 0.01, 512)).tolist(),
        (p1 + np.random.normal(0, 0.01, 512)).tolist(),
        (p2 + np.random.normal(0, 0.01, 512)).tolist(),
        (p2 + np.random.normal(0, 0.01, 512)).tolist(),
    ]
    
    face_ids = ["face1", "face2", "face3", "face4", "face5"]
    
    # Run clustering: eps=0.55, min_samples=1
    # Normalized embeddings should cluster cleanly
    results = service.cluster_face_embeddings(face_ids, embeddings, eps=0.55, min_samples=1)
    
    assert len(results) == 5
    # Verify Person A items belong to the same cluster
    assert results["face1"] == results["face2"]
    assert results["face2"] == results["face3"]
    # Verify Person B items belong to the same cluster
    assert results["face4"] == results["face5"]
    # Verify Person A and Person B are in DIFFERENT clusters
    assert results["face1"] != results["face4"]
