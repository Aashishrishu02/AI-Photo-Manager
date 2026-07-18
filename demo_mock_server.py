import json
import re
import uuid
import os
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

# --- IN-MEMORY STATE FOR THE DEMO ---
PHOTOS = [
    {
        "id": "1",
        "storage_type": "GOOGLE_PHOTOS",
        "file_name": "passport_scan_rahul.jpg",
        "file_size": 122880,
        "mime_type": "image/svg+xml",
        "width": 800,
        "height": 800,
        "captured_at": "2026-07-10T12:00:00",
        "category": "Documents",
        "category_confidence": 0.98,
        "is_favorite": False,
        "is_deleted": False,
        "blur_score": 450.0,
        "quality_score": 0.92,
        "dominant_colors": ["#ffffff", "#e0e0e0", "#000000"],
        "latitude": None,
        "longitude": None,
        "ocr_text": "REPUBLIC OF INDIA PASSPORT\nPassport No: Z928301\nSurname: SHARMA\nGiven Names: RAHUL\nNationality: INDIAN\nDate of Birth: 15/08/1995",
        "faces": []
    },
    {
        "id": "2",
        "storage_type": "GOOGLE_PHOTOS",
        "file_name": "amazon_invoice_wireless.jpg",
        "file_size": 81920,
        "mime_type": "image/svg+xml",
        "width": 400,
        "height": 1000,
        "captured_at": "2026-07-12T14:30:00",
        "category": "Receipts",
        "category_confidence": 0.96,
        "is_favorite": True,
        "is_deleted": False,
        "blur_score": 380.0,
        "quality_score": 0.88,
        "dominant_colors": ["#ffffff", "#f0f0f0", "#ff9900"],
        "latitude": None,
        "longitude": None,
        "ocr_text": "AMAZON INVOICE\nOrder ID: 402-9283012-928490\nItem: Wireless Headphones\nPrice: $49.99\nItem: USB-C Cable\nPrice: $12.49\nTOTAL: $62.48",
        "faces": []
    },
    {
        "id": "3",
        "storage_type": "LOCAL",
        "file_name": "my_selfie_portrait_1.jpg",
        "file_size": 245760,
        "mime_type": "image/svg+xml",
        "width": 800,
        "height": 800,
        "captured_at": "2026-07-15T09:15:00",
        "category": "Selfies",
        "category_confidence": 0.94,
        "is_favorite": False,
        "is_deleted": False,
        "blur_score": 280.0,
        "quality_score": 0.82,
        "dominant_colors": ["#ffe4bd", "#8b5cf6", "#ffffff"],
        "latitude": 15.2993,
        "longitude": 74.1240,
        "ocr_text": None,
        "faces": [
            {"id": "face10", "person_id": "p100", "box": [0.25, 0.2, 0.75, 0.7]}
        ]
    },
    {
        "id": "4",
        "storage_type": "LOCAL",
        "file_name": "my_selfie_portrait_2.jpg",
        "file_size": 215040,
        "mime_type": "image/svg+xml",
        "width": 800,
        "height": 800,
        "captured_at": "2026-07-16T18:40:00",
        "category": "Selfies",
        "category_confidence": 0.91,
        "is_favorite": False,
        "is_deleted": False,
        "blur_score": 320.0,
        "quality_score": 0.85,
        "dominant_colors": ["#ffe4bd", "#06b6d4", "#ffffff"],
        "latitude": 15.2993,
        "longitude": 74.1240,
        "ocr_text": None,
        "faces": [
            {"id": "face11", "person_id": "p100", "box": [0.25, 0.2, 0.75, 0.7]}
        ]
    },
    {
        "id": "5",
        "storage_type": "GOOGLE_PHOTOS",
        "file_name": "trip_goa_beach_sunset.jpg",
        "file_size": 512000,
        "mime_type": "image/svg+xml",
        "width": 800,
        "height": 800,
        "captured_at": "2026-07-08T19:10:00",
        "category": "Travel",
        "category_confidence": 0.99,
        "is_favorite": True,
        "is_deleted": False,
        "blur_score": 600.0,
        "quality_score": 0.98,
        "dominant_colors": ["#ffa500", "#0000ff", "#22313f"],
        "latitude": 15.5408,
        "longitude": 73.7490,
        "ocr_text": None,
        "faces": []
    },
    {
        "id": "6",
        "storage_type": "LOCAL",
        "file_name": "my_dog_buddy_play.jpg",
        "file_size": 307200,
        "mime_type": "image/svg+xml",
        "width": 800,
        "height": 800,
        "captured_at": "2026-07-14T11:00:00",
        "category": "Pets",
        "category_confidence": 0.97,
        "is_favorite": False,
        "is_deleted": False,
        "blur_score": 410.0,
        "quality_score": 0.91,
        "dominant_colors": ["#8b4513", "#c8e6c9", "#ffffff"],
        "latitude": None,
        "longitude": None,
        "ocr_text": None,
        "faces": []
    },
    # Duplicate sets for testing resolution
    {
        "id": "7a",
        "storage_type": "LOCAL",
        "file_name": "starbucks_receipt_duplicate_1.jpg",
        "file_size": 40960,
        "mime_type": "image/svg+xml",
        "width": 400,
        "height": 800,
        "captured_at": "2026-07-05T08:22:00",
        "category": "Receipts",
        "category_confidence": 0.95,
        "is_favorite": False,
        "is_deleted": False,
        "blur_score": 250.0,
        "quality_score": 0.72,
        "dominant_colors": ["#ffffff", "#00704a"],
        "sha256": "sha_starbucks_identical",
        "phash": "a1b2c3d4",
        "ocr_text": "STARBUCKS COFFEE\nTotal: $6.45\nPaid: Visa",
        "faces": []
    },
    {
        "id": "7b",
        "storage_type": "LOCAL",
        "file_name": "starbucks_receipt_duplicate_2.jpg",
        "file_size": 40960,
        "mime_type": "image/svg+xml",
        "width": 400,
        "height": 800,
        "captured_at": "2026-07-05T08:22:00",
        "category": "Receipts",
        "category_confidence": 0.95,
        "is_favorite": False,
        "is_deleted": False,
        "blur_score": 300.0,
        "quality_score": 0.85, # Better quality copy
        "sha256": "sha_starbucks_identical",
        "phash": "a1b2c3d4",
        "ocr_text": "STARBUCKS COFFEE\nTotal: $6.45\nPaid: Visa",
        "faces": []
    }
]

