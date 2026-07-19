"""Application settings loaded from the environment / .env (pydantic-settings)."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Secrets / auth
    jwt_secret: str = "dev-insecure-change-me"
    cred_encryption_key: str = ""  # Fernet key; required for credential storage

    # LLM
    gemini_api_key: str = ""
    llm_model: str = "gemini-flash-latest"
    llm_fallback: str = ""  # "" | "groq"
    groq_api_key: str = ""

    # Browser automation
    headless: bool = False

    # Storage
    database_url: str = "sqlite+aiosqlite:///./data/app.db"

    # JWT
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days

    # CORS
    frontend_origin: str = "http://localhost:3000"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
