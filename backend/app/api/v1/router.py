"""API v1 ana yonlendiricisi."""

from fastapi import APIRouter

from app.api.v1.endpoints.access import router as access_router
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.dispatch import router as dispatch_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.reports import router as reports_router
from app.api.v1.endpoints.risk import router as risk_router
from app.api.v1.endpoints.spread import router as spread_router
from app.api.v1.endpoints.xai import router as xai_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(risk_router)
api_router.include_router(spread_router)
api_router.include_router(access_router)
api_router.include_router(dispatch_router)
api_router.include_router(reports_router)
api_router.include_router(xai_router)
