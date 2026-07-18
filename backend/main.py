"""
main.py — FastAPI Backend
Fully localized implementation using SQLite, local folders, and Mock AI.
No cloud dependencies. Real services can replace individual modules individually.
"""

import os
import io
import re
import json
import uuid
import logging
from datetime import datetime
from typing import Optional, List
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException, Request, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

import database
import auth
from ai_service import ai_service
from storage import storage_service

# ── Dependencies ──────────────────────────────────────────────────────────────

# Optional heavy imports — fail gracefully so the server boots without them
try:
    import fitz  # PyMuPDF
    HAS_PYMUPDF = True
except ImportError:
    HAS_PYMUPDF = False
    logging.warning("PyMuPDF not installed — PDF text extraction will fallback to text decoding")

# ── Logging & Config ──────────────────────────────────────────────────────────

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:3001,http://127.0.0.1:3000").split(",")

# ── App Initialisation ────────────────────────────────────────────────────────

app = FastAPI(
    title="ResolvPulse AI",
    description="Local-first operational intelligence backend",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    logger.info("Initializing SQLite database...")
    await database.init_db()
    logger.info("Seeding demo user...")
    await auth.ensure_demo_user()
    logger.info("✅ ResolvPulse AI Backend Started Successfully")

# ── Auth Helper Dependency ────────────────────────────────────────────────────

async def get_current_user(authorization: Optional[str] = Header(None)) -> dict:
    """Validate Bearer token and return user details from database."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authentication token")
    
    token = authorization.split(" ")[1]
    payload = auth.decode_token(token)
    if not payload or "sub" not in payload:
        raise HTTPException(status_code=401, detail="Authentication token has expired or is invalid")
    
    user = await auth.get_user_by_id(payload["sub"])
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    return user

# ── Schemas ───────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    email: str
    password: str
    displayName: str

class LoginRequest(BaseModel):
    email: str
    password: str

class AnalyzeTextRequest(BaseModel):
    text: str

# ── Routes: Auth ──────────────────────────────────────────────────────────────

@app.post("/api/auth/register")
async def register(req: RegisterRequest):
    try:
        user = await auth.create_user(req.email, req.password, req.displayName)
        token = auth.create_access_token(user["id"])
        return {"token": token, "user": user}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Registration error: {e}")
        raise HTTPException(status_code=500, detail="Database write error during sign up")

@app.post("/api/auth/login")
async def login(req: LoginRequest):
    user = await auth.authenticate(req.email, req.password)
    if not user:
        raise HTTPException(status_code=400, detail="Invalid email or password")
    token = auth.create_access_token(user["id"])
    return {"token": token, "user": user}

@app.get("/api/auth/me")
async def get_me(user: dict = Depends(get_current_user)):
    return {"user": user}

# ── Routes: File Operations ───────────────────────────────────────────────────

def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract using PyMuPDF and fallback to Tesseract OCR for scanned/image-only PDFs."""
    if not HAS_PYMUPDF:
        return file_bytes.decode("utf-8", errors="replace")
    
    text_parts = []
    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        for page in doc:
            page_text = page.get_text("text").strip()
            if page_text:
                text_parts.append(page_text)
        
        extracted = "\n\n".join(text_parts).strip()
        
        if not extracted:
            logger.info("PDF has no selectable text. Attempting Tesseract OCR...")
            try:
                import pytesseract
                from PIL import Image
                
                ocr_parts = []
                for page in doc:
                    pix = page.get_pixmap()
                    img_data = pix.tobytes("png")
                    img = Image.open(io.BytesIO(img_data))
                    ocr_text = pytesseract.image_to_string(img)
                    if ocr_text.strip():
                        ocr_parts.append(ocr_text.strip())
                ocr_extracted = "\n\n".join(ocr_parts).strip()
                if ocr_extracted:
                    return ocr_extracted
                else:
                    return "[Scanned PDF Detected - Empty Image. No text could be extracted via Tesseract OCR.]"
            except pytesseract.TesseractNotFoundError:
                logger.warning("Tesseract not installed or not in PATH.")
                return "[Scanned PDF Detected - OCR is unavailable: Tesseract OCR is not installed or configured in the system PATH. Please upload a clear text PDF or configure Tesseract-OCR on the host.]"
            except Exception as ocr_err:
                logger.error(f"OCR failed: {ocr_err}")
                return f"[Scanned PDF Detected - OCR error occurred: {str(ocr_err)}]"
                
        return extracted
    except Exception as e:
        logger.error(f"PyMuPDF failed, falling back: {e}")
        return file_bytes.decode("utf-8", errors="replace")


def clean_text(text: str) -> str:
    """Sanitise whitespace and layout structures."""
    text = re.sub(r'\r\n', '\n', text)
    text = re.sub(r'[^\S\n]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    """Save upload to local folder and store record in Database."""
    file_bytes = await file.read()
    if len(file_bytes) > 20 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large (Max 20MB)")

    filename = file.filename or "uploaded_file.txt"
    file_id, file_path = storage_service.save_file(file_bytes, filename)
    file_size = len(file_bytes)

    # Simple type detection
    file_type = "text/plain"
    if filename.endswith(".pdf"):
        file_type = "application/pdf"
    elif filename.endswith(".docx"):
        file_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    elif filename.endswith(".csv"):
        file_type = "text/csv"

    # Track in database
    async with database.get_db() as db:
        await db.execute(
            "INSERT INTO uploads (id, user_id, filename, file_path, file_type, file_size, status, created_at) VALUES (?,?,?,?,?,?,?,?)",
            (file_id, user["id"], filename, file_path, file_type, file_size, "extracted", database.now_iso()),
        )
        await db.commit()

    # Extract preview text
    try:
        if file_type == "application/pdf":
            text = extract_text_from_pdf(file_bytes)
        elif file_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
            # basic DOCX fallback
            try:
                import docx
                doc = docx.Document(io.BytesIO(file_bytes))
                text = "\n".join([p.text for p in doc.paragraphs])
            except Exception:
                text = file_bytes.decode("utf-8", errors="replace")
        else:
            text = file_bytes.decode("utf-8", errors="replace")
    except Exception as e:
        logger.error(f"Text extraction failed: {e}")
        text = f"[Text Extraction Failed: {str(e)}]"

    cleaned = clean_text(text)
    
    return {
        "file_id": file_id,
        "filename": filename,
        "characters": len(cleaned),
        "words": len(cleaned.split()),
        "text": cleaned,
        "status": "extracted",
    }

# ── Routes: AI Analysis ───────────────────────────────────────────────────────

@app.post("/api/analyze")
async def analyze_text(req: AnalyzeTextRequest, user: dict = Depends(get_current_user)):
    """Run Mock AI service on text and record report."""
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Document content cannot be empty")

    # Run AI
    analysis = ai_service.analyze(req.text)
    report_id = database.new_id()
    created = database.now_iso()

    # Save to SQLite
    async with database.get_db() as db:
        await db.execute(
            "INSERT INTO reports (id, user_id, original_text, analysis_json, created_at) VALUES (?,?,?,?,?)",
            (report_id, user["id"], req.text, json.dumps(analysis), created),
        )
        await db.commit()

    return {"report_id": report_id, "analysis": analysis}

@app.post("/api/analyze/{file_id}")
async def analyze_uploaded_file(file_id: str, user: dict = Depends(get_current_user)):
    """Analyze a previously saved local upload."""
    async with database.get_db() as db:
        async with db.execute("SELECT filename, file_path, file_type FROM uploads WHERE id = ? AND user_id = ?", (file_id, user["id"])) as cur:
            row = await cur.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Uploaded file record not found")

    file_bytes = storage_service.get_file(row["file_path"])
    if not file_bytes:
        raise HTTPException(status_code=404, detail="File binary not found on local disk")

    # Perform extraction
    file_type = row["file_type"]
    if file_type == "application/pdf":
        text = extract_text_from_pdf(file_bytes)
    else:
        text = file_bytes.decode("utf-8", errors="replace")

    cleaned = clean_text(text)
    analysis = ai_service.analyze(cleaned)
    report_id = database.new_id()
    created = database.now_iso()

    async with database.get_db() as db:
        # Save report
        await db.execute(
            "INSERT INTO reports (id, user_id, upload_id, filename, original_text, analysis_json, created_at) VALUES (?,?,?,?,?,?,?)",
            (report_id, user["id"], file_id, row["filename"], cleaned, json.dumps(analysis), created),
        )
        # Update upload status
        await db.execute("UPDATE uploads SET status = ?, report_id = ? WHERE id = ?", ("analyzed", report_id, file_id))
        await db.commit()

    return {"report_id": report_id, "analysis": analysis}

# ── Routes: Dashboard & History ────────────────────────────────────────────────

@app.get("/api/dashboard")
async def get_dashboard(user: dict = Depends(get_current_user)):
    """Read SQLite database and aggregate statistics."""
    async with database.get_db() as db:
        # Load user's reports
        async with db.execute(
            "SELECT analysis_json, filename, created_at FROM reports WHERE user_id = ? ORDER BY created_at DESC", 
            (user["id"],)
        ) as cur:
            rows = await cur.fetchall()

    if not rows:
        # Default empty dashboard structure
        return {
            "totalReports": 0,
            "criticalAlerts": 0,
            "complianceScore": 100,
            "riskScore": 0,
            "recentAlerts": [],
            "recentUploads": [],
        }

    total_reports = len(rows)
    latest_report = json.loads(rows[0]["analysis_json"])
    
    # Aggregated metrics/KPIs from latest report
    kpis = latest_report.get("kpis", {})
    recent_alerts = latest_report.get("critical_alerts", [])[:5]

    return {
        "totalReports": total_reports,
        "criticalAlerts": len([a for a in latest_report.get("critical_alerts", []) if a.get("severity") == "critical"]),
        "complianceScore": kpis.get("compliance_score", 90),
        "riskScore": kpis.get("risk_score", 30),
        "recentAlerts": recent_alerts,
        "recentUploads": [
            {"id": uuid.uuid4().hex[:8], "filename": r["filename"] or "AI Analysis", "status": "processed", "createdAt": r["created_at"]}
            for r in rows[:5]
        ],
    }

@app.get("/api/reports")
async def list_reports(page: int = 1, limit: int = 20, user: dict = Depends(get_current_user)):
    """Retrieve raw reports list from SQLite database."""
    async with database.get_db() as db:
        # Get count
        async with db.execute("SELECT COUNT(id) FROM reports WHERE user_id = ?", (user["id"],)) as cur:
            total = (await cur.fetchone())[0]

        # Get page
        offset = (page - 1) * limit
        async with db.execute(
            "SELECT id, filename, created_at, analysis_json FROM reports WHERE user_id = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset),
        ) as cur:
            rows = await cur.fetchall()

    items = []
    for r in rows:
        analysis = json.loads(r["analysis_json"])
        kpis = analysis.get("kpis", {})
        alerts = len(analysis.get("critical_alerts", []))
        items.append({
            "id": r["id"],
            "title": r["filename"] or f"Analysis — {r['created_at'][:10]}",
            "type": "AI Analysis",
            "date": r["created_at"],
            "status": "processed",
            "alerts": alerts,
            "riskScore": kpis.get("risk_score", 0),
        })

    return {"items": items, "total": total}

@app.get("/api/reports/{report_id}")
async def get_report(report_id: str, user: dict = Depends(get_current_user)):
    """Retrieve full analysis report by ID."""
    async with database.get_db() as db:
        async with db.execute(
            "SELECT id, filename, original_text, analysis_json, created_at FROM reports WHERE id = ? AND user_id = ?",
            (report_id, user["id"]),
        ) as cur:
            row = await cur.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Report not found")

    return {
        "id": row["id"],
        "filename": row["filename"],
        "originalText": row["original_text"],
        "analysis": json.loads(row["analysis_json"]),
        "createdAt": row["created_at"],
    }

# ── Routes: Searching & Exports ───────────────────────────────────────────────

@app.get("/api/search")
async def search(q: str, user: dict = Depends(get_current_user)):
    """Search for alerts, recommendations, or details across user's reports."""
    q_lower = q.lower().strip()
    if not q_lower:
        return []

    async with database.get_db() as db:
        async with db.execute("SELECT analysis_json, filename FROM reports WHERE user_id = ?", (user["id"],)) as cur:
            rows = await cur.fetchall()

    results = []
    for row in rows:
        analysis = json.loads(row["analysis_json"])
        # Check alerts
        for alert in analysis.get("critical_alerts", []):
            if q_lower in alert.get("title", "").lower() or q_lower in alert.get("description", "").lower():
                results.append({
                    "id": alert.get("id", str(uuid.uuid4())[:8]),
                    "type": "alert",
                    "title": alert.get("title"),
                    "subtitle": alert.get("description")[:80] + "...",
                    "severity": alert.get("severity"),
                })
        # Check recommendations
        for rec in analysis.get("recommendations", []):
            if q_lower in rec.get("title", "").lower() or q_lower in rec.get("description", "").lower():
                results.append({
                    "id": rec.get("id", str(uuid.uuid4())[:8]),
                    "type": "recommendation",
                    "title": rec.get("title"),
                    "subtitle": rec.get("description")[:80] + "...",
                    "severity": rec.get("priority"),
                })

    return results[:20]

@app.get("/api/export/{report_id}/csv")
async def export_csv(report_id: str, user: dict = Depends(get_current_user)):
    """Build download-friendly CSV detailing analysis outputs."""
    async with database.get_db() as db:
        async with db.execute("SELECT filename, analysis_json FROM reports WHERE id = ? AND user_id = ?", (report_id, user["id"])) as cur:
            row = await cur.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Report record not found")

    analysis = json.loads(row["analysis_json"])
    csv_rows = ["Section,Title,Severity/Priority,Details"]
    
    for alert in analysis.get("critical_alerts", []):
        csv_rows.append(f'Alerts,"{alert.get("title")}",{alert.get("severity")},"{alert.get("description")}"')
    for rec in analysis.get("recommendations", []):
        csv_rows.append(f'Recommendations,"{rec.get("title")}",{rec.get("priority")},"{rec.get("description")}"')
    for comp in analysis.get("compliance", []):
        csv_rows.append(f'Compliance,"{comp.get("regulation")}",{comp.get("priority")},"{comp.get("notes")}"')

    content = "\n".join(csv_rows)
    return StreamingResponse(
        io.BytesIO(content.encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=report_{report_id}.csv"},
    )

@app.get("/api/export/{report_id}/pdf")
async def export_pdf(report_id: str, user: dict = Depends(get_current_user)):
    """Mock operational summary PDF generation."""
    async with database.get_db() as db:
        async with db.execute("SELECT filename, analysis_json FROM reports WHERE id = ? AND user_id = ?", (report_id, user["id"])) as cur:
            row = await cur.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Report record not found")

    pdf_content = f"RESOLVPULSE AI REPORT SUMMARY\nReport ID: {report_id}\nDate: {datetime.utcnow().isoformat()}\nFilename: {row['filename']}\n\n[Full PDF Layout Generator Mock]"
    
    return StreamingResponse(
        io.BytesIO(pdf_content.encode("utf-8")),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=report_{report_id}.pdf"},
    )

@app.get("/")
async def health():
    return {
        "status": "online",
        "service": "ResolvPulse Local Server",
        "database": "sqlite",
        "pymupdf": HAS_PYMUPDF,
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
