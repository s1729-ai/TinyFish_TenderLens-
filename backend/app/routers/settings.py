"""Application settings & preferences endpoints (never exposes secret keys)."""
from __future__ import annotations

from fastapi import APIRouter

from app.config import get_settings
from app.database import get_db
from app.models.schemas import SettingsUpdateRequest, UserPreferences
from app.services.gemini_service import get_gemini_service
from app.services.tinyfish_service import get_tinyfish_service

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("")
def get_app_settings():
    db = get_db()
    pref_doc = db.find_one("users", {"user_id": "default_preferences"})
    prefs = pref_doc.get("preferences") if pref_doc else UserPreferences().model_dump()
    return {
        "preferences": prefs,
        "integrations": {
            "tinyfish_configured": get_tinyfish_service().is_configured(),
            "tinyfish_base_url": get_settings().tinyfish_base_url,
            "gemini_configured": get_gemini_service().is_configured(),
            "gemini_model": get_settings().gemini_model,
            "database_mode": db.mode,
            "database_error": db.connection_error,
        },
    }


@router.put("")
def update_app_settings(payload: SettingsUpdateRequest):
    db = get_db()
    settings = get_settings()

    if payload.gemini_api_key is not None and payload.gemini_api_key.strip():
        settings.gemini_api_key = payload.gemini_api_key.strip()
    if payload.mongodb_uri is not None and payload.mongodb_uri.strip():
        settings.mongodb_uri = payload.mongodb_uri.strip()
        db.connect(settings.mongodb_uri)

    existing = db.find_one("users", {"user_id": "default_preferences"}) or {"user_id": "default_preferences", "preferences": UserPreferences().model_dump()}
    prefs = existing.get("preferences", {})
    if payload.preferred_states is not None:
        prefs["preferred_states"] = payload.preferred_states
    if payload.preferred_categories is not None:
        prefs["preferred_categories"] = payload.preferred_categories
    if payload.min_budget_inr is not None:
        prefs["min_budget_inr"] = payload.min_budget_inr
    if payload.max_budget_inr is not None:
        prefs["max_budget_inr"] = payload.max_budget_inr

    existing["preferences"] = prefs
    db.upsert_one("users", {"user_id": "default_preferences"}, existing)
    return get_app_settings()
