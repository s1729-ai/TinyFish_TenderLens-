"""Module B: PDF Tender Document Analyzer endpoints."""
from __future__ import annotations

import shutil
import uuid
from typing import Optional
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from app.config import get_settings
from app.database import get_db
from app.services.analyzer_service import analyze_uploaded_pdf
from app.services.seed_service import generate_sample_tender_pdf

router = APIRouter(prefix="/api/analyzer", tags=["analyzer"])


@router.post("/upload")
async def upload_and_analyze_pdf(
    file: UploadFile = File(...),
    tender_id: Optional[str] = Form(default=None),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    upload_dir = get_settings().resolved_upload_dir
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex[:8]}_{file.filename.replace(' ', '_')}"
    dest = upload_dir / safe_name

    with dest.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        result = analyze_uploaded_pdf(dest, file.filename, tender_id=tender_id or None)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"PDF analysis failed: {exc}") from exc


@router.post("/analyze-sample")
def analyze_sample_pdf(tender_id: Optional[str] = None):
    pdf_path = generate_sample_tender_pdf()
    return analyze_uploaded_pdf(pdf_path, pdf_path.name, tender_id=tender_id)


@router.get("/sample-pdf")
def download_sample_pdf():
    pdf_path = generate_sample_tender_pdf()
    return FileResponse(path=str(pdf_path), filename=pdf_path.name, media_type="application/pdf")


@router.get("/documents")
def list_analyzed_documents():
    docs = get_db().find_all("documents")
    docs.sort(key=lambda d: d.get("uploaded_at", ""), reverse=True)
    return {"documents": docs}
