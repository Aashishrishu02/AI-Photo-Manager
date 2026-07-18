import pytest
import uuid
from datetime import datetime
from models.models import Photo
from services.duplicate_service import DuplicateService

def test_duplicates_detection_and_resolution(db):
    # Add a set of exact duplicates (same SHA256)
    p1 = Photo(
        id=uuid.uuid4(),
        storage_type="LOCAL",
        file_path="/data/photo1.jpg",
        file_name="photo1.jpg",
        file_size=1000,
        sha256="sha_abc",
        status="PROCESSED"
    )
    p2 = Photo(
        id=uuid.uuid4(),
        storage_type="LOCAL",
        file_path="/data/photo2.jpg",
        file_name="photo2.jpg",
        file_size=1200,
        sha256="sha_abc",
        status="PROCESSED"
    )
    
    # Add a set of near duplicates (close pHashes)
    p3 = Photo(
        id=uuid.uuid4(),
        storage_type="LOCAL",
        file_path="/data/photo3.jpg",
        file_name="photo3.jpg",
        file_size=2000,
        phash="1f1f1f1f1f1f1f1f",
        quality_score=0.9,
        status="PROCESSED"
    )
    p4 = Photo(
        id=uuid.uuid4(),
        storage_type="LOCAL",
        file_path="/data/photo4.jpg",
        file_name="photo4.jpg",
        file_size=2100,
        phash="1f1f1f1f1f1f1f1d", # distance = 1
        quality_score=0.75,
        status="PROCESSED"
    )
    
    db.add_all([p1, p2, p3, p4])
    db.commit()
    
    # 1. Run detection
    report = DuplicateService.get_duplicates_report(db, threshold=8)
    
    # Verify exact matches
    assert len(report["exact"]) == 1
    assert len(report["exact"][0]["photos"]) == 2
    
    # Verify near matches
    assert len(report["near"]) == 1
    assert len(report["near"][0]["photos"]) == 2
    
    # 2. Resolve duplicates using quality strategy
    ids = [str(p3.id), str(p4.id)]
    result = DuplicateService.resolve_duplicate_group(db, ids, "keep_best_quality")
    
    # Verify result
    assert result["status"] == "success"
    assert result["kept_photo_id"] == str(p3.id) # p3 has quality_score 0.9, p4 has 0.75
    assert result["trashed_count"] == 1
    
    # Verify p4 was soft-deleted
    db.refresh(p4)
    assert p4.is_deleted is True
    assert p4.deleted_at is not None