PEOPLE = [
    {"id": "p100", "name": "Rahul Sharma", "face_count": 2, "cover_face_id": "face10"}
]

SYNC_SOURCES = [
    {"id": "s1", "type": "LOCAL_DIR", "path_or_account": "/data/uploads", "last_sync_at": "2026-07-18T12:00:00", "status": "IDLE"},
    {"id": "s2", "type": "GOOGLE_PHOTOS", "path_or_account": "demo_account@gmail.com", "last_sync_at": "2026-07-18T12:05:00", "status": "IDLE"}
]

MOCK_DUPLICATES = []

# --- DYNAMIC SVG GENERATOR FOR VISUAL GALLERY ---
def generate_svg(photo_id):
    photo = next((p for p in PHOTOS if p["id"] == photo_id), None)
    if not photo:
        return "<svg xmlns='http://www.w3.org/2000/svg' width='100' height='100'><rect width='100' height='100' fill='red'/></svg>"
    
    cat = photo["category"]
    name = photo["file_name"]
    
    # Render customized aesthetic vectors
    if cat == "Documents":
        svg = f"""<svg xmlns='http://www.w3.org/2000/svg' width='800' height='800'>
            <rect width='100%' height='100%' fill='#181a20'/>
            <rect x='100' y='100' width='600' height='600' fill='white' rx='15' stroke='#8b5cf6' stroke-width='4'/>
            <rect x='130' y='130' width='540' height='120' fill='#002868' rx='8'/>
            <text x='400' y='200' font-family='sans-serif' font-weight='bold' font-size='32' fill='white' text-anchor='middle'>REPUBLIC OF INDIA</text>
            <text x='400' y='320' font-family='sans-serif' font-weight='bold' font-size='44' fill='#002868' text-anchor='middle'>PASSPORT</text>
            <text x='150' y='420' font-family='monospace' font-size='22' fill='#333'>Surname: SHARMA</text>
            <text x='150' y='470' font-family='monospace' font-size='22' fill='#333'>Given Name: RAHUL</text>
            <text x='150' y='520' font-family='monospace' font-size='22' fill='#333'>Nationality: INDIAN</text>
            <circle cx='550' cy='470' r='60' fill='#ccc' stroke='#888' stroke-width='2'/>
            <circle cx='550' cy='450' r='20' fill='#fff'/>
            <arc cx='550' cy='500' r='30' fill='#fff'/>
            <text x='400' y='650' font-family='monospace' font-size='18' fill='#888' text-anchor='middle'>P&lt;INDSHARMA&lt;&lt;RAHUL&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;</text>
        </svg>"""
    elif cat == "Receipts":
        svg = f"""<svg xmlns='http://www.w3.org/2000/svg' width='400' height='800'>
            <rect width='100%' height='100%' fill='#12131a'/>
            <rect x='30' y='40' width='340' height='720' fill='#fafafa' rx='5'/>
            <text x='200' y='100' font-family='sans-serif' font-weight='bold' font-size='24' fill='#111' text-anchor='middle'>AMAZON RETAIL</text>
            <text x='200' y='130' font-family='sans-serif' font-size='12' fill='#666' text-anchor='middle'>Invoice: AZ-9283012</text>
            <line x1='50' y1='170' x2='350' y2='170' stroke='#333' stroke-dasharray='5,5'/>
            <text x='50' y='220' font-family='sans-serif' font-size='16' fill='#333'>Wireless Headphones</text>
            <text x='350' y='220' font-family='sans-serif' font-size='16' fill='#333' text-anchor='end'>$49.99</text>
            <text x='50' y='260' font-family='sans-serif' font-size='16' fill='#333'>USB-C Cable</text>
            <text x='350' y='260' font-family='sans-serif' font-size='16' fill='#333' text-anchor='end'>$12.49</text>
            <line x1='50' y1='320' x2='350' y2='320' stroke='#333'/>
            <text x='50' y='360' font-family='sans-serif' font-weight='bold' font-size='20' fill='#000'>TOTAL PAID</text>
            <text x='350' y='360' font-family='sans-serif' font-weight='bold' font-size='20' fill='#000' text-anchor='end'>$62.48</text>
            <rect x='80' y='450' width='240' height='120' fill='white' stroke='black' stroke-width='2'/>
            <line x1='120' y1='470' x2='120' y2='550' stroke='black' stroke-width='4'/>
            <line x1='160' y1='470' x2='160' y2='550' stroke='black' stroke-width='6'/>
            <line x1='200' y1='470' x2='200' y2='550' stroke='black' stroke-width='2'/>
            <line x1='240' y1='470' x2='240' y2='550' stroke='black' stroke-width='8'/>
            <line x1='280' y1='470' x2='280' y2='550' stroke='black' stroke-width='3'/>
        </svg>"""
    elif cat == "Selfies":
        color = "#8b5cf6" if "1" in name else "#06b6d4"
        svg = f"""<svg xmlns='http://www.w3.org/2000/svg' width='800' height='800'>
            <rect width='100%' height='100%' fill='{color}'/>
            <circle cx='400' cy='400' r='180' fill='#ffe4bd' stroke='#855' stroke-width='4'/>
            <circle cx='340' cy='360' r='18' fill='#111'/>
            <circle cx='460' cy='360' r='18' fill='#111'/>
            <path d='M 320 450 Q 400 520 480 450' stroke='#a00' stroke-width='8' fill='none' stroke-linecap='round'/>
            <rect x='150' y='600' width='500' height='200' fill='#e2e8f0' rx='50'/>
        </svg>"""
    elif cat == "Travel":
        svg = """<svg xmlns='http://www.w3.org/2000/svg' width='800' height='800'>
            <defs>
                <linearGradient id='sky' x1='0%' y1='0%' x2='0%' y2='100%'>
                    <stop offset='0%' stop-color='#0f172a'/>
                    <stop offset='50%' stop-color='#f59e0b'/>
                    <stop offset='100%' stop-color='#ef4444'/>
                </linearGradient>
            </defs>
            <rect width='100%' height='100%' fill='url(#sky)'/>
            <circle cx='400' cy='450' r='120' fill='#ffeb3b' opacity='0.9'/>
            <polygon points='0,800 250,550 500,800' fill='#1e293b'/>
            <polygon points='300,800 550,500 800,800' fill='#334155'/>
            <rect y='720' width='800' height='80' fill='#0284c7'/>
        </svg>"""
    elif cat == "Pets":
        svg = """<svg xmlns='http://www.w3.org/2000/svg' width='800' height='800'>
            <rect width='100%' height='100%' fill='#c8e6c9'/>
            <circle cx='400' cy='400' r='150' fill='#8b4513'/>
            <circle cx='340' cy='350' r='15' fill='white'/>
            <circle cx='340' cy='350' r='6' fill='black'/>
            <circle cx='460' cy='350' r='15' fill='white'/>
            <circle cx='460' cy='350' r='6' fill='black'/>
            <polygon points='400,390 380,410 420,410' fill='black'/>
            <ellipse cx='300' cy='320' rx='30' ry='70' fill='#5c2d0c'/>
            <ellipse cx='500' cy='320' rx='30' ry='70' fill='#5c2d0c'/>
            <text x='400' y='600' font-family='sans-serif' font-weight='bold' font-size='40' fill='#5c2d0c' text-anchor='middle'>BUDDY</text>
        </svg>"""
    else:
        svg = """<svg xmlns='http://www.w3.org/2000/svg' width='800' height='800'>
            <rect width='100%' height='100%' fill='#2a2d3d'/>
            <text x='400' y='400' font-family='sans-serif' font-size='24' fill='#666' text-anchor='middle'>Abstract Wall</text>
        </svg>"""
    return svg

