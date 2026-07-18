from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func
import os
import uuid
from datetime import datetime

from database.session import get_db, SessionLocal
from database.init_db import init_db
from models.models import Photo, Face, Person, Album, SyncSource, Category, OCRText
from repositories.photo_repository import PhotoRepository

# Import endpoints routers to register them under /api/
from api.endpoints import photos, search, people, duplicates, sync, albums, auth

# Initialize Database tables
try:
    init_db()
except Exception as e:
    print(f"Startup database initialization warning: {e}")

app = FastAPI(
    title="AI Photo Platform API",
    description="Production-grade photo management backend API similar to Google Photos."
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Expose APIs under /api prefix for clean frontend routing ---
app.include_router(photos.router, prefix="/api/photos", tags=["Photos"])
app.include_router(search.router, prefix="/api/search", tags=["Search"])
app.include_router(people.router, prefix="/api/people", tags=["People"])
app.include_router(duplicates.router, prefix="/api/duplicates", tags=["Duplicates"])
app.include_router(sync.router, prefix="/api/sync", tags=["Sync"])
app.include_router(albums.router, prefix="/api/albums", tags=["Albums"])
app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])

# --- Expose APIs at Root level (EXACTLY as specified in REST requirements) ---

@app.get("/")
def health_check():
    return {"status": "ok", "service": "AI Photo Management API"}

@app.post("/import/local")
def root_import_local(payload: dict, db: Session = Depends(get_db)):
    """API spec mapping: POST /import/local"""
    return sync.import_local(payload, db)

@app.post("/import/google")
def root_import_google(payload: dict, db: Session = Depends(get_db)):
    """API spec mapping: POST /import/google"""
    return sync.import_google(payload, db)

