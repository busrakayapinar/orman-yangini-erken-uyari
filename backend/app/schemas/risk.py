"""Yangin risk skoru ve GeoJSON harita katmani Pydantic v2 semalari."""

from datetime import datetime
from enum import Enum
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class RiskLevel(str, Enum):
    """Operasyonel yangin risk seviyeleri."""

    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class RiskEvaluationRequest(BaseModel):
    """Tekil veya bolgesel yangin riski hesaplama istegi."""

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
        description="NDVI kuruluk indeksi (0: nemli bitki ortusu, 1: asiri kuru/yanici)",
    )
    thermal_anomaly: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Uydu termal anomali yogunlugu (0..1)",
    )


class RiskComponentBreakdown(BaseModel):
    """Risk skoruna katki saglayan normalize alt bilesenler (0..100 olceginde katki)."""

    temperature_factor: float = Field(..., ge=0.0, le=100.0)
    humidity_factor: float = Field(..., ge=0.0, le=100.0)
    wind_factor: float = Field(..., ge=0.0, le=100.0)
    ndvi_dryness_factor: float = Field(..., ge=0.0, le=100.0)
    thermal_anomaly_factor: float = Field(..., ge=0.0, le=100.0)


class RiskEvaluationResponse(BaseModel):
    """Yangin riski hesaplama yaniti."""

    region_id: Optional[str] = Field(default=None, description="Bolge kodu")
    risk_score: float = Field(..., ge=0.0, le=100.0, description="0-100 arasi risk skoru")
    risk_level: RiskLevel = Field(..., description="Operasyonel risk seviyesi")
    components: RiskComponentBreakdown = Field(..., description="Bilesen bazli katki dagilimi")
    cached: bool = Field(default=False, description="Sonucun TTL onbellekten gelip gelmedigi")
    evaluated_at: datetime = Field(..., description="Hesaplama zamani (UTC)")


class GeoJSONGeometry(BaseModel):
    """GeoJSON geometri nesnesi."""

    type: str = Field(..., description="Geometri tipi (Polygon, MultiPolygon, Point)")
    coordinates: Any = Field(..., description="WGS84 koordinat dizisi")


class RegionRiskProperties(BaseModel):
    """GeoJSON Feature icindeki orman bolgesi ve risk ozellikleri."""

    region_id: str
    name: str
    province: str
    temperature_c: float
    relative_humidity: float
    wind_speed_kmh: float
    ndvi_dryness: float
    thermal_anomaly: float
    risk_score: float = Field(..., ge=0.0, le=100.0)
    risk_level: RiskLevel


class GeoJSONFeature(BaseModel):
    """GeoJSON Feature nesnesi."""

    type: Literal["Feature"] = "Feature"
    geometry: GeoJSONGeometry
    properties: RegionRiskProperties


class RiskRegionsFeatureCollection(BaseModel):
    """Orman bolgeleri risk haritasi icin GeoJSON FeatureCollection yaniti."""

    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[GeoJSONFeature]
    cached: bool = Field(default=False, description="Sonucun TTL onbellekten gelip gelmedigi")
    generated_at: datetime = Field(..., description="Uretim zamani (UTC)")
