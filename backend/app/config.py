"""Application configuration loaded exclusively on the backend."""
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # TinyFish Web Agent API
    tinyfish_api_key: str = ""
    tinyfish_base_url: str = "https://agent.tinyfish.ai"
    tinyfish_timeout_seconds: int = 180

    # Gemini AI API
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    # Storage & MongoDB Atlas
    storage_mode: str = "temporary"  # temporary | mongodb | auto
    mongodb_uri: str = ""
    mongodb_db_name: str = "tenderlens"

    # Security & App
    jwt_secret: str = "tenderlens-dev-secret"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    upload_dir: str = "./uploads"
    local_db_path: str = "./data/local_db.json"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def resolved_upload_dir(self) -> Path:
        p = Path(self.upload_dir)
        return p if p.is_absolute() else (BACKEND_ROOT / p).resolve()

    @property
    def resolved_local_db_path(self) -> Path:
        p = Path(self.local_db_path)
        return p if p.is_absolute() else (BACKEND_ROOT / p).resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()
