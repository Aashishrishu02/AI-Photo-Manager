import io
import uuid
import os
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from PIL import Image

from database.session import get_db
from models.models import Person, Face, Photo
from repositories.people_repository import PeopleRepository

router = APIRouter()

@router.get("")
def list_people(db: Session = Depends(get_db)):
    """Retrieve list of all clustered people with face counts and cover image mappings."""
    repo = PeopleRepository(db)
    people = repo.list_people(include_hidden=False)
    results = []
    
    for p in people:
        face_count = db.query(Face).filter(Face.person_id == p.id).count()
        if face_count > 0: # Only list people with active face matches
            results.append({
                "id": str(p.id),
                "name": p.name,
                "face_count": face_count,
                "cover_face_id": str(p.cover_face_id) if p.cover_face_id else None
            })
            
    results.sort(key=lambda x: (not x["name"].startswith("Person #"), x["face_count"]), reverse=True)
    return results

@router.get("/{person_id}")
def get_person(person_id: str, db: Session = Depends(get_db)):
    """Get single person details."""
    repo = PeopleRepository(db)
    person = repo.get_person_by_id(uuid.UUID(person_id))
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")
        
    face_count = db.query(Face).filter(Face.person_id == person.id).count()
    return {
        "id": str(person.id),
        "name": person.name,
        "is_hidden": person.is_hidden,
        "face_count": face_count,
        "cover_face_id": str(person.cover_face_id) if person.cover_face_id else None
    }

@router.put("/{person_id}")
def update_person(person_id: str, payload: dict, db: Session = Depends(get_db)):
    """Rename or modify a person's configuration."""
    repo = PeopleRepository(db)
    p_id = uuid.UUID(person_id)
    
    update_data = {}
    if "name" in payload:
        update_data["name"] = payload["name"]
    if "is_hidden" in payload:
        update_data["is_hidden"] = payload["is_hidden"]
    if "cover_face_id" in payload:
        update_data["cover_face_id"] = uuid.UUID(payload["cover_face_id"])
        
    person = repo.update_person(p_id, update_data)
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")
        
    return {"status": "success", "message": "Person updated"}

@router.delete("/{person_id}")
def delete_person(person_id: str, db: Session = Depends(get_db)):
    """Remove a person. Associated faces will be set to NULL (unassigned)."""
    repo = PeopleRepository(db)
    success = repo.delete_person(uuid.UUID(person_id))
    if not success:
        raise HTTPException(status_code=404, detail="Person not found")
    return {"status": "success", "message": "Person deleted"}

@router.post("/merge")
def merge_people(payload: dict, db: Session = Depends(get_db)):
    """Merge source person into target person, updating all face labels."""
    source_id_str = payload.get("source_person_id")
    target_id_str = payload.get("target_person_id")
    
    if not source_id_str or not target_id_str:
        raise HTTPException(status_code=400, detail="Missing source_person_id or target_person_id")
        
    try:
        repo = PeopleRepository(db)
        target = repo.merge_people(uuid.UUID(source_id_str), uuid.UUID(target_id_str))
        return {
            "status": "success", 
            "message": "People merged successfully",
            "target_id": str(target.id),
            "target_name": target.name
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/{person_id}/photos")
def get_person_photos(
    person_id: str,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Retrieve all photos containing the selected person's face."""
    repo = PeopleRepository(db)
    photos = repo.get_person_photos(uuid.UUID(person_id), skip, limit)
    
    return [
        {
            "id": str(p.id),
            "file_name": p.file_name,
            "mime_type": p.mime_type,
            "captured_at": p.captured_at.isoformat() if p.captured_at else None,
            "category": p.category,
            "status": p.status
        }
        for p in photos
    ]

@router.get("/faces/{face_id}/thumbnail")
def get_face_thumbnail(face_id: str, db: Session = Depends(get_db)):
    """Generate and return a cropped square thumbnail of a specific face box region."""
    f_id = uuid.UUID(face_id)
    face = db.query(Face).filter(Face.id == f_id).first()
    if not face:
        raise HTTPException(status_code=404, detail="Face not found")
        
    photo = db.query(Photo).filter(Photo.id == face.photo_id).first()
    if not photo or not os.path.exists(photo.file_path):
        raise HTTPException(status_code=404, detail="Photo file not found")
        
    try:
        with Image.open(photo.file_path) as img:
            width, height = img.size
            x1 = int(face.box_x1 * width)
            y1 = int(face.box_y1 * height)
            x2 = int(face.box_x2 * width)
            y2 = int(face.box_y2 * height)
            
            # Apply padding margin around the face
            fw = x2 - x1
            fh = y2 - y1
            margin_x = int(fw * 0.15)
            margin_y = int(fh * 0.15)
            
            cx1 = max(0, x1 - margin_x)
            cy1 = max(0, y1 - margin_y)
            cx2 = min(width, x2 + margin_x)
            cy2 = min(height, y2 + margin_y)
            
            cropped = img.crop((cx1, cy1, cx2, cy2))
            cropped = cropped.resize((200, 200), Image.Resampling.LANCZOS)
            
            buf = io.BytesIO()
            cropped.save(buf, format="JPEG", quality=90)
            buf.seek(0)
            
            return StreamingResponse(buf, media_type="image/jpeg")
    except Exception as e:
        print(f"Error serving face thumbnail: {e}")
        raise HTTPException(status_code=500, detail="Failed to render face thumbnail")
