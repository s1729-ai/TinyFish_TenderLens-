"""Module D: Intelligent Compliance Checker endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.database import get_db
from app.models.schemas import ComplianceCheckRequest
from app.services.compliance_service import run_compliance_check

router = APIRouter(prefix="/api/compliance", tags=["compliance"])


@router.post("/check")
def check_compliance(payload: ComplianceCheckRequest):
    db = get_db()
    tender = db.find_one("tenders", {"tender_id": payload.tender_id})
    if not tender:
        raise HTTPException(status_code=404, detail="Tender not found")
    vendor = db.find_one("vendors", {"vendor_id": payload.vendor_id})
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")
    report = run_compliance_check(tender, vendor, payload.additional_vendor_docs)
    return {"report": report.model_dump()}


@router.get("/reports")
def list_compliance_reports():
    reports = get_db().find_all("compliance_reports")
    reports.sort(key=lambda r: r.get("created_at", ""), reverse=True)
    return {"reports": reports}


@router.get("/reports/{report_id}")
def get_compliance_report(report_id: str):
    report = get_db().find_one("compliance_reports", {"report_id": report_id})
    if not report:
        raise HTTPException(status_code=404, detail="Compliance report not found")
    return {"report": report}
