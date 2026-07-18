import uuid
from datetime import datetime
from sqlalchemy.orm import Session
from models.models import Photo, Duplicate, Category

class DuplicateService:
    @staticmethod
    def get_duplicates_report(db: Session, threshold: int = 8, similarity_threshold: float = 0.93) -> dict:
        """Fetch duplicate groups directly from the normalized duplicates table."""
        # 1. Fetch exact duplicates from the database
        exact_entries = db.query(Duplicate).filter(Duplicate.type == "exact").all()
        
        # Group duplicates by primary_photo_id
        exact_map = {}
        for entry in exact_entries:
            primary = db.query(Photo).filter(Photo.id == entry.primary_photo_id, Photo.is_deleted == False).first()
            duplicate = db.query(Photo).filter(Photo.id == entry.duplicate_photo_id, Photo.is_deleted == False).first()
            if primary and duplicate:
                exact_map.setdefault(entry.primary_photo_id, [primary]).append(duplicate)
                
        exact_groups = []
        for primary_id, photo_list in exact_map.items():
            # De-duplicate photo list just in case
            unique_list = {p.id: p for p in photo_list}.values()
            if len(unique_list) > 1:
                exact_groups.append({
                    "type": "exact",
                    "hash": primary_id.hex[:16], # use primary ID as dummy hash ref
                    "photos": [DuplicateService._photo_to_dict(p, db) for p in unique_list]
                })

        # 2. Fetch near duplicates from the database
        near_entries = db.query(Duplicate).filter(Duplicate.type == "near").all()
        
        near_map = {}
        for entry in near_entries:
            primary = db.query(Photo).filter(Photo.id == entry.primary_photo_id, Photo.is_deleted == False).first()
            duplicate = db.query(Photo).filter(Photo.id == entry.duplicate_photo_id, Photo.is_deleted == False).first()
            if primary and duplicate:
                near_map.setdefault(entry.primary_photo_id, [primary]).append(duplicate)
                
        near_groups = []
        for primary_id, photo_list in near_map.items():
            unique_list = {p.id: p for p in photo_list}.values()
            if len(unique_list) > 1:
                near_groups.append({
                    "type": "near",
                    "primary_id": str(primary_id),
                    "photos": [DuplicateService._photo_to_dict(p, db) for p in unique_list]
                })

        return {
            "exact": exact_groups,
            "near": near_groups
        }

    @staticmethod
    def resolve_duplicate_group(db: Session, photo_ids: list, strategy: str) -> dict:
        """Resolve a duplicate group using the specified strategy."""
        uuids = [uuid.UUID(pid) for pid in photo_ids]
        photos = db.query(Photo).filter(Photo.id.in_(uuids)).all()
        
        if len(photos) <= 1:
            return {"status": "skipped", "message": "Group must contain at least 2 photos"}
            
        keep_photo = None
        
        if strategy == "keep_best_quality":
            sorted_photos = sorted(
                photos, 
                key=lambda p: (p.quality_score or 0.0, p.blur_score or 0.0), 
                reverse=True
            )
            keep_photo = sorted_photos[0]
            
        elif strategy == "keep_newest":
            sorted_photos = sorted(
                photos, 
                key=lambda p: p.captured_at or p.created_at, 
                reverse=True
            )
            keep_photo = sorted_photos[0]
            
        elif strategy == "keep_oldest":
            sorted_photos = sorted(
                photos, 
                key=lambda p: p.captured_at or p.created_at
            )
            keep_photo = sorted_photos[0]
            
        else: # Default: delete_all_but_one
            keep_photo = photos[0]
            
        # Trash all other photos in the group
        trashed_count = 0
        now = datetime.utcnow()
        for p in photos:
            if p.id != keep_photo.id:
                p.is_deleted = True
                p.deleted_at = now
                trashed_count += 1
                
        db.commit()
        return {
            "status": "success",
            "kept_photo_id": str(keep_photo.id),
            "trashed_count": trashed_count
        }

    @staticmethod
    def _photo_to_dict(p: Photo, db: Session) -> dict:
        # Load category name from the Category table join
        category_name = None
        if p.category:
            category_name = p.category.name
            
        return {
            "id": str(p.id),
            "file_name": p.file_name,
            "file_size": p.file_size,
            "mime_type": p.mime_type,
            "width": p.width,
            "height": p.height,
            "captured_at": p.captured_at.isoformat() if p.captured_at else None,
            "storage_type": p.storage_type,
            "quality_score": p.quality_score,
            "blur_score": p.blur_score,
            "category": category_name
        }
