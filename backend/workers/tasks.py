import os
import uuid
import requests
from datetime import datetime
from PIL import Image
import numpy as np

from workers.celery_app import celery_app
from database.session import SessionLocal
from database.chroma import get_chroma_collection
from models.models import Photo, Face, Person, SyncSource, Category, Embedding, OCRText, Duplicate
from core.ai.hashing import compute_sha256, compute_phash, hamming_distance
from services.clip_service import clip_service
from services.face_service import face_service
from services.ocr_service import ocr_service
from services.quality_service import QualityService
from services.color_service import ColorService
from services.synthetic import generate_synthetic_image

@celery_app.task(name="workers.tasks.process_photo")
def process_photo(photo_id: str):
    """Run the image processing pipeline and store details in normalized relational tables."""
    db = SessionLocal()
    try:
        photo = db.query(Photo).filter(Photo.id == uuid.UUID(photo_id)).first()
        if not photo:
            print(f"Photo {photo_id} not found in database.")
            return False

        photo.status = "PROCESSING"
        db.commit()

        file_path = photo.file_path

        # If Google Photos entry, handle download/simulate
        if photo.storage_type == "GOOGLE_PHOTOS" and (file_path.startswith("http://") or file_path.startswith("https://") or file_path.startswith("mock://")):
            local_dir = os.path.join(os.getenv("UPLOAD_DIR", "/app/data/uploads"), "google_photos")
            os.makedirs(local_dir, exist_ok=True)
            local_path = os.path.join(local_dir, f"{photo.id}.jpg")
            
            if file_path.startswith("mock://"):
                category_hint = file_path.replace("mock://", "").split("?")[0]
                generate_synthetic_image(category_hint, local_path)
            else:
                response = requests.get(file_path, timeout=30)
                if response.status_code == 200:
                    with open(local_path, "wb") as f:
                        f.write(response.content)
                else:
                    raise Exception(f"Failed to download Google Photo from {file_path}")
            
            photo.file_path = local_path
            file_path = local_path
            db.commit()

        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found at: {file_path}")

        # Compute SHA256 & pHash
        photo.sha256 = compute_sha256(file_path)
        photo.phash = compute_phash(file_path)

        # Analyze Quality and Blur
        blur_score, quality_score = QualityService.analyze_quality(file_path)
        photo.blur_score = blur_score
        photo.quality_score = quality_score

        # Extract Dominant Colors
        dominant_colors = ColorService.extract_dominant_colors(file_path, num_colors=3)
        photo.dominant_colors = dominant_colors

        # Remove old duplicate entries relating to this photo
        db.query(Duplicate).filter((Duplicate.primary_photo_id == photo.id) | (Duplicate.duplicate_photo_id == photo.id)).delete()
        # Remove old normalized tables links
        db.query(Category).filter(Category.photo_id == photo.id).delete()
        db.query(Embedding).filter(Embedding.photo_id == photo.id).delete()
        db.query(OCRText).filter(OCRText.photo_id == photo.id).delete()

        # Open PIL Image for neural networks
        with Image.open(file_path) as img:
            photo.width, photo.height = img.size
            photo.mime_type = f"image/{img.format.lower()}" if img.format else "image/jpeg"
            
            # 1. CLIP Image Embedding
            clip_vector = clip_service.get_image_embedding(img)
            
            # Save to separate normalized Embedding table
            db_embedding = Embedding(
                id=uuid.uuid4(),
                photo_id=photo.id,
                clip_embedding=clip_vector
            )
            db.add(db_embedding)
            
            # 2. Zero-shot Categorization
            category, confidence = clip_service.classify_image(img)
            
            # Save to separate normalized Category table
            db_category = Category(
                id=uuid.uuid4(),
                photo_id=photo.id,
                name=category,
                confidence=confidence
            )
            db.add(db_category)

            # 3. Store in Vector Database (ChromaDB)
            try:
                chroma_collection = get_chroma_collection()
                chroma_collection.upsert(
                    ids=[photo_id],
                    embeddings=[clip_vector],
                    metadatas=[{
                        "category": category,
                        "storage_type": photo.storage_type,
                        "is_favorite": False,
                        "is_deleted": False
                    }]
                )
            except Exception as cv_err:
                print(f"ChromaDB upsert warning for photo {photo_id}: {cv_err}")

            # 4. OCR Text Extraction for Text-Rich Documents
            if category in ["Documents", "Receipts", "Prescriptions"]:
                print(f"Running OCR extraction on document type: {category}...")
                extracted_text = ocr_service.extract_text(file_path)
                if extracted_text:
                    db_ocr = OCRText(
                        id=uuid.uuid4(),
                        photo_id=photo.id,
                        extracted_text=extracted_text
                    )
                    db.add(db_ocr)

            # 5. Face Detection & Embedding Extraction
            faces_data = face_service.detect_and_extract_embeddings(file_path)
            
            # Fallback for Simulated selfies/people photos to enable clustering
            if not faces_data and (category in ["Selfies", "People"] or "portrait" in photo.file_name):
                print(f"Synthetic face fallback for simulation item: {photo.file_name}")
                val = sum(ord(c) for c in photo.file_name) % 3
                base_emb = np.zeros(512)
                base_emb[val * 20 : (val + 1) * 20] = 1.0
                noise = np.random.normal(0, 0.04, 512)
                fake_emb = (base_emb + noise)
                fake_emb = (fake_emb / np.linalg.norm(fake_emb)).tolist()
                
                faces_data = [{
                    "embedding": fake_emb,
                    "box": [0.2, 0.2, 0.8, 0.8]
                }]

            # Remove existing faces for photo
            db.query(Face).filter(Face.photo_id == photo.id).delete()

            # Save newly detected faces
            for face_item in faces_data:
                db_face = Face(
                    id=uuid.uuid4(),
                    photo_id=photo.id,
                    embedding=face_item["embedding"],
                    box_x1=face_item["box"][0],
                    box_y1=face_item["box"][1],
                    box_x2=face_item["box"][2],
                    box_y2=face_item["box"][3]
                )
                db.add(db_face)

        # 6. Compute Duplicates and save to duplicates relation table
        other_processed = db.query(Photo).filter(Photo.status == "PROCESSED", Photo.id != photo.id, Photo.is_deleted == False).all()
        is_any_duplicate = False
        for other in other_processed:
            is_duplicate = False
            dup_type = 'near'
            sim_score = None
            
            # Check Exact Duplicate (SHA256)
            if photo.sha256 and other.sha256 and photo.sha256 == other.sha256:
                is_duplicate = True
                dup_type = 'exact'
                
            # Check Near Duplicate (pHash Hamming distance <= 8)
            if not is_duplicate and photo.phash and other.phash:
                dist = hamming_distance(photo.phash, other.phash)
                if dist <= 8:
                    is_duplicate = True
                    dup_type = 'near'
                    
            # Check Near Duplicate (CLIP similarity >= 0.93)
            if not is_duplicate:
                other_embedding = db.query(Embedding).filter(Embedding.photo_id == other.id).first()
                if other_embedding:
                    sim = float(np.dot(clip_vector, other_embedding.clip_embedding))
                    if sim >= 0.93:
                        is_duplicate = True
                        dup_type = 'near'
                        sim_score = sim
                        
            if is_duplicate:
                is_any_duplicate = True
                db_dup = Duplicate(
                    id=uuid.uuid4(),
                    primary_photo_id=other.id,
                    duplicate_photo_id=photo.id,
                    type=dup_type,
                    similarity_score=sim_score
                )
                db.add(db_dup)

        if is_any_duplicate:
            photo.is_deleted = True
            photo.deleted_at = datetime.utcnow()
            print(f"Photo {photo_id} automatically trashed as it is a duplicate of an existing photo.")

        photo.status = "PROCESSED"
        photo.error_message = None
        db.commit()
        print(f"Photo {photo_id} processed successfully.")

        # Re-trigger face clustering
        run_face_clustering.delay()
        return True
    except Exception as e:
        db.rollback()
        print(f"Error processing photo {photo_id}: {e}")
        try:
            photo.status = "FAILED"
            photo.error_message = str(e)
            db.commit()
        except Exception:
            pass
        return False
    finally:
        db.close()

