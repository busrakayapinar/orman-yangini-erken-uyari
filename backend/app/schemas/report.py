"""Gonullu/STK ihbarlari, gorsel guvenlik dogrulamasi ve CNN/YOLO on dogrulama semalari."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ReportVerificationStatus(str, Enum):
    """On dogrulama motorunun veya operatorun atadigi ihbar durum etiketi."""

    VERIFIED_SMOKE = "VERIFIED_SMOKE"
    NEEDS_OPERATOR_REVIEW = "NEEDS_OPERATOR_REVIEW"
    LOW_CONFIDENCE_FILTERED = "LOW_CONFIDENCE_FILTERED"


class VisionSignals(BaseModel):
    """Lightweight veya CNN/YOLO cikariminda uretilen temel gorsel sinyaller."""

    smoke_ratio: float = Field(..., ge=0.0, le=1.0, description="Duman renk/doku kapsama orani")
    flame_ratio: float = Field(..., ge=0.0, le=1.0, description="Alev/kor renk kapsama orani")
    haze_contrast_score: float = Field(..., ge=0.0, le=1.0, description="Duman pusluluk ve kontrast skoru")
    edge_softness_score: float = Field(..., ge=0.0, le=1.0, description="Duman/bulut kenar yumusaklik skoru")


class VisionPrediction(BaseModel):
    """Gorsel on dogrulama motoru ciktisi."""

    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Duman/yangin guven skoru (0..1)")
    status: ReportVerificationStatus = Field(..., description="Siniflandirilmis ihbar durumu")
    detected_class: str = Field(..., description="Tespit edilen baskin sinif (smoke | fire_and_smoke | uncertain | clear)")
    model_mode: str = Field(..., description="Calisan model modu (lightweight | cnn_yolo)")
    inference_ms: float = Field(..., ge=0.0, description="Cikarim suresi (ms)")
    signals: VisionSignals = Field(..., description="Gorsel sinyal ozeti")


class ImageSanitizationInfo(BaseModel):
    """Yuklenen gorselin guvenlik, boyut ve EXIF temizleme ozeti."""

    mime_type: str = Field(..., description="Dogrulanmis MIME tipi")
    original_size_bytes: int = Field(..., ge=1, description="Ham dosya boyutu (byte)")
    sanitized_size_bytes: int = Field(..., ge=1, description="EXIF temizlenmis gorsel boyutu (byte)")
    width: int = Field(..., ge=1, description="Gorsel genisligi (px)")
    height: int = Field(..., ge=1, description="Gorsel yuksekligi (px)")
    exif_stripped: bool = Field(..., description="EXIF/meta verilerin temizlendigi bilgisi")
    sha256: str = Field(..., min_length=64, max_length=64, description="Temizlenmis gorsel SHA-256 ozeti")


class ReportResponse(BaseModel):
    """Ihbar kaydi ve on dogrulama yaniti."""

    report_id: str = Field(..., description="Benzersiz ihbar kimligi")
    reporter_id: str = Field(..., description="Ihbari gonderen kullanici kimligi")
    reporter_role: str = Field(..., description="Ihbari gonderen kullanici rolu")
    organization: Optional[str] = Field(default=None, description="Kurum veya STK adi")
    tc_masked: Optional[str] = Field(default=None, description="Guvenlik amacli maskelenmis TC Kimlik No")
    lat: float = Field(..., description="Enlem (WGS84)")
    lon: float = Field(..., description="Boylam (WGS84)")
    description: Optional[str] = Field(default=None, description="Saha gozlem notu")
    image: ImageSanitizationInfo = Field(..., description="Dogrulanmis ve temizlenmis gorsel bilgisi")
    verification: VisionPrediction = Field(..., description="CNN/YOLO on dogrulama sonucu")
    overridden_by: Optional[str] = Field(default=None, description="Durumu manuel guncelleyen operator")
    override_note: Optional[str] = Field(default=None, description="Operator guncelleme notu")
    created_at: datetime = Field(..., description="UTC olusturulma zamani")


class ReportOverrideRequest(BaseModel):
    """OGM operatoru veya Admin tarafindan yapilan ihbar durum guncellemesi."""

    status: ReportVerificationStatus = Field(..., description="Yeni dogrulama durumu")
    note: Optional[str] = Field(default=None, max_length=500, description="Operator aciklama notu")
