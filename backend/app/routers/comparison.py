"""Module F: Tender Comparison endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.database import get_db
from app.models.schemas import TenderCompareRequest
from app.services.comparison_service import compare_tenders

router = APIRouter(prefix="/api/comparison", tags=["comparison"])


@router.post("")
def run_comparison(payload: TenderCompareRequest):
    db = get_db()
    tenders = []
    for tid in payload.tender_ids:
        t = db.find_one("tenders", {"tender_id": tid})
        if t:
            tenders.append(t)
    if len(tenders) < 2:
        raise HTTPException(status_code=400, detail="Select at least 2 valid tenders to compare.")
    vendor = db.find_one("vendors", {"vendor_id": payload.vendor_id}) if payload.vendor_id else None
    return compare_tenders(tenders, vendor=vendor)
