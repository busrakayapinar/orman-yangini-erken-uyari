"""Ruzgar ve arazi egimi tabanli yangin yayilim vektoru Pydantic v2 semalari."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class SpreadPredictRequest(BaseModel):
    """Yangin yayilim vektoru ve ilerleme hizi tahmin istegi."""

    region_id: Optional[str] = Field(
        default=None,
        max_length=64,
        description="Opsiyonel orman bolgesi kodu (orn. MUGLA-MARMARIS)",
    )
    lat: float = Field(..., description="Baslangic enlemi (WGS84, Turkiye sinirlari)")
    lon: float = Field(..., description="Baslangic boylami (WGS84, Turkiye sinirlari)")
    wind_azimuth_deg: float = Field(
        ...,
        ge=0.0,
        le=360.0,
        description="Ruzgarin yayilimi ittigi azimut acisi (0-360°, 0: Kuzey, 90: Dogu)",
    )
    wind_speed_kmh: float = Field(
        ...,
        ge=0.0,
        le=200.0,
        description="Ruzgar hizi (km/sa)",
    )
    slope_percent: float = Field(
        default=0.0,
        ge=0.0,
        le=200.0,
        description="Arazi egim yuzdesi (%)",
    )
    upslope_azimuth_deg: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=360.0,
        description="Yokus yukari tirmanis azimut acisi (0-360°). Bos birakilirsa baki veya ruzgar yonu kullanilir.",
    )
    aspect_deg: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=360.0,
        description="Arazi bakisi (egimin baktigi yon, 0-360°). Yokus yukari yon (aspect + 180) % 360 olarak alinir.",
    )
    fuel_dryness_factor: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Yanici madde kuruluk katsayisi (0: nemli, 1: asiri kuru)",
    )
    horizon_minutes: int = Field(
        default=60,
        ge=5,
        le=360,
        description="Yayilim vektoru projeksiyon suresi (dakika)",
    )


class CoordinatePoint(BaseModel):
    """WGS84 cografi koordinat noktasi."""

    lat: float
    lon: float


class SpreadLineStringGeometry(BaseModel):
    """GeoJSON LineString geometri nesnesi."""

    type: Literal["LineString"] = "LineString"
    coordinates: list[list[float]] = Field(
        ...,
        min_length=2,
        description="[[baslangic_lon, baslangic_lat], [bitis_lon, bitis_lat]]",
    )


class SpreadVectorProperties(BaseModel):
    """GeoJSON LineString Feature icindeki yayilim vektoru ozellikleri."""

    region_id: Optional[str] = None
    bearing_deg: float = Field(..., ge=0.0, le=360.0)
    spread_rate_m_per_min: float = Field(..., ge=0.0)
    spread_rate_kmh: float = Field(..., ge=0.0)
    projected_distance_m: float = Field(..., ge=0.0)
    horizon_minutes: int = Field(..., ge=5, le=360)
    wind_azimuth_deg: float
    wind_speed_kmh: float
    slope_percent: float
    upslope_azimuth_deg: float


class SpreadGeoJSONFeature(BaseModel):
    """Haritada ok/vektor olarak cizilebilecek GeoJSON LineString Feature."""

    type: Literal["Feature"] = "Feature"
    geometry: SpreadLineStringGeometry
    properties: SpreadVectorProperties


class SpreadComponentBreakdown(BaseModel):
    """Yayilim hizina etki eden bilesenlerin ayristirmasi."""

    base_rate_m_per_min: float = Field(..., ge=0.0)
    wind_contribution_m_per_min: float = Field(..., ge=0.0)
    slope_contribution_m_per_min: float = Field(..., ge=0.0)
    wind_slope_alignment: float = Field(
        ...,
        ge=-1.0,
        le=1.0,
        description="Ruzgar ve yokus yukari yonlerin kosinus uyumu (-1: zit, +1: ayni yon)",
    )


class SpreadPredictResponse(BaseModel):
    """Yangin yayilim vektoru ve ilerleme hizi tahmin yaniti."""

    region_id: Optional[str] = None
    bearing_deg: float = Field(..., ge=0.0, le=360.0, description="Bileske yayilim yonu (0-360°)")
    spread_rate_m_per_min: float = Field(..., ge=0.0, description="Ilerleme hizi (m/dk)")
    spread_rate_kmh: float = Field(..., ge=0.0, description="Ilerleme hizi (km/sa)")
    projected_distance_m: float = Field(..., ge=0.0, description="Projeksiyon suresindeki toplam ilerleme (m)")
    horizon_minutes: int = Field(..., ge=5, le=360)
    start_point: CoordinatePoint
    end_point: CoordinatePoint
    vector_geojson: SpreadGeoJSONFeature
    components: SpreadComponentBreakdown
    evaluated_at: datetime
