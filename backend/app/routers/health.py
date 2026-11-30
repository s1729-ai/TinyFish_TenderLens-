"""Health and system status endpoints."""
from fastapi import APIRouter

from app.database import get_db
from app.services.gemini_service import get_gemini_service
from app.services.tinyfish_service import get_tinyfish_service

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health_check():
    db = get_db()
    tinyfish = get_tinyfish_service()
    gemini = get_gemini_service()
    return {
        "status": "ok",
        "database_mode": db.mode,
        "database_error": db.connection_error,
        "tinyfish_configured": tinyfish.is_configured(),
        "gemini_configured": gemini.is_configured(),
    }
