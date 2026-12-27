"""Ruzgar ve arazi egimi tabanli yangin yayilim vektoru API endpoint'i."""

from fastapi import APIRouter

from app.core.security import validate_turkey_coordinates
from app.schemas.spread import SpreadPredictRequest, SpreadPredictResponse
from app.services.spread_vector import predict_fire_spread

router = APIRouter(prefix="/spread", tags=["spread"])


@router.post(
    "/predict",
    response_model=SpreadPredictResponse,
    summary="Yangin yayilim vektoru ve ilerleme hizi tahmini",
)
def predict_spread(payload: SpreadPredictRequest) -> SpreadPredictResponse:
    """Ruzgar azimutu, ruzgar hizi ve arazi egimine gore yayilim vektoru (GeoJSON LineString) uretir."""
    validate_turkey_coordinates(payload.lat, payload.lon)
    return predict_fire_spread(payload)
