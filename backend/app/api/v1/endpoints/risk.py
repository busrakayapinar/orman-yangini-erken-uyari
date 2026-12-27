"""Yangin risk skoru ve GeoJSON bolge katmani API endpoint'leri."""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status

from app.core.security import validate_turkey_coordinates
from app.schemas.risk import (
    RiskEvaluationRequest,
    RiskEvaluationResponse,
    RiskLevel,
    RiskRegionsFeatureCollection,
)
from app.services.risk_engine import evaluate_risk, get_regions_risk_geojson

router = APIRouter(prefix="/risk", tags=["risk"])


@router.get(
    "/regions",
    response_model=RiskRegionsFeatureCollection,
    summary="Orman bolgeleri GeoJSON risk haritasi",
)
def list_risk_regions(
    min_level: Optional[RiskLevel] = Query(
        default=None,
        description="Minimum operasyonel risk seviyesi filtresi",
    ),
    province: Optional[str] = Query(
        default=None,
        max_length=64,
        description="Il adina gore filtrele (orn. Mugla)",
    ),
) -> RiskRegionsFeatureCollection:
    """Orman bolgeleri icin vektorlestirilmis risk skorlarini GeoJSON FeatureCollection olarak dondurur."""
    return get_regions_risk_geojson(min_level=min_level, province=province)


@router.post(
    "/evaluate",
    response_model=RiskEvaluationResponse,
    summary="Anlik meteoroloji ve NDVI verisiyle risk skoru hesapla",
)
def evaluate_point_risk(payload: RiskEvaluationRequest) -> RiskEvaluationResponse:
    """Verilen meteorolojik, NDVI ve termal anomali girdilerinden 0-100 risk skoru uretir."""
    if (payload.lat is None) ^ (payload.lon is None):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="lat ve lon koordinatlari birlikte saglanmalidir.",
        )

    if payload.lat is not None and payload.lon is not None:
        validate_turkey_coordinates(payload.lat, payload.lon)

    return evaluate_risk(payload)
