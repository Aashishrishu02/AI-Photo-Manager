import pytest
from unittest.mock import patch, MagicMock
import uuid

def test_health_check(client):
    res = client.get("/")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "service": "AI Photo Management API"}

def test_get_stats(client):
    res = client.get("/stats")
    assert res.status_code == 200
    data = res.json()
    assert "total_images" in data
    assert "trash_images" in data
    assert "storage_used_bytes" in data
    assert "people_count" in data

def test_import_local(client):
    # Mock celery task to avoid celery broker connection errors during endpoint test
    with patch("workers.tasks.sync_local_directory.delay") as mock_celery:
        payload = {"path": "/dummy/folder"}
        res = client.post("/import/local", json=payload)
        
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "import_triggered"
        assert data["path"] == "/dummy/folder"
        mock_celery.assert_called_once()

def test_import_google(client):
    with patch("workers.tasks.sync_google_photos.delay") as mock_celery:
        payload = {"account": "test@gmail.com", "simulate": True}
        res = client.post("/import/google", json=payload)
        
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "import_triggered"
        assert data["account"] == "test@gmail.com"
        mock_celery.assert_called_once()
