"""Authentication & user profile endpoints."""
from __future__ import annotations

import hashlib
import hmac
import uuid
from fastapi import APIRouter, HTTPException

from app.config import get_settings
from app.database import get_db
from app.models.schemas import LoginRequest, RegisterRequest, UserPreferences, UserProfile, utc_now_iso

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _hash_password(password: str) -> str:
    secret = get_settings().jwt_secret.encode("utf-8")
    return hmac.new(secret, password.encode("utf-8"), hashlib.sha256).hexdigest()


def _make_token(user_id: str, email: str) -> str:
    secret = get_settings().jwt_secret.encode("utf-8")
    sig = hmac.new(secret, f"{user_id}:{email}".encode("utf-8"), hashlib.sha256).hexdigest()[:24]
    return f"tl_{user_id}_{sig}"


@router.post("/register")
def register(payload: RegisterRequest):
    db = get_db()
    email = payload.email.strip().lower()
    if db.find_one("users", {"email": email}):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user = UserProfile(
        user_id=f"usr_{uuid.uuid4().hex[:10]}",
        name=payload.name.strip(),
        email=email,
        organization=payload.organization.strip(),
        preferences=UserPreferences(),
        created_at=utc_now_iso(),
    ).model_dump()
    stored = {**user, "password_hash": _hash_password(payload.password)}
    db.upsert_one("users", {"email": email}, stored)
    return {"token": _make_token(user["user_id"], email), "user": user}


@router.post("/login")
def login(payload: LoginRequest):
    db = get_db()
    email = payload.email.strip().lower()
    existing = db.find_one("users", {"email": email})
    if not existing:
        # Allow quick demo login for default demo account if requested
        if email == "demo@tenderlens.ai" and payload.password == "demo1234":
            user = UserProfile(
                user_id="usr_demo_analyst",
                name="Aarav Sharma",
                email="demo@tenderlens.ai",
                organization="Bharat Infra & Cloud Systems Pvt. Ltd.",
                role="Lead Procurement Officer",
            ).model_dump()
            db.upsert_one("users", {"email": email}, {**user, "password_hash": _hash_password("demo1234")})
            return {"token": _make_token(user["user_id"], email), "user": user}
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    if existing.get("password_hash") != _hash_password(payload.password):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    safe_user = {k: v for k, v in existing.items() if k != "password_hash"}
    return {"token": _make_token(safe_user["user_id"], email), "user": safe_user}
