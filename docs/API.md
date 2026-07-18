# REST API Documentation

The AI Photo Platform exposes both root-level endpoints and `/api` prefixed endpoints.

## 1. Import Endpoints

### POST `/import/local` / POST `/api/sync/local`
Register and trigger recursive directory scans.
- **Payload**:
  ```json
  {
    "path": "/app/data/uploads"
  }
  ```
- **Response**:
  ```json
  {
    "status": "import_triggered",
    "source_id": "8a83dc-c4b3-40e9-b5fe-a1e4a1a0f",
    "path": "/app/data/uploads"
  }
  ```

### POST `/import/google` / POST `/api/sync/google`
Register and trigger Google Photos import.
- **Payload**:
  ```json
  {
    "account": "user@gmail.com",
    "simulate": true
  }
  ```

---

## 2. Photos Endpoints

### GET `/photos` / GET `/api/photos`
List indexed photos. Hides trashed photos by default.
- **Query Parameters**:
  - `category`: Filter by category (e.g. Travel, Receipts)
  - `is_favorite`: Filter favorited (true/false)
  - `is_deleted`: Retrieve trashed photos (true/false, default false)
  - `skip`: pagination offset
  - `limit`: pagination page size
- **Response**:
  ```json
  {
    "total": 1,
    "items": [
      {
        "id": "e83fb90f-563b-4171-bc01-e94511a0f",
        "file_name": "trip_goa.jpg",
        "category": "Travel",
        "quality_score": 0.88,
        "is_favorite": false
      }
    ]
  }
  ```

### GET `/api/photos/{photo_id}/file`
Serve raw image bytes.

### DELETE `/api/photos/{photo_id}`
Soft delete (move to trash). If already in trash, purge permanently.

---

## 3. Duplicate Endpoints

### GET `/duplicates` / GET `/api/duplicates`
List exact and near-duplicates groups.

### POST `/api/duplicates/resolve`
Resolve duplicate group using a strategy.
- **Payload**:
  ```json
  {
    "photo_ids": ["uuid-1", "uuid-2"],
    "strategy": "keep_best_quality"
  }
  ```

---

## 4. Search & Timeline Endpoints

### GET `/search` / GET `/api/search`
Run semantic text search or color search.
- **Query Parameters**:
  - `q`: Natural language search query
  - `color`: Hex color search query (e.g. `#ff0000`)

### GET `/timeline`
Get photos grouped chronologically by day, month, or year.
- **Query Parameters**:
  - `view_mode`: `'day' | 'month' | 'year'`
