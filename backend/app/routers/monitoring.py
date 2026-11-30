"""Module G: Deadline & Risk Monitoring endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.database import get_db
from app.services.monitoring_service import generate_monitoring_alerts, recheck_tender_via_tinyfish
from app.services.tinyfish_service import TinyFishAPIError

router = APIRouter(prefix="/api/monitoring", tags=["monitoring"])


@router.get("/alerts")
def get_monitoring_alerts():
    alerts = generate_monitoring_alerts()
    alerts.sort(key=lambda a: (a.get("acknowledged", False), a.get("created_at", "")), reverse=False)
    saved_tenders = [t for t in get_db().find_all("tenders") if t.get("is_saved")]
    return {"alerts": alerts, "saved_tenders": saved_tenders}


@router.post("/alerts/{alert_id}/acknowledge")
def acknowledge_alert(alert_id: str):
    db = get_db()
    alert = db.find_one("monitoring_alerts", {"alert_id": alert_id})
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert["acknowledged"] = True
    db.upsert_one("monitoring_alerts", {"alert_id": alert_id}, alert)
    return {"alert": alert}


@router.post("/recheck/{tender_id}")
async def recheck_saved_tender(tender_id: str):
    try:
        return await recheck_tender_via_tinyfish(tender_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except TinyFishAPIError as exc:
        raise HTTPException(status_code=exc.status_code or 502, detail=str(exc)) from exc
