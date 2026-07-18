import uuid
from sqlalchemy.orm import Session
from models.models import Person, Face, Photo

class PeopleRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_person_by_id(self, person_id: uuid.UUID) -> Person:
        return self.db.query(Person).filter(Person.id == person_id).first()

    def list_people(self, include_hidden: bool = False) -> list:
        query = self.db.query(Person)
        if not include_hidden:
            query = query.filter(Person.is_hidden == False)
        return query.all()

    def create_person(self, name: str, cover_face_id: uuid.UUID = None) -> Person:
        person = Person(
            id=uuid.uuid4(),
            name=name,
            cover_face_id=cover_face_id,
            is_hidden=False
        )
        self.db.add(person)
        self.db.commit()
        self.db.refresh(person)
        return person

    def update_person(self, person_id: uuid.UUID, data: dict) -> Person:
        person = self.get_person_by_id(person_id)
        if person:
            for key, val in data.items():
                if hasattr(person, key):
                    setattr(person, key, val)
            self.db.commit()
            self.db.refresh(person)
        return person

    def delete_person(self, person_id: uuid.UUID) -> bool:
        """Delete a person. Associated faces will be set to NULL (unassigned)."""
        person = self.get_person_by_id(person_id)
        if person:
            # Set person_id of associated faces to NULL
            self.db.query(Face).filter(Face.person_id == person_id).update({"person_id": None})
            self.db.delete(person)
            self.db.commit()
            return True
        return False

    def merge_people(self, source_id: uuid.UUID, target_id: uuid.UUID) -> Person:
        """Merge source person into target person. Updates all associated faces."""
        source_person = self.get_person_by_id(source_id)
        target_person = self.get_person_by_id(target_id)
        
        if not source_person or not target_person:
            raise ValueError("Source or Target person not found.")
            
        # Re-associate all faces from source to target
        self.db.query(Face).filter(Face.person_id == source_id).update({"person_id": target_id})
        
        # Delete source person
        self.db.delete(source_person)
        self.db.commit()
        self.db.refresh(target_person)
        return target_person

    def get_person_photos(self, person_id: uuid.UUID, skip: int = 0, limit: int = 100) -> list:
        """Get all photos that contain faces belonging to the specified person."""
        photos = (
            self.db.query(Photo)
            .join(Face, Photo.id == Face.photo_id)
            .filter(Face.person_id == person_id, Photo.is_deleted == False)
            .distinct()
            .order_by(Photo.captured_at.desc().nullslast())
            .offset(skip)
            .limit(limit)
            .all()
        )
        return photos
