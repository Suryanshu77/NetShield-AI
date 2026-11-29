import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = BASE_DIR / "storage"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        env_prefix="NETSHIELD_",
        extra="ignore",
    )

    app_name: str = "NetShield AI"
    environment: str = "development"
    debug: bool = False

    database_url: str = "postgresql+psycopg://netshield:netshield@localhost:5432/netshield"

    secret_key: str = "dev-only-change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    cors_origins: str = "http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def datasets_dir(self) -> Path:
        return STORAGE_DIR / "datasets"

    @property
    def captures_dir(self) -> Path:
        return STORAGE_DIR / "captures"

    @property
    def models_dir(self) -> Path:
        return STORAGE_DIR / "models"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

# Uppcoder (and similar platforms) provide DATABASE_URL without our prefix.
if not os.environ.get("NETSHIELD_DATABASE_URL") and os.environ.get("DATABASE_URL"):
    _database_url = os.environ["DATABASE_URL"]
    if _database_url.startswith("postgresql://"):
        _database_url = _database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    settings.database_url = _database_url
