"""Module A & E: Tender Discovery, listing, detail, save, and scoring endpoints."""
from __future__ import annotations

import asyncio
from typing import Optional
from fastapi import APIRouter, HTTPException, Query

from app.database import get_db
from app.models.schemas import TenderDiscoveryRequest
from app.services.discovery_service import PORTAL_DIRECTORY, execute_discovery_background, run_tender_discovery
from app.services.monitoring_service import generate_monitoring_alerts
from app.services.scoring_service import compute_opportunity_score

router = APIRouter(prefix="/api/tenders", tags=["tenders"])


@router.get("/portals")
def list_supported_portals():
    return {"portals": [{"key": k, **v} for k, v in PORTAL_DIRECTORY.items()]}


@router.post("/discover")
async def discover_tenders(payload: TenderDiscoveryRequest):
    init = await run_tender_discovery(payload)
    asyncio.create_task(execute_discovery_background(init["run_id"], payload))
    return init


@router.get("")
def list_tenders(
    search: Optional[str] = Query(default=None),
    state: Optional[str] = Query(default=None),
    saved_only: bool = Query(default=False),
    min_score: Optional[int] = Query(default=None),
):
    db = get_db()
    tenders = db.find_all("tenders")
    results = []
    q = (search or "").strip().lower()
    st = (state or "").strip().lower()
    for t in tenders:
        if saved_only and not t.get("is_saved"):
            continue
        if st and st not in (t.get("state") or "").lower() and st not in (t.get("location") or "").lower():
            continue
        if q:
            hay = f"{t.get('title','')} {t.get('authority','')} {t.get('location','')} {t.get('reference_number','')} {t.get('category','')}".lower()
            if q not in hay:
                continue
        if min_score is not None:
            sc = (t.get("score") or {}).get("overall_score", 0)
            if sc < min_score:
                continue
        results.append(t)

    results.sort(key=lambda x: ((x.get("score") or {}).get("overall_score", 0), x.get("created_at", "")), reverse=True)
    return {"tenders": results, "total": len(results)}


@router.get("/{tender_id}")
def get_tender(tender_id: str):
    tender = get_db().find_one("tenders", {"tender_id": tender_id})
    if not tender:
        raise HTTPException(status_code=404, detail="Tender not found")
    return {"tender": tender}


@router.post("/{tender_id}/save")
def toggle_save_tender(tender_id: str, saved: Optional[bool] = None):
    db = get_db()
    tender = db.find_one("tenders", {"tender_id": tender_id})
    if not tender:
        raise HTTPException(status_code=404, detail="Tender not found")
    new_val = (not tender.get("is_saved", False)) if saved is None else saved
    tender["is_saved"] = new_val
    db.upsert_one("tenders", {"tender_id": tender_id}, tender)
    generate_monitoring_alerts()
    return {"tender_id": tender_id, "is_saved": new_val}


@router.post("/{tender_id}/score")
def score_tender(tender_id: str, vendor_id: Optional[str] = None):
    db = get_db()
    tender = db.find_one("tenders", {"tender_id": tender_id})
    if not tender:
        raise HTTPException(status_code=404, detail="Tender not found")
    vendor = db.find_one("vendors", {"vendor_id": vendor_id}) if vendor_id else None
    score = compute_opportunity_score(tender, vendor=vendor).model_dump()
    tender["score"] = score
    db.upsert_one("tenders", {"tender_id": tender_id}, tender)
    return {"tender_id": tender_id, "score": score}


@router.delete("/{tender_id}")
def delete_tender(tender_id: str):
    deleted = get_db().delete_one("tenders", {"tender_id": tender_id})
    if not deleted:
        raise HTTPException(status_code=404, detail="Tender not found")
    return {"deleted": True, "tender_id": tender_id}
