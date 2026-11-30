"""TenderLens FastAPI application entrypoint."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import get_db
from app.routers import (
    agents,
    analyzer,
    auth,
    comparison,
    compliance,
    dashboard,
    health,
    monitoring,
    settings,
    tenders,
    vendors,
)
from app.services.seed_service import seed_demo_data_if_empty

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    cfg = get_settings()
    cfg.resolved_upload_dir.mkdir(parents=True, exist_ok=True)
    get_db()
    seed_demo_data_if_empty()
    yield


app = FastAPI(
    title="TenderLens — AI Procurement Intelligence API",
    version="1.0.0",
    description="Autonomous procurement intelligence backend powered by TinyFish Web Agent API & Gemini.",
    lifespan=lifespan,
)

cfg = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=cfg.cors_origin_list + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(tenders.router)
app.include_router(analyzer.router)
app.include_router(vendors.router)
app.include_router(compliance.router)
app.include_router(comparison.router)
app.include_router(monitoring.router)
app.include_router(agents.router)
app.include_router(settings.router)


@app.get("/")
def root():
    return {
        "name": "TenderLens API",
        "tagline": "From Tender Discovery to Intelligent Procurement Decisions.",
        "docs": "/docs",
    }
