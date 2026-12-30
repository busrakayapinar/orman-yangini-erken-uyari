"""Tip guvenli uygulama konfigurasyonu (pydantic-settings)."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    """Ortam degiskenlerinden okunan uygulama ayarlari."""

    model_config = SettingsConfigDict(
        env_file=(str(_ROOT_ENV), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    APP_NAME: str = "OGM & STK Orman Yangini Erken Uyari Sistemi"
    APP_VERSION: str = "0.1.0"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # Security & RBAC
    SECRET_KEY: str = Field(default="dev-only-change-in-production-secret-key")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    # Bos ise OGM_OPERATOR kaydi tamamen kapalidir
    OPERATOR_INVITE_CODE: str = ""

    # Hesap deposu ve dogrulama e-postasi. DATABASE_URL bos ise hesaplar yalnizca bellekte tutulur
    DATABASE_URL: str = ""
    BREVO_API_KEY: str = ""
    MAIL_FROM: str = ""
    ALLOWED_ORIGINS: str = "http://localhost:5173,http://localhost:3000"
    RATE_LIMIT_PER_MINUTE: int = 60

    # Geospatial & Upload Guardrails (Turkiye Bounding Box)
    TR_MIN_LAT: float = 35.8
    TR_MAX_LAT: float = 42.2
    TR_MIN_LON: float = 25.6
    TR_MAX_LON: float = 44.9
    MAX_UPLOAD_MB: int = 5

    # Performance & AI Modes
    CACHE_TTL_SECONDS: int = 300
    VISION_MODEL_MODE: str = "lightweight"
    XAI_MODEL_MODE: str = "shap_fast"

    @property
    def allowed_origins_list(self) -> List[str]:
        """Virgulle ayrilmis CORS izinli kaynaklari liste olarak dondurur."""
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Onbellekli Settings ornegi dondurur."""
    return Settings()
