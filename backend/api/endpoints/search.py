import numpy as np
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from database.session import get_db, DATABASE_URL
from database.chroma import get_chroma_collection
from models.models import Photo
from services.clip_service import clip_service

router = APIRouter()

@router.get("")
def search_photos(
    q: str = Query(None, description="Natural language semantic query"),
    color: str = Query(None, description="Hex color query (e.g. #ff0000) for color search"),
    limit: int = 24,
    skip: int = 0,
    db: Session = Depends(get_db)
):
    """Retrieve photos using natural language query (via ChromaDB vector index) or color-based filtering."""
    if not q and not color:
        return {"total": 0, "items": []}
        
    try:
        # --- 1. Color Search ---
        if color:
            # We want to match photos where the dominant_colors JSON list contains a color close to the query color.
            # Convert query color to RGB
            color_clean = color.lstrip("#")
            if len(color_clean) == 3:
                color_clean = "".join(c * 2 for c in color_clean)
            
            try:
                target_rgb = np.array([int(color_clean[i:i+2], 16) for i in (0, 2, 4)])
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid color hex format. Use #RRGGBB")

            # Fetch all processed photos
            photos = db.query(Photo).filter(Photo.status == "PROCESSED", Photo.is_deleted == False).all()
            matched_photos = []
            
            for p in photos:
                if p.dominant_colors:
                    # dominant_colors is stored as a JSON array of hex codes, e.g., ["#3a2b1c", ...]
                    min_dist = 999999.0
                    for c_hex in p.dominant_colors:
                        c_hex_clean = c_hex.lstrip("#")
                        try:
                            c_rgb = np.array([int(c_hex_clean[i:i+2], 16) for i in (0, 2, 4)])
                            dist = np.linalg.norm(target_rgb - c_rgb)
                            if dist < min_dist:
                                min_dist = dist
                        except Exception:
                            continue
                            
                    # If the closest dominant color is within distance 60, it's a visual match
                    if min_dist <= 60.0:
                        # Convert distance to a similarity score (0.0 to 1.0)
                        score = float(1.0 - (min_dist / 441.6)) # Max possible RGB Euclidean distance is sqrt(255^2 * 3) ~ 441.6
                        matched_photos.append((p, score))
                        
            matched_photos.sort(key=lambda x: x[1], reverse=True)
            total = len(matched_photos)
            paginated = matched_photos[skip : skip + limit]
            
            return {
                "total": total,
                "skip": skip,
                "limit": limit,
                "items": [
                    {
                        "id": str(p.id),
                        "file_name": p.file_name,
                        "captured_at": p.captured_at.isoformat() if p.captured_at else None,
                        "category": p.category.name if p.category else None,
                        "dominant_colors": p.dominant_colors,
                        "score": score
                    }
                    for p, score in paginated
                ]
            }

        # --- 2. Natural Language Semantic Search ---
        query_vector = clip_service.get_text_embedding(q)
        
        items = []
        total = 0
        
        try:
            # Attempt to query ChromaDB
            chroma_collection = get_chroma_collection()
            results = chroma_collection.query(
                query_embeddings=[query_vector],
                n_results=limit + skip,
                where={"is_deleted": False}
            )
            
            if results and results["ids"] and len(results["ids"][0]) > 0:
                match_ids = [uuid.UUID(idx) for idx in results["ids"][0]]
                distances = results["distances"][0]
                
                # Fetch matching records from PostgreSQL
                # Keep order consistent with similarity rankings
                id_to_score = {str(match_ids[idx]): 1.0 - float(distances[idx]) for idx in range(len(match_ids))}
                
                photos = db.query(Photo).filter(Photo.id.in_(match_ids)).all()
                # Sort records in application logic to match vector search rankings
                photos_dict = {p.id: p for p in photos}
                
                sorted_photos = []
                for p_id in match_ids:
                    if p_id in photos_dict:
                        sorted_photos.append(photos_dict[p_id])
                        
                paginated_photos = sorted_photos[skip : skip + limit]
                total = len(sorted_photos)
                
                for photo in paginated_photos:
                    items.append({
                        "id": str(photo.id),
                        "file_name": photo.file_name,
                        "captured_at": photo.captured_at.isoformat() if photo.captured_at else None,
                        "category": photo.category.name if photo.category else None,
                        "score": id_to_score.get(str(photo.id), 0.0)
                    })
                    
                return {"total": total, "skip": skip, "limit": limit, "items": items}
        except Exception as chroma_err:
            print(f"ChromaDB lookup failed, falling back to database/NumPy. Error: {chroma_err}")

        # --- 3. SQLite/NumPy Fallback ---
        photos = db.query(Photo).filter(Photo.status == "PROCESSED", Photo.is_deleted == False).all()
        scored_photos = []
        
        for p in photos:
            # We fetch clip embedding from database model
            # For Postgres, standard SQLAlchemy pgvector retrieves it as list.
            # For SQLite, it is retrieved as serialized JSON list.
            emb = p.embedding.clip_embedding if p.embedding else None
            if emb is not None:
                img_emb = np.array(emb)
                query_emb = np.array(query_vector)
                similarity = float(np.dot(img_emb, query_emb))
                scored_photos.append((p, similarity))
                
        scored_photos.sort(key=lambda x: x[1], reverse=True)
        total = len(scored_photos)
        paginated_photos = scored_photos[skip : skip + limit]
        
        for photo, score in paginated_photos:
            items.append({
                "id": str(photo.id),
                "file_name": photo.file_name,
                "captured_at": photo.captured_at.isoformat() if photo.captured_at else None,
                "category": photo.category.name if photo.category else None,
                "score": score
            })
            
        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "items": items
        }
    except Exception as e:
        print(f"Search endpoint error: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {e}")
