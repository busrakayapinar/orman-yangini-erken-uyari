"""Su kaynaklari ve orman yollarina Altin Dakika erisim analizi API endpoint'i."""

from fastapi import APIRouter

from app.core.security import validate_turkey_coordinates
from app.schemas.access import AccessAnalysisRequest, AccessAnalysisResponse
from app.services.access_routing import analyze_golden_minute_access

router = APIRouter(prefix="/access", tags=["access"])


@router.post(
    "/golden-minute",
    response_model=AccessAnalysisResponse,
    summary="Altin Dakika su kaynagi ve orman yolu erisim analizi",
)
def evaluate_golden_minute_access(
    payload: AccessAnalysisRequest,
) -> AccessAnalysisResponse:
    """En yakin su ikmal noktasi, orman yolu baglanti mesafesi ve <= 15 dk hedefini hesaplar."""
    validate_turkey_coordinates(payload.lat, payload.lon)
    return analyze_golden_minute_access(payload)
