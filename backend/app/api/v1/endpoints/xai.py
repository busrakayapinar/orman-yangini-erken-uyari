"""SHAP / ozellik onemi tabanli aciklanabilir yapay zeka (XAI) API endpoint'i."""

from fastapi import APIRouter, HTTPException, status

from app.core.security import validate_turkey_coordinates
from app.schemas.xai import XAIExplainRequest, XAIExplainResponse
from app.services.xai_explainer import explain_risk

router = APIRouter(prefix="/xai", tags=["xai"])


@router.post(
    "/explain",
    response_model=XAIExplainResponse,
    summary="Risk skoru icin SHAP ozellik katkilari ve Turkce gerekce ozeti uret",
)
def explain_risk_score(payload: XAIExplainRequest) -> XAIExplainResponse:
    """Risk skoruna etki eden 6 ozelligin pozitif/negatif katkisini ve Turkce ozetini dondurur."""
    if (payload.lat is None) ^ (payload.lon is None):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="lat ve lon koordinatlari birlikte saglanmalidir.",
        )

    if payload.lat is not None and payload.lon is not None:
        validate_turkey_coordinates(payload.lat, payload.lon)

    return explain_risk(payload)
