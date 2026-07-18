import os
import uuid
import shutil
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from database.session import get_db
from models.models import Photo, Face
from repositories.photo_repository import PhotoRepository

router = APIRouter()

@router.get("")
def list_photos(
    category: str = None,
    is_favorite: bool = None,
    is_deleted: bool = False, # Default to hide trashed photos!
    storage_type: str = None,
    status: str = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Retrieve list of photos with filters, hiding trashed items by default."""
    repo = PhotoRepository(db)
    
    filters = {"is_deleted": is_deleted}
    if category:
        filters["category"] = category
    if is_favorite is not None:
        filters["is_favorite"] = is_favorite
    if storage_type:
        filters["storage_type"] = storage_type
    if status:
        filters["status"] = status
        
    total, photos = repo.list_photos(filters, skip, limit)
    
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "items": [
            {
                "id": str(p.id),
                "storage_type": p.storage_type,
                "file_name": p.file_name,
                "file_size": p.file_size,
                "mime_type": p.mime_type,
                "width": p.width,
                "height": p.height,
                "captured_at": p.captured_at.isoformat() if p.captured_at else None,
                "category": p.category.name if p.category else None,
                "category_confidence": p.category.confidence if p.category else None,
                "is_favorite": p.is_favorite,
                "blur_score": p.blur_score,
                "quality_score": p.quality_score,
                "dominant_colors": p.dominant_colors,
                "latitude": p.latitude,
                "longitude": p.longitude,
                "status": p.status,
                "created_at": p.created_at.isoformat()
            }
            for p in photos
        ]
    }

@router.post("/upload")
async def upload_photo(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload photo directly to local upload directory and launch background processor."""
    upload_dir = os.getenv("UPLOAD_DIR", "/app/data/uploads")
    manual_dir = os.path.join(upload_dir, "manual_uploads")
    os.makedirs(manual_dir, exist_ok=True)
    
    photo_id = uuid.uuid4()
    ext = os.path.splitext(file.filename)[1]
    file_path = os.path.join(manual_dir, f"{photo_id}{ext}")
    
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        repo = PhotoRepository(db)
        photo = Photo(
            id=photo_id,
            storage_type="LOCAL",
            file_path=file_path,
            file_name=file.filename,
            file_size=os.path.getsize(file_path),
            status="PENDING",
            captured_at=datetime.utcnow()
        )
        repo.create(photo)
        
        # Async Celery import
        from workers.tasks import process_photo
        process_photo.delay(str(photo.id))
        
        return {"id": str(photo.id), "file_name": photo.file_name, "status": photo.status}
    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Failed to upload photo: {e}")

@router.get("/{photo_id}")
def get_photo(photo_id: str, db: Session = Depends(get_db)):
    """Retrieve detailed information of a single photo, including bounding boxes of faces and EXIF."""
    repo = PhotoRepository(db)
    photo = repo.get_by_id(uuid.UUID(photo_id))
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
        
    faces = db.query(Face).filter(Face.photo_id == photo.id).all()
    
    return {
        "id": str(photo.id),
        "storage_type": photo.storage_type,
        "file_name": photo.file_name,
        "file_size": photo.file_size,
        "mime_type": photo.mime_type,
        "width": photo.width,
        "height": photo.height,
        "captured_at": photo.captured_at.isoformat() if photo.captured_at else None,
        "category": photo.category.name if photo.category else None,
        "category_confidence": photo.category.confidence if photo.category else None,
        "is_favorite": photo.is_favorite,
        "is_deleted": photo.is_deleted,
        "deleted_at": photo.deleted_at.isoformat() if photo.deleted_at else None,
        "blur_score": photo.blur_score,
        "quality_score": photo.quality_score,
        "dominant_colors": photo.dominant_colors,
        "latitude": photo.latitude,
        "longitude": photo.longitude,
        "ocr_text": photo.ocr_text.extracted_text if photo.ocr_text else None,
        "status": photo.status,
        "error_message": photo.error_message,
        "created_at": photo.created_at.isoformat(),
        "faces": [
            {
                "id": str(f.id),
                "person_id": str(f.person_id) if f.person_id else None,
                "box": [f.box_x1, f.box_y1, f.box_x2, f.box_y2]
            }
            for f in faces
        ]
    }

@router.get("/{photo_id}/file")
def get_photo_file(photo_id: str, db: Session = Depends(get_db)):
    """Serve the raw binary bytes of the image file."""
    repo = PhotoRepository(db)
    photo = repo.get_by_id(uuid.UUID(photo_id))
    if not photo or not os.path.exists(photo.file_path):
        raise HTTPException(status_code=404, detail="Image file not found")
        
    return FileResponse(photo.file_path, media_type=photo.mime_type or "image/jpeg")

@router.delete("/{photo_id}")
def delete_photo(photo_id: str, db: Session = Depends(get_db)):
    """Soft-delete a photo by moving it to the trash folder (setting is_deleted=True).
    If it's already in trash, purge it permanently.
    """
    repo = PhotoRepository(db)
    photo = repo.get_by_id(uuid.UUID(photo_id))
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
        
    if not photo.is_deleted:
        # Move to trash
        repo.update(photo.id, {"is_deleted": True, "deleted_at": datetime.utcnow()})
        return {"status": "trashed", "message": "Photo moved to trash"}
    else:
        # Permanent delete
        if os.path.exists(photo.file_path):
            try:
                os.remove(photo.file_path)
            except Exception as e:
                print(f"Error removing file from disk: {e}")
        repo.delete(photo.id)
        return {"status": "purged", "message": "Photo permanently deleted"}

@router.post("/{photo_id}/favorite")
def toggle_favorite(photo_id: str, db: Session = Depends(get_db)):
    """Toggle is_favorite status."""
    repo = PhotoRepository(db)
    photo = repo.get_by_id(uuid.UUID(photo_id))
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
        
    repo.update(photo.id, {"is_favorite": not photo.is_favorite})
    return {"status": "success", "is_favorite": photo.is_favorite}

@router.post("/{photo_id}/restore")
def restore_photo(photo_id: str, db: Session = Depends(get_db)):
    """Restore a soft-deleted photo back to the gallery."""
    repo = PhotoRepository(db)
    photo = repo.get_by_id(uuid.UUID(photo_id))
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
        
    repo.update(photo.id, {"is_deleted": False, "deleted_at": None})
    return {"status": "restored", "message": "Photo restored to gallery"}

@router.post("/trash/empty")
def empty_trash(db: Session = Depends(get_db)):
    """Permanently delete all photos currently inside the trash folder."""
    trashed = db.query(Photo).filter(Photo.is_deleted == True).all()
    count = 0
    repo = PhotoRepository(db)
    for p in trashed:
        if os.path.exists(p.file_path):
            try:
                os.remove(p.file_path)
            except Exception:
                pass
        repo.delete(p.id)
        count += 1
        
    return {"status": "success", "emptied_count": count}
