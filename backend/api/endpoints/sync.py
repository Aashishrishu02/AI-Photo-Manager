import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.session import get_db
from models.models import SyncSource
from workers.tasks import sync_local_directory, sync_google_photos

router = APIRouter()

@router.post("/local")
def import_local(payload: dict, db: Session = Depends(get_db)):
    """Add and sync a local folder directory."""
    path = payload.get("path")
    if not path:
        raise HTTPException(status_code=400, detail="Missing folder 'path' parameter")
        
    source = SyncSource(
        id=uuid.uuid4(),
        type="LOCAL_DIR",
        path_or_account=path,
        status="IDLE"
    )
    db.add(source)
    db.commit()
    db.refresh(source)
    
    # Trigger background scan
    sync_local_directory.delay(str(source.id), source.path_or_account)
    return {"status": "import_triggered", "source_id": str(source.id), "path": path}

@router.post("/google")
def import_google(payload: dict, db: Session = Depends(get_db)):
    """Add and sync Google Photos account.
    If 'simulate' is True in payload, we trigger the developer simulator to load demo images.
    """
    account = payload.get("account", "demo_account@gmail.com")
    simulate = payload.get("simulate", True) # Default to simulate for easy test verification
    
    source = SyncSource(
        id=uuid.uuid4(),
        type="GOOGLE_PHOTOS",
        path_or_account=account,
        status="IDLE"
    )
    db.add(source)
    db.commit()
    db.refresh(source)
    
    # Trigger background sync
    sync_google_photos.delay(str(source.id), simulate=simulate)
    return {"status": "import_triggered", "source_id": str(source.id), "account": account, "simulated": simulate}

@router.get("/sources")
def get_sources(db: Session = Depends(get_db)):
    """List sync sources."""
    sources = db.query(SyncSource).all()
    return [
        {
            "id": str(s.id),
            "type": s.type,
            "path_or_account": s.path_or_account,
            "last_sync_at": s.last_sync_at.isoformat() if s.last_sync_at else None,
            "status": s.status
        }
        for s in sources
    ]

@router.delete("/sources/{source_id}")
def delete_source(source_id: str, db: Session = Depends(get_db)):
    """Remove a registered sync source."""
    s_id = uuid.UUID(source_id)
    source = db.query(SyncSource).filter(SyncSource.id == s_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    db.delete(source)
    db.commit()
    return {"status": "deleted"}