# --- HTTP HANDLER CLASS ---
class MockHandler(BaseHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        # GET /api/auth/me
        if path == "/api/auth/me":
            # Check for authorization mock token
            auth_header = self.headers.get("Authorization", "")
            email = "demo@gmail.com"
            if "mock_token_abc123_" in auth_header:
                email = auth_header.replace("Bearer mock_token_abc123_", "")
            
            response = {
                "id": "mock-user-uuid",
                "email": email,
                "created_at": "2026-07-18T12:00:00"
            }
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())
            return

        # GET /api/categories or /categories
        elif path in ["/categories", "/api/categories"]:
            counts = {}
            for p in PHOTOS:
                if not p["is_deleted"]:
                    counts[p["category"]] = counts.get(p["category"], 0) + 1
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(counts).encode())
            return

        # GET /api/stats
        elif path == "/api/stats":
            total = len([p for p in PHOTOS if not p["is_deleted"]])
            trashed = len([p for p in PHOTOS if p["is_deleted"]])
            size = sum(p["file_size"] for p in PHOTOS if not p["is_deleted"])
            
            docs = len([p for p in PHOTOS if p["category"] == "Documents" and not p["is_deleted"]])
            rec = len([p for p in PHOTOS if p["category"] == "Receipts" and not p["is_deleted"]])
            pet = len([p for p in PHOTOS if p["category"] == "Pets" and not p["is_deleted"]])
            trav = len([p for p in PHOTOS if p["category"] == "Travel" and not p["is_deleted"]])
            
            response = {
                "total_images": total,
                "trash_images": trashed,
                "storage_used_bytes": size,
                "people_count": len(PEOPLE),
                "document_count": docs,
                "receipt_count": rec,
                "pet_count": pet,
                "travel_count": trav,
                "exact_duplicates_count": 2, # hardcoded 2 coffee receipts duplicate
                "recently_imported": [
                    {
                        "id": p["id"],
                        "file_name": p["file_name"],
                        "category": p["category"],
                        "created_at": p["captured_at"]
                    }
                    for p in PHOTOS if not p["is_deleted"]
                ][:5]
            }
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

        # GET /api/photos
        elif path == "/api/photos":
            is_deleted = query.get("is_deleted", ["false"])[0] == "true"
            category = query.get("category", [None])[0]
            is_fav = query.get("is_favorite", [None])[0] == "true"
            
            filtered = [p for p in PHOTOS if p["is_deleted"] == is_deleted]
            if category:
                filtered = [p for p in filtered if p["category"] == category]
            if is_fav:
                filtered = [p for p in filtered if p["is_favorite"]]
                
            response = {
                "total": len(filtered),
                "skip": 0,
                "limit": 100,
                "items": filtered
            }
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

        # GET /api/documents
        elif path == "/api/documents":
            docs = [p for p in PHOTOS if p["category"] in ["Documents", "Receipts"] and not p["is_deleted"]]
            response = {
                "total": len(docs),
                "items": [
                    {
                        "id": p["id"],
                        "file_name": p["file_name"],
                        "category": p["category"],
                        "captured_at": p["captured_at"],
                        "ocr_text_preview": p["ocr_text"]
                    }
                    for p in docs
                ]
            }
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

        # GET /api/duplicates
        elif path == "/api/duplicates":
            exact = []
            
            # Add dynamic duplicates
            for d in MOCK_DUPLICATES:
                p1 = next((p for p in PHOTOS if p["id"] == d["photos"][0]["id"]), None)
                p2 = next((p for p in PHOTOS if p["id"] == d["photos"][1]["id"]), None)
                if p1 and p2:
                    exact.append(d)

            # Starbucks receipts
            p7a = next((p for p in PHOTOS if p["id"] == "7a"), None)
            p7b = next((p for p in PHOTOS if p["id"] == "7b"), None)
            if p7a and p7b and not p7a["is_deleted"] and not p7b["is_deleted"]:
                exact.append({
                    "type": "exact",
                    "hash": "sha_starbucks_identical",
                    "photos": [p7a, p7b]
                })
                
            response = {
                "exact": exact,
                "near": []
            }
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())
            return

        # GET /api/people
        elif path == "/api/people":
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(PEOPLE).encode())

        # GET /api/timeline
        elif path == "/api/timeline":
            timeline = [
                {"date_label": "2026-07-16", "count": 1, "cover_photo_id": "4"},
                {"date_label": "2026-07-15", "count": 1, "cover_photo_id": "3"},
                {"date_label": "2026-07-14", "count": 1, "cover_photo_id": "6"},
                {"date_label": "2026-07-12", "count": 1, "cover_photo_id": "2"},
                {"date_label": "2026-07-10", "count": 1, "cover_photo_id": "1"},
                {"date_label": "2026-07-08", "count": 1, "cover_photo_id": "5"},
            ]
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(timeline).encode())

        # GET /api/sync/sources
        elif path == "/api/sync/sources":
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(SYNC_SOURCES).encode())

        # GET /api/search
        elif path == "/api/search":
            q = query.get("q", [""])[0].lower()
            color = query.get("color", [""])[0]
            
            # Simple keyword match mock
            matched = []
            for p in PHOTOS:
                if p["is_deleted"]:
                    continue
                score = 0.0
                if q:
                    if q in p["file_name"].lower() or q in p["category"].lower():
                        score = 0.95
                    elif p["ocr_text"] and q in p["ocr_text"].lower():
                        score = 0.88
                elif color:
                    # check dominant colors
                    if any(color in c for c in p["dominant_colors"]):
                        score = 0.90
                        
                if score > 0:
                    p_copy = dict(p)
                    p_copy["score"] = score
                    matched.append(p_copy)
                    
            response = {
                "total": len(matched),
                "items": matched
            }
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

        # GET /api/photos/{id}
        elif re.match(r"^/api/photos/[^/]+$", path):
            photo_id = path.split("/")[-1]
            photo = next((p for p in PHOTOS if p["id"] == photo_id), None)
            if photo:
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(photo).encode())
            else:
                self.send_response(404)
                self.end_headers()

        # GET /api/photos/{id}/file
        elif re.match(r"^/api/photos/[^/]+/file$", path):
            photo_id = path.split("/")[-2]
            photo = next((p for p in PHOTOS if p["id"] == photo_id), None)
            
            if photo and "file_path" in photo and os.path.exists(photo["file_path"]):
                mime = photo.get("mime_type", "image/jpeg")
                self.send_response(200)
                self.send_header('Content-Type', mime)
                self.end_headers()
                with open(photo["file_path"], "rb") as f:
                    self.wfile.write(f.read())
            else:
                svg = generate_svg(photo_id)
                self.send_response(200)
                self.send_header('Content-Type', 'image/svg+xml')
                self.end_headers()
                self.wfile.write(svg.encode())
            return

        # GET /api/people/faces/{id}/thumbnail
        elif re.match(r"^/api/people/faces/[^/]+/thumbnail$", path):
            # Return facial placeholder SVG
            svg = """<svg xmlns='http://www.w3.org/2000/svg' width='200' height='200'>
                <rect width='100%' height='100%' fill='#ffe4bd'/>
                <circle cx='100' cy='100' r='60' fill='#fbc02d'/>
                <circle cx='80' cy='85' r='8' fill='#111'/>
                <circle cx='120' cy='85' r='8' fill='#111'/>
                <path d='M 75 120 Q 100 150 125 120' stroke='#d32f2f' stroke-width='4' fill='none'/>
            </svg>"""
            self.send_response(200)
            self.send_header('Content-Type', 'image/svg+xml')
            self.end_headers()
            self.wfile.write(svg.encode())

        # GET /api/people/{id}/photos
        elif re.match(r"^/api/people/[^/]+/photos$", path):
            # Rahul Sharma photos (3 and 4)
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps([PHOTOS[2], PHOTOS[3]]).encode())

        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        length = int(self.headers.get('Content-Length', 0))
        
        # Direct file upload endpoint (multipart/form-data)
        if path == "/api/photos/upload":
            raw_bytes = self.rfile.read(length)
            filename = "uploaded_photo.jpg"
            fn_match = re.search(b'filename="([^"]+)"', raw_bytes)
            if fn_match:
                filename = fn_match.group(1).decode('utf-8', errors='ignore')
                
            new_id = f"uploaded-{uuid.uuid4()}"
            
            # Ensure upload folder path exists
            uploads_dir = "/Users/ashish/Desktop/Ai-projects/backend/data/uploads/manual_uploads"
            if not os.path.exists(uploads_dir):
                os.makedirs(uploads_dir, exist_ok=True)
                
            file_path = os.path.join(uploads_dir, f"{new_id}_{filename}")
            
            # Retrieve boundary from Content-Type or body content
            ct = self.headers.get('Content-Type', '')
            boundary = b""
            if "boundary=" in ct:
                b_str = ct.split("boundary=")[1].strip().split(";")[0]
                if b_str.startswith('"') and b_str.endswith('"'):
                    b_str = b_str[1:-1]
                boundary = b_str.encode('utf-8')
                
            if not boundary:
                # Fallback: search for first boundary marker starting with b"--"
                for line in raw_bytes.split(b"\r\n"):
                    if line.startswith(b"--"):
                        boundary = line[2:].rstrip(b"-")
                        break
                        
            # Slice binary data safely
            file_data = raw_bytes
            if boundary:
                boundary_marker = b"--" + boundary
                header_end = raw_bytes.find(b"\r\n\r\n")
                if header_end != -1:
                    file_data_start = header_end + 4
                    file_data_end = raw_bytes.find(boundary_marker, file_data_start)
                    if file_data_end != -1:
                        file_data = raw_bytes[file_data_start:file_data_end]
                        # Strip trailing CRLF of multipart parts if matching
                        if file_data.endswith(b"\r\n"):
                            file_data = file_data[:-2]
                    else:
                        file_data = raw_bytes[file_data_start:]
                        
            with open(file_path, "wb") as f:
                f.write(file_data)
                
            # Mime type configuration
            ext = os.path.splitext(filename)[1].lower()
            mime = "image/jpeg"
            if ext == ".png":
                mime = "image/png"
            elif ext == ".webp":
                mime = "image/webp"
            elif ext == ".gif":
                mime = "image/gif"
                
            # Check if this photo is a duplicate of any existing active photo in PHOTOS
            is_any_duplicate = False
            matching_photo = None
            for p in PHOTOS:
                if not p["is_deleted"]:
                    # Match by name or file size (since they upload the same image)
                    if p["file_name"] == filename or (p["file_size"] == len(file_data) and len(file_data) > 0):
                        is_any_duplicate = True
                        matching_photo = p
                        break
                        
            photo_item = {
                "id": new_id,
                "storage_type": "LOCAL",
                "file_name": filename,
                "file_path": file_path,
                "file_size": len(file_data),
                "mime_type": mime,
                "width": 800,
                "height": 800,
                "captured_at": datetime.utcnow().isoformat(),
                "category": "Other",
                "category_confidence": 0.85,
                "is_favorite": False,
                "is_deleted": is_any_duplicate, # Auto-trash!
                "deleted_at": datetime.utcnow().isoformat() if is_any_duplicate else None,
                "blur_score": 400.0,
                "quality_score": 0.90,
                "dominant_colors": ["#4a5568", "#cbd5e1"],
                "latitude": None,
                "longitude": None,
                "ocr_text": None,
                "faces": [],
                "status": "PROCESSED"
            }
            PHOTOS.append(photo_item)
            
            if is_any_duplicate and matching_photo:
                MOCK_DUPLICATES.append({
                    "type": "exact",
                    "hash": f"sha_dup_{new_id}",
                    "photos": [matching_photo, photo_item]
                })
                print(f"Photo {new_id} automatically trashed as it matches duplicate photo {matching_photo['id']}")
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "success", "id": new_id, "file_name": filename}).encode())
            return

        body = self.rfile.read(length).decode() if length > 0 else "{}"
        payload = json.loads(body) if body else {}

        # POST /api/auth/register
        if path == "/api/auth/register":
            email = payload.get("email")
            new_id = f"user-{uuid.uuid4()}"
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"id": new_id, "email": email, "created_at": datetime.utcnow().isoformat()}).encode())
            return

        # POST /api/auth/login
        elif path == "/api/auth/login":
            email = payload.get("email")
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({
                "token": f"mock_token_abc123_{email}",
                "user": {
                    "id": "mock-user-uuid",
                    "email": email,
                    "created_at": datetime.utcnow().isoformat()
                }
            }).encode())
            return

        # POST /api/import/local
        elif path == "/api/import/local":
            scan_path = payload.get("path", "")
            new_id = f"source-{len(SYNC_SOURCES)+1}"
            SYNC_SOURCES.append({
                "id": new_id,
                "type": "LOCAL_DIR",
                "path_or_account": scan_path if scan_path else "/data",
                "last_sync_at": datetime.utcnow().isoformat(),
                "status": "IDLE"
            })
            
            # Scan real folder path if it exists
            supported_extensions = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
            real_photos_added = 0
            
            if scan_path and os.path.exists(scan_path) and os.path.isdir(scan_path):
                try:
                    for root, _, files in os.walk(scan_path):
                        for file in files:
                            ext = os.path.splitext(file)[1].lower()
                            if ext in supported_extensions:
                                full_path = os.path.abspath(os.path.join(root, file))
                                
                                # Skip indexing if file_path is already registered in PHOTOS
                                existing = next((p for p in PHOTOS if p.get("file_path") == full_path), None)
                                if existing:
                                    real_photos_added += 1 # Count as processed
                                    continue
                                    
                                # Add to PHOTOS
                                file_size = os.path.getsize(full_path)
                                mime = f"image/{ext[1:]}" if ext != ".jpg" else "image/jpeg"
                                
                                PHOTOS.append({
                                    "id": f"scanned-{uuid.uuid4()}",
                                    "storage_type": "LOCAL",
                                    "file_name": file,
                                    "file_path": full_path,
                                    "file_size": file_size,
                                    "mime_type": mime,
                                    "width": 800,
                                    "height": 800,
                                    "captured_at": datetime.utcnow().isoformat(),
                                    "category": "Other",
                                    "category_confidence": 0.85,
                                    "is_favorite": False,
                                    "is_deleted": False,
                                    "blur_score": 400.0,
                                    "quality_score": 0.90,
                                    "dominant_colors": ["#4a5568", "#cbd5e1"],
                                    "latitude": None,
                                    "longitude": None,
                                    "ocr_text": None,
                                    "faces": [],
                                    "status": "PROCESSED"
                                })
                                real_photos_added += 1
                                if real_photos_added >= 30: # Limit count for scan performance
                                    break
                        if real_photos_added >= 30:
                            break
                except Exception as e:
                    print(f"Error scanning local path: {e}")

            # If no real photos were indexed, fall back to mock placeholder assets
            if real_photos_added == 0:
                scanned_photos = [
                    ("Nature", "nature_sunset_view.jpg", "#2e7d32"),
                    ("Landscapes", "scenic_mountain_hills.jpg", "#0288d1"),
                    ("Receipts", "gas_station_receipt.jpg", "#fafafa")
                ]
                for cat, fname, color in scanned_photos:
                    PHOTOS.append({
                        "id": f"scanned-{uuid.uuid4()}",
                        "storage_type": "LOCAL",
                        "file_name": fname,
                        "file_size": 102400,
                        "mime_type": "image/svg+xml",
                        "width": 800,
                        "height": 800,
                        "captured_at": datetime.utcnow().isoformat(),
                        "category": cat,
                        "category_confidence": 0.95,
                        "is_favorite": False,
                        "is_deleted": False,
                        "blur_score": 400.0,
                        "quality_score": 0.90,
                        "dominant_colors": [color, "#cbd5e1"],
                        "latitude": None,
                        "longitude": None,
                        "ocr_text": "GAS STATION RECEIPT\nTotal: $35.00\nPaid Card" if cat == "Receipts" else None,
                        "faces": [],
                        "status": "PROCESSED"
                    })

            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "import_triggered", "source_id": new_id, "path": scan_path}).encode())
            return

        # POST /api/import/google
        elif path == "/api/import/google":
            new_id = f"source-{len(SYNC_SOURCES)+1}"
            SYNC_SOURCES.append({
                "id": new_id,
                "type": "GOOGLE_PHOTOS",
                "path_or_account": payload.get("account", "sim@gmail.com"),
                "last_sync_at": datetime.utcnow().isoformat(),
                "status": "IDLE"
            })
            
            # Google photos simulated batch add
            google_photos = [
                ("Selfies", "google_photos_face_portrait.jpg", "#800080"),
                ("Travel", "google_photos_beach_vacation.jpg", "#00ffff")
            ]
            for cat, fname, color in google_photos:
                PHOTOS.append({
                    "id": f"google-{uuid.uuid4()}",
                    "storage_type": "GOOGLE_PHOTOS",
                    "file_name": fname,
                    "file_size": 204800,
                    "mime_type": "image/svg+xml",
                    "width": 800,
                    "height": 800,
                    "captured_at": datetime.utcnow().isoformat(),
                    "category": cat,
                    "category_confidence": 0.93,
                    "is_favorite": False,
                    "is_deleted": False,
                    "blur_score": 450.0,
                    "quality_score": 0.92,
                    "dominant_colors": [color, "#cbd5e1"],
                    "latitude": None,
                    "longitude": None,
                    "ocr_text": None,
                    "faces": [],
                    "status": "PROCESSED"
                })

            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "import_triggered", "source_id": new_id, "account": payload.get("account")}).encode())
            return

        # POST /api/sync/sources/{id}/trigger
        elif re.match(r"^/api/sync/sources/[^/]+/trigger$", path):
            source_id = path.split("/")[-2]
            source = next((s for s in SYNC_SOURCES if s["id"] == source_id), None)
            if source:
                source["last_sync_at"] = datetime.utcnow().isoformat()
                source["status"] = "IDLE"
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "sync_triggered"}).encode())
            else:
                self.send_response(404)
                self.end_headers()
            return

        # POST /api/photos/{id}/favorite
        elif re.match(r"^/api/photos/[^/]+/favorite$", path):
            photo_id = path.split("/")[-2]
            photo = next((p for p in PHOTOS if p["id"] == photo_id), None)
            if photo:
                photo["is_favorite"] = not photo["is_favorite"]
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "success", "is_favorite": photo["is_favorite"]}).encode())
            else:
                self.send_response(404)
                self.end_headers()

        # POST /api/photos/{id}/restore
        elif re.match(r"^/api/photos/[^/]+/restore$", path):
            photo_id = path.split("/")[-2]
            photo = next((p for p in PHOTOS if p["id"] == photo_id), None)
            if photo:
                photo["is_deleted"] = False
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "restored"}).encode())
            else:
                self.send_response(404)
                self.end_headers()

        # POST /api/duplicates/resolve
        elif path == "/api/duplicates/resolve":
            photo_ids = payload.get("photo_ids", [])
            strategy = payload.get("strategy", "delete_all_but_one")
            
            # Trash all but one Starbucks duplicate
            kept_id = None
            if strategy == "keep_best_quality":
                # photo 7b has quality 0.85, 7a has 0.72
                kept_id = "7b"
            else:
                kept_id = photo_ids[0]
                
            for p_id in photo_ids:
                photo = next((p for p in PHOTOS if p["id"] == p_id), None)
                if photo and p_id != kept_id:
                    photo["is_deleted"] = True
                    
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "success", "kept_photo_id": kept_id}).encode())

        # POST /api/people/merge
        elif path == "/api/people/merge":
            # simulate merging
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "success"}).encode())

        else:
            self.send_response(404)
            self.end_headers()

    def do_PUT(self):
        parsed = urlparse(self.path)
        path = parsed.path
        length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(length).decode() if length > 0 else "{}"
        payload = json.loads(body) if body else {}

        # PUT /api/people/{id}
        if re.match(r"^/api/people/[^/]+$", path):
            person_id = path.split("/")[-1]
            person = next((p for p in PEOPLE if p["id"] == person_id), None)
            if person:
                if "name" in payload:
                    person["name"] = payload["name"]
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "success"}).encode())
            else:
                self.send_response(404)
                self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path

        # DELETE /api/photos/{id} or /photo/{id} or /api/photo/{id}
        if re.match(r"^/api/photos/[^/]+$", path) or re.match(r"^/api/photo/[^/]+$", path) or re.match(r"^/photo/[^/]+$", path):
            photo_id = path.split("/")[-1]
            photo = next((p for p in PHOTOS if p["id"] == photo_id), None)
            if photo:
                if not photo["is_deleted"]:
                    photo["is_deleted"] = True
                else:
                    PHOTOS.remove(photo)
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "success"}).encode())
            else:
                self.send_response(404)
                self.end_headers()
        # DELETE /api/sync/sources/{id}
        elif re.match(r"^/api/sync/sources/[^/]+$", path):
            source_id = path.split("/")[-1]
            source = next((s for s in SYNC_SOURCES if s["id"] == source_id), None)
            if source:
                SYNC_SOURCES.remove(source)
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "success"}).encode())
            else:
                self.send_response(404)
                self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

def run(port=8000):
    server_address = ('', port)
    httpd = HTTPServer(server_address, MockHandler)
    print(f"Mock API server running on port {port}...")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    httpd.server_close()

if __name__ == "__main__":
    run()