@app.get("/photos")
def root_list_photos(
    category: str = None,
    is_favorite: bool = None,
    is_deleted: bool = False,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """API spec mapping: GET /photos"""
    return photos.list_photos(category, is_favorite, is_deleted, None, None, skip, limit, db)

@app.get("/duplicates")
def root_list_duplicates(
    threshold: int = 8,
    similarity: float = 0.93,
    db: Session = Depends(get_db)
):
    """API spec mapping: GET /duplicates"""
    return duplicates.get_duplicates(threshold, similarity, db)

@app.get("/documents")
def root_list_documents(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """API spec mapping: GET /documents. Returns all files classified as document-related or containing OCR text."""
    query = db.query(Photo).filter(
        Photo.is_deleted == False,
        Photo.status == "PROCESSED"
    ).outerjoin(Category).outerjoin(OCRText).filter(
        (Category.name.in_(["Documents", "Receipts", "Prescriptions"])) | (OCRText.extracted_text.isnot(None))
    )
    total = query.count()
    items = query.order_by(Photo.captured_at.desc()).offset(skip).limit(limit).all()
    
    return {
        "total": total,
        "items": [
            {
                "id": str(p.id),
                "file_name": p.file_name,
                "category": p.category.name if p.category else None,
                "captured_at": p.captured_at.isoformat() if p.captured_at else None,
                "ocr_text_preview": p.ocr_text.extracted_text[:150] + "..." if p.ocr_text and len(p.ocr_text.extracted_text) > 150 else (p.ocr_text.extracted_text if p.ocr_text else None)
            }
            for p in items
        ]
    }

@app.get("/people")
def root_list_people(db: Session = Depends(get_db)):
    """API spec mapping: GET /people"""
    return people.list_people(db)

@app.get("/search")
def root_search_photos(
    q: str = Query(None),
    color: str = Query(None),
    limit: int = 24,
    skip: int = 0,
    db: Session = Depends(get_db)
):
    """API spec mapping: GET /search"""
    return search.search_photos(q, color, limit, skip, db)

@app.delete("/duplicate")
def root_delete_duplicate(
    photo_id: str = Query(..., description="ID of photo to soft-delete (move to trash)"),
    db: Session = Depends(get_db)
):
    """API spec mapping: DELETE /duplicate. Moves the selected photo to trash."""
    repo = PhotoRepository(db)
    photo = repo.get_by_id(uuid.UUID(photo_id))
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
        
    repo.update(photo.id, {"is_deleted": True, "deleted_at": datetime.utcnow()})
    return {"status": "success", "message": "Photo moved to trash"}

@app.get("/timeline")
def root_get_timeline(
    view_mode: str = Query("day", description="'year' | 'month' | 'day'"),
    db: Session = Depends(get_db)
):
    """API spec mapping: GET /timeline"""
    repo = PhotoRepository(db)
    return repo.get_timeline(view_mode=view_mode)

@app.get("/stats")
def root_get_stats(db: Session = Depends(get_db)):
    """API spec mapping: GET /stats. Returns dashboard statistics."""
    total_photos = db.query(Photo).filter(Photo.is_deleted == False).count()
    trashed_photos = db.query(Photo).filter(Photo.is_deleted == True).count()
    total_size = db.query(func.sum(Photo.file_size)).filter(Photo.is_deleted == False).scalar() or 0
    people_count = db.query(Person).count()
    
    # Document types
    doc_count = db.query(Photo).join(Category).filter(Category.name == "Documents", Photo.is_deleted == False).count()
    receipt_count = db.query(Photo).join(Category).filter(Category.name == "Receipts", Photo.is_deleted == False).count()
    pet_count = db.query(Photo).join(Category).filter(Category.name == "Pets", Photo.is_deleted == False).count()
    travel_count = db.query(Photo).join(Category).filter(Category.name == "Travel", Photo.is_deleted == False).count()
    
    # Duplicates count (exact SHA256 matches)
    subquery = (
        db.query(Photo.sha256)
        .filter(Photo.sha256.isnot(None), Photo.is_deleted == False)
        .group_by(Photo.sha256)
        .having(func.count(Photo.id) > 1)
        .subquery()
    )
    exact_duplicates = db.query(Photo).filter(Photo.sha256.in_(subquery), Photo.is_deleted == False).count()

    # Recently imported (top 5 processed photos)
    recent = (
        db.query(Photo)
        .filter(Photo.status == "PROCESSED", Photo.is_deleted == False)
        .order_by(Photo.created_at.desc())
        .limit(5)
        .all()
    )
    
    return {
        "total_images": total_photos,
        "trash_images": trashed_photos,
        "storage_used_bytes": total_size,
        "people_count": people_count,
        "document_count": doc_count,
        "receipt_count": receipt_count,
        "pet_count": pet_count,
        "travel_count": travel_count,
        "exact_duplicates_count": exact_duplicates,
        "recently_imported": [
            {
                "id": str(p.id),
                "file_name": p.file_name,
                "category": p.category.name if p.category else None,
                "created_at": p.created_at.isoformat()
            }
            for p in recent
        ]
    }

@app.get("/categories")
@app.get("/api/categories")
def root_get_categories(db: Session = Depends(get_db)):
    """API spec mapping: GET /categories. Exposes counts of photos grouped by category name."""
    results = (
        db.query(Category.name, func.count(Category.id))
        .group_by(Category.name)
        .all()
    )
    return {cat: count for cat, count in results}

@app.delete("/photo/{photo_id}")
@app.delete("/api/photo/{photo_id}")
def root_delete_photo_by_id(photo_id: str, db: Session = Depends(get_db)):
    """API spec mapping: DELETE /photo/{id}. Soft-deletes photo or purges if already trashed."""
    repo = PhotoRepository(db)
    photo = repo.get_by_id(uuid.UUID(photo_id))
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
        
    if not photo.is_deleted:
        repo.update(photo.id, {"is_deleted": True, "deleted_at": datetime.utcnow()})
        return {"status": "success", "message": "Photo moved to trash"}
    else:
        if os.path.exists(photo.file_path):
            try:
                os.remove(photo.file_path)
            except Exception as e:
                print(f"Error purging file: {e}")
        repo.delete(photo.id)
        return {"status": "success", "message": "Photo permanently deleted"}
