"""Saglik kontrolu (health check) endpoint'i."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings

router = APIRouter(tags=["health"])


@router.get("/health", summary="Sistem saglik kontrolu")
def health_check(settings: Settings = Depends(get_settings)) -> dict:
    """Servis adi, surum, aktif AI modu ve UTC zaman damgasini dondurur."""
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
        "ai_modes": {
            "vision": settings.VISION_MODEL_MODE,
            "xai": settings.XAI_MODEL_MODE,
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
