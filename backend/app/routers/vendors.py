"""Module C: Vendor Intelligence Agent endpoints."""
from __future__ import annotations

import asyncio
from fastapi import APIRouter, HTTPException

from app.database import get_db
from app.models.schemas import VendorResearchRequest
from app.services.vendor_service import execute_vendor_research_background, start_vendor_research

router = APIRouter(prefix="/api/vendors", tags=["vendors"])


@router.post("/research")
async def research_vendor(payload: VendorResearchRequest):
    init = await start_vendor_research(payload)
    asyncio.create_task(execute_vendor_research_background(init["run_id"], payload))
    return init


@router.get("")
def list_vendors():
    vendors = get_db().find_all("vendors")
    vendors.sort(key=lambda v: v.get("last_researched", ""), reverse=True)
    return {"vendors": vendors}


@router.get("/{vendor_id}")
def get_vendor(vendor_id: str):
    vendor = get_db().find_one("vendors", {"vendor_id": vendor_id})
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")
    return {"vendor": vendor}
