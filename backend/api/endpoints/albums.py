import uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
import numpy as np

from database.session import get_db
from models.models import Album, Photo
from repositories.album_repository import AlbumRepository
from database.chroma import get_chroma_collection
from services.clip_service import clip_service

router = APIRouter()

@router.get("")
def list_albums(db: Session = Depends(get_db)):
    """Retrieve list of all manual and dynamic smart albums."""
    repo = AlbumRepository(db)
    albums = repo.list_albums()
    results = []
    
    for a in albums:
        # Calculate dynamic photos count
        photos = repo.get_album_photos(a.id, search_callback=lambda q, limit: search_photos_callback(db, q, limit))
        results.append({
            "id": str(a.id),
            "name": a.name,
            "description": a.description,
            "is_smart": a.is_smart,
            "smart_query": a.smart_query,
            "photo_count": len(photos),
            "created_at": a.created_at.isoformat()
        })
    return results

@router.post("")
def create_album(payload: dict, db: Session = Depends(get_db)):
    """Create a new manual album or dynamic smart album."""
    name = payload.get("name")
    description = payload.get("description")
    is_smart = payload.get("is_smart", False)
    smart_query = payload.get("smart_query")
    
    if not name:
        raise HTTPException(status_code=400, detail="Album name is required")
    if is_smart and not smart_query:
        raise HTTPException(status_code=400, detail="Smart query is required for smart albums")
        
    repo = AlbumRepository(db)
    album = repo.create(name, description, is_smart, smart_query)
    return {
        "id": str(album.id),
        "name": album.name,
        "is_smart": album.is_smart,
        "smart_query": album.smart_query
    }

@router.get("/{album_id}")
def get_album(album_id: str, db: Session = Depends(get_db)):
    """Get single album details."""
    repo = AlbumRepository(db)
    album = repo.get_by_id(uuid.UUID(album_id))
    if not album:
        raise HTTPException(status_code=404, detail="Album not found")
        
    photos = repo.get_album_photos(album.id, search_callback=lambda q, limit: search_photos_callback(db, q, limit))
    return {
        "id": str(album.id),
        "name": album.name,
        "description": album.description,
        "is_smart": album.is_smart,
        "smart_query": album.smart_query,
        "photo_count": len(photos),
        "created_at": album.created_at.isoformat()
    }

@router.delete("/{album_id}")
def delete_album(album_id: str, db: Session = Depends(get_db)):
    """Delete an album (does not delete the underlying photos)."""
    repo = AlbumRepository(db)
    success = repo.delete(uuid.UUID(album_id))
    if not success:
        raise HTTPException(status_code=404, detail="Album not found")
    return {"status": "success", "message": "Album deleted"}

@router.get("/{album_id}/photos")
def get_album_photos(album_id: str, db: Session = Depends(get_db)):
    """Retrieve all photos inside the selected album."""
    repo = AlbumRepository(db)
    album = repo.get_by_id(uuid.UUID(album_id))
    if not album:
        raise HTTPException(status_code=404, detail="Album not found")
        
    photos = repo.get_album_photos(album.id, search_callback=lambda q, limit: search_photos_callback(db, q, limit))
    return [
        {
            "id": str(p.id),
            "file_name": p.file_name,
            "captured_at": p.captured_at.isoformat() if p.captured_at else None,
            "category": p.category,
            "status": p.status
        }
        for p in photos
    ]

@router.post("/{album_id}/photos")
def add_photo_to_album(album_id: str, payload: dict, db: Session = Depends(get_db)):
    """Add a photo to a manual album."""
    photo_id_str = payload.get("photo_id")
    if not photo_id_str:
        raise HTTPException(status_code=400, detail="Missing photo_id")
        
    repo = AlbumRepository(db)
    success = repo.add_photo(uuid.UUID(album_id), uuid.UUID(photo_id_str))
    if not success:
        raise HTTPException(status_code=400, detail="Failed to add photo to album. Make sure album is not smart and photo exists.")
    return {"status": "success"}

@router.delete("/{album_id}/photos/{photo_id}")
def remove_photo_from_album(album_id: str, photo_id: str, db: Session = Depends(get_db)):
    """Remove a photo from a manual album."""
    repo = AlbumRepository(db)
    success = repo.remove_photo(uuid.UUID(album_id), uuid.UUID(photo_id))
    if not success:
        raise HTTPException(status_code=400, detail="Failed to remove photo from album.")
    return {"status": "success"}

# --- Callback helper for Smart Albums semantic query ---
def search_photos_callback(db: Session, query: str, limit: int = 100) -> dict:
    """Helper that queries vector db and returns matched items for smart albums."""
    try:
        query_vector = clip_service.get_text_embedding(query)
        try:
            chroma_collection = get_chroma_collection()
            results = chroma_collection.query(
                query_embeddings=[query_vector],
                n_results=limit,
                where={"is_deleted": False}
            )
            if results and results["ids"] and len(results["ids"][0]) > 0:
                return {
                    "items": [{"id": idx} for idx in results["ids"][0]]
                }
        except Exception:
            pass
            
        # SQLite/NumPy fallback
        photos = db.query(Photo).filter(Photo.status == "PROCESSED", Photo.is_deleted == False).all()
        scored_photos = []
        for p in photos:
            emb = getattr(p, 'clip_embedding', None)
            if emb is not None:
                img_emb = np.array(emb)
                query_emb = np.array(query_vector)
                similarity = float(np.dot(img_emb, query_emb))
                scored_photos.append((p, similarity))
                
        scored_photos.sort(key=lambda x: x[1], reverse=True)
        return {
            "items": [{"id": str(p.id)} for p, score in scored_photos[:limit]]
        }
    except Exception as e:
        print(f"Smart album search callback failed: {e}")
        return {"items": []}
