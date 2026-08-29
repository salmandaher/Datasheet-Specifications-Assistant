import time
import os
import tempfile
from pathlib import Path
from typing import List, Optional, Dict, Any

from fastapi import FastAPI, UploadFile, File, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from backend.app.config import settings
from backend.app.db.database import db
from backend.app.ingest.pdf_parser import PDFParser
from backend.scripts.ingest_pdf import ingest_pdf
from backend.app.generation.generator import generator
from backend.app.retrieval.hybrid import retriever

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Hardware Engineering Datasheet QA RAG Assistant Backend",
    version="1.0.0"
)

# Enable CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Structured Logging & Rate Limiting Middleware
REQUEST_COUNTS: Dict[str, List[float]] = {}
RATE_LIMIT_WINDOW = 60 # seconds
RATE_LIMIT_MAX = 30 # requests per minute

@app.middleware("http")
async def log_and_rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "127.0.0.1"
    now = time.time()
    
    # Rate Limiting Check
    timestamps = [t for t in REQUEST_COUNTS.get(client_ip, []) if now - t < RATE_LIMIT_WINDOW]
    if len(timestamps) >= RATE_LIMIT_MAX:
        return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded. Maximum 30 requests per minute."})
    timestamps.append(now)
    REQUEST_COUNTS[client_ip] = timestamps

    start_time = time.time()
    response = await call_next(request)
    duration_ms = round((time.time() - start_time) * 1000, 2)
    
    print(f"[API Log] {request.method} {request.url.path} - Status: {response.status_code} - Latency: {duration_ms}ms")
    return response

# Request Models
class QueryRequest(BaseModel):
    question: str

# API Endpoints
@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "engine": "Postgres (pgvector)" if db.use_postgres else "SQLite (local hybrid fallback)",
        "documents": len(db.list_documents())
    }

@app.get("/api/documents")
def get_documents():
    return db.list_documents()

@app.post("/api/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    # File Validation
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF datasheets are accepted.")

    # Save to temp file
    temp_dir = Path(tempfile.gettempdir())
    temp_path = temp_dir / file.filename
    contents = await file.read()

    # Size cap (20 MB)
    if len(contents) > 20 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File size exceeds maximum limit of 20MB.")

    with open(temp_path, "wb") as f:
        f.write(contents)

    # Check PDF encrypted / corrupt
    try:
        parser = PDFParser(str(temp_path))
        if parser.doc_pymupdf.is_encrypted:
            parser.close()
            raise HTTPException(status_code=400, detail="Encrypted PDFs are not supported. Please upload an unencrypted datasheet.")
        if parser.page_count > 50:
            parser.close()
            raise HTTPException(status_code=400, detail="Document exceeds maximum page count cap of 50 pages.")
        parser.close()
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid or corrupted PDF file: {str(e)}")

    # Ingest PDF
    try:
        ingest_pdf(str(temp_path))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")

    docs = db.list_documents()
    uploaded_doc = next((d for d in docs if d["filename"] == file.filename), None)
    return {"message": "Successfully ingested datasheet", "document": uploaded_doc}

@app.delete("/api/documents/{doc_id}")
def delete_document(doc_id: str):
    doc = db.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    db.delete_document(doc_id)
    return {"message": f"Deleted document '{doc['filename']}' and associated specs/chunks."}

@app.post("/api/query")
def process_query(req: QueryRequest):
    if not req.question or not req.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    
    start_t = time.time()
    result = generator.generate_answer(req.question)
    latency_ms = round((time.time() - start_t) * 1000, 2)
    
    result["latency_ms"] = latency_ms
    return result

@app.get("/api/compare")
def compare_documents(doc_ids: List[str] = Query(...)):
    """Generate structured spec comparison matrix for multiple selected document IDs."""
    if len(doc_ids) < 2:
        raise HTTPException(status_code=400, detail="Select at least 2 documents for comparison.")

    docs = [db.get_document(did) for did in doc_ids if db.get_document(did)]
    if not docs:
        raise HTTPException(status_code=404, detail="Selected documents not found.")

    # Gather specs per document
    spec_rows_by_name: Dict[str, Dict[str, Any]] = {}

    for doc in docs:
        conn = db.get_connection()
        if db.use_postgres:
            from psycopg2.extras import RealDictCursor
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("SELECT * FROM specs WHERE document_id = %s", (doc['id'],))
            s_rows = [dict(r) for r in cursor.fetchall()]
        else:
            import sqlite3
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM specs WHERE document_id = ?", (doc['id'],))
            s_rows = [dict(r) for r in cursor.fetchall()]
        conn.close()

        for s in s_rows:
            norm_name = s['name'].strip().lower()
            if norm_name not in spec_rows_by_name:
                spec_rows_by_name[norm_name] = {
                    "display_name": s['name'],
                    "unit_si": s.get('unit_si') or s.get('unit_raw') or '',
                    "values": {}
                }
            val_str = f"{s.get('value_raw')} {s.get('unit_raw', '')}".strip()
            if s.get('condition'):
                val_str += f" ({s['condition']})"
            spec_rows_by_name[norm_name]["values"][doc['id']] = val_str

    comparison_table = []
    for norm_name, data in spec_rows_by_name.items():
        row_entry = {
            "spec_name": data["display_name"],
            "unit": data["unit_si"],
            "values": {}
        }
        for doc in docs:
            doc_id = doc["id"]
            row_entry["values"][doc_id] = data["values"].get(doc_id, "not specified")
        comparison_table.append(row_entry)

    return {
        "documents": docs,
        "matrix": comparison_table
    }

@app.get("/api/pages/{filename}")
def serve_page_image(filename: str):
    file_path = settings.STORAGE_DIR / "pages" / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Page image not found.")
    return FileResponse(str(file_path), media_type="image/png")
