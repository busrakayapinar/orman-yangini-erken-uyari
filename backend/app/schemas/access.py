"""Su kaynaklari ve orman yollarina Altin Dakika erisim analizi Pydantic v2 semalari."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


WaterSourceType = Literal["yangin_havuzu", "golet", "hidrant"]


class AccessAnalysisRequest(BaseModel):
    """Altin Dakika su kaynagi ve orman yolu erisim analizi istegi."""

    region_id: Optional[str] = Field(
        default=None,
        max_length=64,
        description="Opsiyonel orman bolgesi kodu (orn. MUGLA-MARMARIS)",
    )
    lat: float = Field(..., description="Yangin veya risk noktasi enlemi (WGS84, Turkiye sinirlari)")
    lon: float = Field(..., description="Yangin veya risk noktasi boylami (WGS84, Turkiye sinirlari)")
    terrain_factor: float = Field(
        default=1.25,
        ge=1.0,
        le=3.0,
        description="Arazi engebe ve egim katsayisi (1.0: duz, >1.0: engebeli orman arazisi)",
    )
    average_speed_kmh: float = Field(
        default=35.0,
        ge=5.0,
        le=120.0,
        description="Mudahale aracinin ortalama intikal hizi (km/sa)",
    )
    golden_minute_threshold_min: float = Field(
        default=15.0,
        ge=1.0,
        le=60.0,
        description="Altin Dakika hedef suresi esigi (dk)",
    )


class WaterSourceInfo(BaseModel):
    """En yakin su ikmal noktasi ozeti."""

    id: str = Field(..., description="Su kaynagi kimligi")
    name: str = Field(..., description="Su kaynagi adi")
    water_type: str = Field(..., description="Su kaynagi tipi (yangin_havuzu, golet, hidrant)")
    distance_km: float = Field(..., ge=0.0, description="Kus ucusu Haversine mesafesi (km)")
    lat: float = Field(..., description="Su kaynagi enlemi")
    lon: float = Field(..., description="Su kaynagi boylami")
    capacity_m3: Optional[float] = Field(default=None, ge=0.0, description="Kapasite (m3)")


class ForestRoadInfo(BaseModel):
    """En yakin orman yolu baglanti noktasi ozeti."""

    id: str = Field(..., description="Orman yolu kimligi")
    name: str = Field(..., description="Orman yolu adi")
    road_class: Optional[str] = Field(default=None, description="Orman yolu sinifi (A_tipi, B_tipi)")
    distance_km: float = Field(..., ge=0.0, description="En yakin baglanti noktasina mesafe (km)")
    nearest_lat: float = Field(..., description="Yol uzerindeki en yakin baglanti noktasi enlemi")
    nearest_lon: float = Field(..., description="Yol uzerindeki en yakin baglanti noktasi boylami")


class AccessAnalysisResponse(BaseModel):
    """Altin Dakika erisim analizi yaniti."""

    region_id: Optional[str] = None
    fire_lat: float
    fire_lon: float
    nearest_water_source: WaterSourceInfo
    nearest_forest_road: ForestRoadInfo
    effective_distance_km: float = Field(
        ...,
        ge=0.0,
        description="Arazi katsayisi uygulanmis toplam etkin erisim mesafesi (km)",
    )
    estimated_arrival_minutes: float = Field(
        ...,
        ge=0.0,
        description="Tahmini ulasim / mudahale suresi (dk)",
    )
    golden_minute_threshold_min: float = Field(..., ge=1.0, le=60.0)
    is_within_golden_minute: bool = Field(
        ...,
        description="Tahmini ulasim suresinin Altin Dakika (<= 15 dk) hedefi icinde olup olmadigi",
    )
    terrain_factor: float = Field(..., ge=1.0, le=3.0)
    average_speed_kmh: float = Field(..., ge=5.0, le=120.0)
    evaluated_at: datetime
