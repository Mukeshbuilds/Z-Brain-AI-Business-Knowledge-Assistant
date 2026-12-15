from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve Z-Brain/.env (two levels up from backend/app/config.py -> Z-Brain/.env)
_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    DATABASE_URL: str = ""
    DATABASE_POOLER_URL: str = ""

    # Supabase
    SUPABASE_URL: str
    SUPABASE_SERVICE_ROLE_KEY: str
    SUPABASE_ANON_KEY: str = ""
    STORAGE_BUCKET: str = "company-documents"

    # Gemini AI
    GEMINI_API_KEY: str
    GEMINI_API_KEY_BACKUP: str = ""
    EMBEDDING_MODEL: str = "gemini-embedding-001"
    EMBEDDING_DIMENSIONS: int = 768
    CHAT_MODEL: str = "gemini-3.5-flash-lite"

    # App & Security
    APP_NAME: str = "Z-Brain API"
    APP_ENV: str = "development"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    FRONTEND_URL: str = "http://localhost:5173"
    MAX_UPLOAD_SIZE_MB: int = 20

    # Optional SMTP for custom welcome emails (Supabase Auth also sends signup emails)
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""

    @property
    def active_database_url(self) -> str:
        """Prefer DATABASE_POOLER_URL for IPv4 pooler connectivity on Render/Windows."""
        return self.DATABASE_POOLER_URL or self.DATABASE_URL

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def gemini_api_keys(self) -> List[str]:
        return [k.strip() for k in (self.GEMINI_API_KEY, self.GEMINI_API_KEY_BACKUP) if k and k.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
