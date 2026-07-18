import uuid
from datetime import datetime
from sqlalchemy import func, desc, text
from sqlalchemy.orm import Session
from models.models import Photo, Face, photo_albums, Album, Category, Embedding, OCRText
from database.session import DATABASE_URL

class PhotoRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, photo_id: uuid.UUID) -> Photo:
        return self.db.query(Photo).filter(Photo.id == photo_id).first()

    def get_by_path(self, file_path: str) -> Photo:
        return self.db.query(Photo).filter(Photo.file_path == file_path).first()

    def create(self, photo: Photo) -> Photo:
        self.db.add(photo)
        self.db.commit()
        self.db.refresh(photo)
        return photo

    def update(self, photo_id: uuid.UUID, data: dict) -> Photo:
        photo = self.get_by_id(photo_id)
        if photo:
            for key, val in data.items():
                if hasattr(photo, key):
                    setattr(photo, key, val)
            photo.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(photo)
        return photo

    def delete(self, photo_id: uuid.UUID) -> bool:
        photo = self.get_by_id(photo_id)
        if photo:
            self.db.delete(photo)
            self.db.commit()
            return True
        return False

    def list_photos(self, filters: dict, skip: int = 0, limit: int = 100) -> tuple:
        """List photos with dynamic filters including joining on the Category table."""
        query = self.db.query(Photo)
        
        # Join Category table if category filter is active
        if "category" in filters and filters["category"]:
            query = query.join(Category).filter(Category.name == filters["category"])
            
        if "is_favorite" in filters:
            query = query.filter(Photo.is_favorite == filters["is_favorite"])
        if "is_deleted" in filters:
            query = query.filter(Photo.is_deleted == filters["is_deleted"])
        if "status" in filters and filters["status"]:
            query = query.filter(Photo.status == filters["status"])
        if "storage_type" in filters and filters["storage_type"]:
            query = query.filter(Photo.storage_type == filters["storage_type"])
            
        total = query.count()
        items = (
            query.order_by(desc(Photo.captured_at), desc(Photo.created_at))
            .offset(skip)
            .limit(limit)
            .all()
        )
        return total, items

    def get_timeline(self, view_mode: str = "day") -> list:
        """Retrieve aggregated timeline of photos."""
        query = self.db.query(Photo).filter(Photo.status == "PROCESSED", Photo.is_deleted == False)
        
        if DATABASE_URL.startswith("sqlite"):
            if view_mode == "year":
                date_func = func.strftime("%Y", Photo.captured_at)
            elif view_mode == "month":
                date_func = func.strftime("%Y-%m", Photo.captured_at)
            else:
                date_func = func.strftime("%Y-%m-%d", Photo.captured_at)
        else:
            if view_mode == "year":
                date_func = func.to_char(Photo.captured_at, "YYYY")
            elif view_mode == "month":
                date_func = func.to_char(Photo.captured_at, "YYYY-MM")
            else:
                date_func = func.to_char(Photo.captured_at, "YYYY-MM-DD")

        results = (
            self.db.query(date_func.label("date_label"), func.count(Photo.id).label("count"))
            .filter(Photo.captured_at.isnot(None))
            .group_by(text("date_label"))
            .order_by(desc(text("date_label")))
            .all()
        )
        
        timeline = []
        for label, count in results:
            if not label:
                continue
            cover = (
                self.db.query(Photo)
                .filter(Photo.status == "PROCESSED", Photo.is_deleted == False)
                .filter(func.coalesce(date_func, "") == label)
                .order_by(desc(Photo.captured_at))
                .first()
            )
            timeline.append({
                "date_label": label,
                "count": count,
                "cover_photo_id": str(cover.id) if cover else None
            })
            
        return timeline
