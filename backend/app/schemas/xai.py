"""SHAP / ozellik onemi tabanli aciklanabilir yapay zeka (XAI) Pydantic v2 semalari."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.schemas.risk import RiskLevel


class XAIExplainRequest(BaseModel):
    """Belirli bir bolge veya nokta icin risk skoru aciklama istegi."""

    region_id: Optional[str] = Field(
        default=None,
        max_length=64,
        description="Opsiyonel orman bolgesi kodu (orn. MUGLA-MARMARIS)",
    )
    lat: Optional[float] = Field(default=None, description="Enlem (WGS84, Turkiye sinirlari)")
    lon: Optional[float] = Field(default=None, description="Boylam (WGS84, Turkiye sinirlari)")
    temperature_c: float = Field(..., ge=-30.0, le=60.0, description="Hava sicakligi (°C)")
    relative_humidity: float = Field(..., ge=0.0, le=100.0, description="Bagil nem (%)")
    wind_speed_kmh: float = Field(..., ge=0.0, le=200.0, description="Ruzgar hizi (km/sa)")
    ndvi_dryness: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="NDVI kuruluk indeksi (0: nemli bitki ortusu, 1: asiri kuru)",
    )
    thermal_anomaly: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Uydu termal anomali yogunlugu (0..1)",
    )
    slope_deg: float = Field(
        default=0.0,
        ge=0.0,
        le=60.0,
        description="Arazi egimi (derece, 0..60)",
    )


class FeatureContribution(BaseModel):
    """Tekil bir ozelligin baz skora gore pozitif veya negatif SHAP katkisi."""

    feature_key: str = Field(..., description="Ozellik teknik anahtari")
    feature_label_tr: str = Field(..., description="Karar vericiye gosterilen Turkce ozellik adi")
    value: float = Field(..., description="Girdi ozellik degeri")
    unit: str = Field(..., description="Olcu birimi")
    baseline_value: float = Field(..., description="Referans baz iklimsel/arazi degeri")
    shap_value: float = Field(
        ...,
        description="Baz skora gore pozitif (+) veya negatif (-) risk skoru katkisi",
    )
    direction: Literal["positive", "negative", "neutral"] = Field(
        ...,
        description="Katki yonu (riski artiran/azaltan/notr)",
    )
    share_percent: float = Field(
        ...,
        ge=0.0,
        le=100.0,
        description="Toplam mutlak katki icindeki yuzdesel pay (%)",
    )


class XAIExplainResponse(BaseModel):
    """Risk skoru icin sayisal SHAP katkilari ve Turkce gerekce ozeti yaniti."""

    region_id: Optional[str] = Field(default=None, description="Bolge kodu")
    base_score: float = Field(..., ge=0.0, le=100.0, description="Referans baz risk skoru")
    risk_score: float = Field(..., ge=0.0, le=100.0, description="Nihai risk skoru (0..100)")
    risk_level: RiskLevel = Field(..., description="Operasyonel risk seviyesi")
    total_contribution: float = Field(
        ...,
        description="Baz skordan sapma miktari (risk_score - base_score)",
    )
    contributions: list[FeatureContribution] = Field(
        ...,
        description="Mutlak katki buyuklugune gore sirali ozellik katkilari",
    )
    top_drivers: list[str] = Field(
        ...,
        description="Riski en cok etkileyen baslica ozelliklerin Turkce adlari",
    )
    summary_tr: str = Field(
        ...,
        description="Karar verici icin insan tarafindan okunabilir Turkce gerekce ozeti",
    )
    model_mode: str = Field(..., description="Kullanilan XAI hesaplama modu")
    explained_at: datetime = Field(..., description="Aciklama uretim zamani (UTC)")
