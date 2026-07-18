from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from database.session import get_db
from services.duplicate_service import DuplicateService

router = APIRouter()

@router.get("")
def get_duplicates(
    threshold: int = Query(8, description="Hamming distance threshold for near-duplicates"),
    similarity: float = Query(0.93, description="CLIP similarity threshold for near-duplicates"),
    db: Session = Depends(get_db)
):
    """Retrieve lists of exact duplicates (SHA256) and near-duplicates (pHash distance / CLIP similarity)."""
    try:
        report = DuplicateService.get_duplicates_report(db, threshold=threshold, similarity_threshold=similarity)
        return report
    except Exception as e:
        print(f"Error fetching duplicates: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/resolve")
def resolve_duplicates(payload: dict, db: Session = Depends(get_db)):
    """Resolve duplicate groups using specific criteria:
    - photo_ids: List of photo IDs to process
    - strategy: 'keep_best_quality' | 'keep_newest' | 'keep_oldest' | 'delete_all_but_one'
    """
    photo_ids = payload.get("photo_ids")
    strategy = payload.get("strategy")
    
    if not photo_ids or not strategy:
        raise HTTPException(status_code=400, detail="Missing photo_ids or strategy in payload")
        
    try:
        result = DuplicateService.resolve_duplicate_group(db, photo_ids, strategy)
        return result
    except Exception as e:
        print(f"Error resolving duplicates: {e}")
        raise HTTPException(status_code=500, detail=str(e))
