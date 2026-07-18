import uuid
from sqlalchemy.orm import Session
from models.models import Album, Photo, photo_albums

class AlbumRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, album_id: uuid.UUID) -> Album:
        return self.db.query(Album).filter(Album.id == album_id).first()

    def list_albums(self) -> list:
        return self.db.query(Album).order_by(Album.created_at.desc()).all()

    def create(self, name: str, description: str = None, is_smart: bool = False, smart_query: str = None) -> Album:
        album = Album(
            id=uuid.uuid4(),
            name=name,
            description=description,
            is_smart=is_smart,
            smart_query=smart_query
        )
        self.db.add(album)
        self.db.commit()
        self.db.refresh(album)
        return album

    def delete(self, album_id: uuid.UUID) -> bool:
        album = self.get_by_id(album_id)
        if album:
            self.db.delete(album)
            self.db.commit()
            return True
        return False

    def add_photo(self, album_id: uuid.UUID, photo_id: uuid.UUID) -> bool:
        """Add a photo to a standard manual album."""
        album = self.get_by_id(album_id)
        photo = self.db.query(Photo).filter(Photo.id == photo_id).first()
        
        if album and photo and not album.is_smart:
            if photo not in album.photos:
                album.photos.append(photo)
                self.db.commit()
                return True
        return False

    def remove_photo(self, album_id: uuid.UUID, photo_id: uuid.UUID) -> bool:
        """Remove a photo from a standard manual album."""
        album = self.get_by_id(album_id)
        photo = self.db.query(Photo).filter(Photo.id == photo_id).first()
        
        if album and photo and not album.is_smart:
            if photo in album.photos:
                album.photos.remove(photo)
                self.db.commit()
                return True
        return False

    def get_album_photos(self, album_id: uuid.UUID, search_callback=None) -> list:
        """Get photos inside an album.
        If it's a smart album, we run the search_callback with the smart_query.
        """
        album = self.get_by_id(album_id)
        if not album:
            return []
            
        if album.is_smart:
            if search_callback and album.smart_query:
                # Execute semantic search query to dynamically fetch matching photos
                search_results = search_callback(album.smart_query, limit=100)
                matched_photo_ids = [uuid.UUID(p["id"]) for p in search_results.get("items", [])]
                
                # Fetch matching photos from DB that are not deleted
                return (
                    self.db.query(Photo)
                    .filter(Photo.id.in_(matched_photo_ids), Photo.is_deleted == False)
                    .order_by(Photo.captured_at.desc().nullslast())
                    .all()
                )
            return []
            
        # Manual Album: retrieve associated photos that are not deleted
        return (
            self.db.query(Photo)
            .join(photo_albums)
            .filter(photo_albums.c.album_id == album_id, Photo.is_deleted == False)
            .order_by(Photo.captured_at.desc().nullslast())
            .all()
        )
