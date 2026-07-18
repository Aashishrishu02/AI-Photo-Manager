import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, BigInteger, Float, DateTime, Boolean, ForeignKey, Table, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.types import TypeDecorator, JSON

from database.session import Base, DATABASE_URL

# Custom type for SQLite compatibility
class SQLiteVector(TypeDecorator):
    impl = JSON
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return value

    def process_result_value(self, value, dialect):
        return value

# Determine Vector Type depending on database dialect
if DATABASE_URL.startswith("sqlite"):
    def Vector(dim):
        return SQLiteVector()
else:
    from pgvector.sqlalchemy import Vector

# Junction Table for Photos and Albums
photo_albums = Table(
    "photo_albums",
    Base.metadata,
    Column("photo_id", UUID(as_uuid=True), ForeignKey("photos.id", ondelete="CASCADE"), primary_key=True),
    Column("album_id", UUID(as_uuid=True), ForeignKey("albums.id", ondelete="CASCADE"), primary_key=True)
)

class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=True)
    google_token = Column(Text, nullable=True) # Serialized token dictionary
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    photos = relationship("Photo", back_populates="user", cascade="all, delete-orphan")

class SyncSource(Base):
    __tablename__ = "sync_sources"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    type = Column(String, nullable=False)  # 'LOCAL_DIR', 'GOOGLE_PHOTOS'
    path_or_account = Column(String, nullable=False)
    last_sync_at = Column(DateTime, nullable=True)
    status = Column(String, default="IDLE")  # 'IDLE', 'SYNCING', 'FAILED'
    created_at = Column(DateTime, default=datetime.utcnow)

class Photo(Base):
    __tablename__ = "photos"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    storage_type = Column(String, nullable=False)  # 'LOCAL', 'GOOGLE_PHOTOS'
    file_path = Column(String, nullable=False, unique=True)
    file_name = Column(String, nullable=False)
    file_size = Column(BigInteger, nullable=False)
    mime_type = Column(String, nullable=True)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    captured_at = Column(DateTime, nullable=True)
    
    sha256 = Column(String, index=True, nullable=True)
    phash = Column(String, index=True, nullable=True)
    
    # Extra features: favorite & trash
    is_favorite = Column(Boolean, default=False, index=True)
    is_deleted = Column(Boolean, default=False, index=True)
    deleted_at = Column(DateTime, nullable=True)
    
    # Quality & dominant colors
    blur_score = Column(Float, nullable=True)
    quality_score = Column(Float, nullable=True)
    
    # Store dominant colors as JSON (list of hex codes)
    dominant_colors = Column(JSON, nullable=True)
    
    # Location (GPS)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    
    status = Column(String, default="PENDING", index=True)  # 'PENDING', 'PROCESSING', 'PROCESSED', 'FAILED'
    error_message = Column(String, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="photos")
    faces = relationship("Face", back_populates="photo", cascade="all, delete-orphan")
    albums = relationship("Album", secondary=photo_albums, back_populates="photos")
    
    # Normalized Relationships (uselist=False for one-to-one mapping)
    embedding = relationship("Embedding", back_populates="photo", uselist=False, cascade="all, delete-orphan")
    category = relationship("Category", back_populates="photo", uselist=False, cascade="all, delete-orphan")
    ocr_text = relationship("OCRText", back_populates="photo", uselist=False, cascade="all, delete-orphan")

class Embedding(Base):
    __tablename__ = "embeddings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    photo_id = Column(UUID(as_uuid=True), ForeignKey("photos.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    
    # 512-dimensional vector embedding for CLIP
    clip_embedding = Column(Vector(512), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    photo = relationship("Photo", back_populates="embedding")

class Category(Base):
    __tablename__ = "categories"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    photo_id = Column(UUID(as_uuid=True), ForeignKey("photos.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    name = Column(String, index=True, nullable=False)
    confidence = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    photo = relationship("Photo", back_populates="category")

class OCRText(Base):
    __tablename__ = "ocr_texts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    photo_id = Column(UUID(as_uuid=True), ForeignKey("photos.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    extracted_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    photo = relationship("Photo", back_populates="ocr_text")

class Duplicate(Base):
    __tablename__ = "duplicates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    primary_photo_id = Column(UUID(as_uuid=True), ForeignKey("photos.id", ondelete="CASCADE"), nullable=False, index=True)
    duplicate_photo_id = Column(UUID(as_uuid=True), ForeignKey("photos.id", ondelete="CASCADE"), nullable=False, index=True)
    type = Column(String, nullable=False) # 'exact' | 'near'
    similarity_score = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Face(Base):
    __tablename__ = "faces"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    photo_id = Column(UUID(as_uuid=True), ForeignKey("photos.id", ondelete="CASCADE"), nullable=False)
    person_id = Column(UUID(as_uuid=True), ForeignKey("people.id", ondelete="SET NULL"), nullable=True)
    
    # 512-dimensional face embedding
    embedding = Column(Vector(512), nullable=False)
    
    # Normalized bounding box coordinates (0.0 to 1.0)
    box_x1 = Column(Float, nullable=False)
    box_y1 = Column(Float, nullable=False)
    box_x2 = Column(Float, nullable=False)
    box_y2 = Column(Float, nullable=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    photo = relationship("Photo", back_populates="faces")
    person = relationship("Person", back_populates="faces")

class Person(Base):
    __tablename__ = "people"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    is_hidden = Column(Boolean, default=False)
    cover_face_id = Column(UUID(as_uuid=True), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    faces = relationship("Face", back_populates="person")

class Album(Base):
    __tablename__ = "albums"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    is_smart = Column(Boolean, default=False)
    smart_query = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    photos = relationship("Photo", secondary=photo_albums, back_populates="albums")