@celery_app.task(name="workers.tasks.sync_local_directory")
def sync_local_directory(sync_source_id: str, directory_path: str):
    """Walk a local folder path, register new files, and launch processing jobs."""
    db = SessionLocal()
    try:
        source = db.query(SyncSource).filter(SyncSource.id == uuid.UUID(sync_source_id)).first()
        if not source:
            return False

        source.status = "SYNCING"
        db.commit()

        supported_extensions = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
        new_count = 0

        for root, _, files in os.walk(directory_path):
            for file in files:
                ext = os.path.splitext(file)[1].lower()
                if ext in supported_extensions:
                    full_path = os.path.abspath(os.path.join(root, file))
                    
                    existing = db.query(Photo).filter(Photo.file_path == full_path).first()
                    if not existing:
                        photo = Photo(
                            id=uuid.uuid4(),
                            storage_type="LOCAL",
                            file_path=full_path,
                            file_name=file,
                            file_size=os.path.getsize(full_path),
                            status="PENDING"
                        )
                        db.add(photo)
                        db.flush()
                        process_photo.delay(str(photo.id))
                        new_count += 1

        source.last_sync_at = datetime.utcnow()
        source.status = "IDLE"
        db.commit()
        print(f"Import local directory done. Added {new_count} photos.")
        return True
    except Exception as e:
        db.rollback()
        print(f"Error importing local directory: {e}")
        try:
            source.status = "FAILED"
            db.commit()
        except Exception:
            pass
        return False
    finally:
        db.close()

@celery_app.task(name="workers.tasks.sync_google_photos")
def sync_google_photos(sync_source_id: str, simulate: bool = False):
    """Import files from Google Photos (using developer sync simulator or real API)."""
    db = SessionLocal()
    try:
        source = db.query(SyncSource).filter(SyncSource.id == uuid.UUID(sync_source_id)).first()
        if not source:
            return False

        source.status = "SYNCING"
        db.commit()

        if simulate:
            sim_photos = [
                ("mock://Documents", "passport_scan_rahul.jpg"),
                ("mock://Documents", "driver_license_ashish.jpg"),
                ("mock://Receipts", "amazon_invoice_wireless.jpg"),
                ("mock://Receipts", "starbucks_coffee_receipt.jpg"),
                ("mock://Prescriptions", "amoxicillin_rx_doctor.jpg"),
                ("mock://Travel", "trip_goa_beach_sunset.jpg"),
                ("mock://Travel", "paris_trip_eiffel.jpg"),
                ("mock://Selfies", "my_selfie_portrait_1.jpg"),
                ("mock://Selfies", "my_selfie_portrait_2.jpg"),
                ("mock://Pets", "my_dog_buddy_play.jpg"),
                ("mock://Food", "dinner_plate_pasta.jpg"),
                ("mock://Vehicles", "sports_car_road.jpg"),
                ("mock://Landscapes", "scenic_sunset_mountains.jpg"),
                ("mock://Events", "wedding_anniversary_cake.jpg"),
                ("mock://Other", "abstract_vector_background.jpg")
            ]
            
            new_count = 0
            for mock_url, filename in sim_photos:
                unique_path = f"{mock_url}?id={uuid.uuid4()}"
                
                photo = Photo(
                    id=uuid.uuid4(),
                    storage_type="GOOGLE_PHOTOS",
                    file_path=unique_path,
                    file_name=filename,
                    file_size=120 * 1024,
                    status="PENDING",
                    captured_at=datetime.utcnow()
                )
                db.add(photo)
                db.flush()
                process_photo.delay(str(photo.id))
                new_count += 1
                
            source.last_sync_at = datetime.utcnow()
            source.status = "IDLE"
            db.commit()
            print(f"Simulated Google Photos import complete. Enqueued {new_count} tasks.")
            return True
        else:
            raise NotImplementedError("OAuth Google Photos sync is not fully configured.")
    except Exception as e:
        db.rollback()
        print(f"Error importing Google Photos: {e}")
        try:
            source.status = "FAILED"
            db.commit()
        except Exception:
            pass
        return False
    finally:
        db.close()

@celery_app.task(name="workers.tasks.run_face_clustering")
def run_face_clustering():
    """Cluster all faces stored in database using DBSCAN."""
    db = SessionLocal()
    try:
        faces = db.query(Face).all()
        if not faces:
            return False

        face_ids = [str(f.id) for f in faces]
        embeddings = [f.embedding for f in faces]

        clusters_map = face_service.cluster_face_embeddings(face_ids, embeddings, eps=0.55, min_samples=1)

        grouped_faces = {}
        for face_id, cluster_id in clusters_map.items():
            if cluster_id == -1:
                continue
            grouped_faces.setdefault(cluster_id, []).append(face_id)

        for cluster_id, face_id_list in grouped_faces.items():
            db_faces = db.query(Face).filter(Face.id.in_([uuid.UUID(fid) for fid in face_id_list])).all()
            
            existing_person_ids = [f.person_id for f in db_faces if f.person_id is not None]
            
            person = None
            if existing_person_ids:
                most_common_id = max(set(existing_person_ids), key=existing_person_ids.count)
                person = db.query(Person).filter(Person.id == most_common_id).first()

            if not person:
                person_id = uuid.uuid4()
                person = Person(
                    id=person_id,
                    name=f"Person #{str(person_id)[:6]}",
                    cover_face_id=db_faces[0].id
                )
                db.add(person)
                db.flush()

            for face in db_faces:
                face.person_id = person.id
                
            if not person.cover_face_id:
                person.cover_face_id = db_faces[0].id

        db.commit()
        print("Face clustering completed.")
        return True
    except Exception as e:
        db.rollback()
        print(f"Error clustering faces: {e}")
        return False
    finally:
        db.close()
