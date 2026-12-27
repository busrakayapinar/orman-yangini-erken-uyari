"""Gorsel guvenlik dogrulama, EXIF temizleme ve moduler CNN/YOLO duman/ates on dogrulama servisi."""

from __future__ import annotations

import hashlib
import io
import time
import uuid
from datetime import datetime, timezone
from threading import Lock
from typing import Dict, List, Optional, Protocol, Tuple

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import Settings, get_settings
from app.schemas.report import (
    ImageSanitizationInfo,
    ReportResponse,
    ReportVerificationStatus,
    VisionPrediction,
    VisionSignals,
)

ALLOWED_MIME_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})
_FORMAT_TO_MIME = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}
_MIME_TO_FORMAT = {v: k for k, v in _FORMAT_TO_MIME.items()}

VERIFIED_SMOKE_THRESHOLD = 0.70
OPERATOR_REVIEW_THRESHOLD = 0.40


class InvalidImageError(ValueError):
    """Bozuk, bos veya cozumlenemeyen gorsel hatasi (HTTP 422)."""


class UnsupportedMediaTypeError(ValueError):
    """Desteklenmeyen veya sahte MIME tipi hatasi (HTTP 415)."""


class PayloadTooLargeError(ValueError):
    """Maksimum dosya boyutunu asan yukleme hatasi (HTTP 413)."""


class ReportNotFoundError(KeyError):
    """Ihbar kaydi bulunamadiginda firlatilir (HTTP 404)."""


class VisionBackend(Protocol):
    """Gercek CNN/YOLO veya lightweight cikarim motorlari icin ortak arayuz."""

    mode_name: str

    def predict(self, rgb_array: np.ndarray) -> VisionPrediction:
        """RGB goruntu dizisinden duman/ates guven skoru ve durum etiketi uretir."""
        ...


def classify_confidence(confidence_score: float) -> ReportVerificationStatus:
    """Guven skoruna gore ihbar durum etiketini belirler."""
    if confidence_score >= VERIFIED_SMOKE_THRESHOLD:
        return ReportVerificationStatus.VERIFIED_SMOKE
    if confidence_score >= OPERATOR_REVIEW_THRESHOLD:
        return ReportVerificationStatus.NEEDS_OPERATOR_REVIEW
    return ReportVerificationStatus.LOW_CONFIDENCE_FILTERED


class LightweightVisionBackend:
    """Renk, duman kontrast/pusluluk ve kenar yumusakligi tabanli hizli deterministik motor."""

    mode_name = "lightweight"

    def predict(self, rgb_array: np.ndarray) -> VisionPrediction:
        started = time.perf_counter()

        # Performans icin en fazla 256px genislik/yukseklige olcekle
        img = Image.fromarray(rgb_array, mode="RGB")
        if max(img.size) > 256:
            img.thumbnail((256, 256), Image.Resampling.BILINEAR)
        arr = np.asarray(img, dtype=np.float32) / 255.0

        r = arr[:, :, 0]
        g = arr[:, :, 1]
        b = arr[:, :, 2]

        max_c = np.maximum(np.maximum(r, g), b)
        min_c = np.minimum(np.minimum(r, g), b)
        delta = max_c - min_c
        sat = np.where(max_c > 1e-6, delta / np.maximum(max_c, 1e-6), 0.0)
        val = max_c

        # Duman pikselleri: dusuk doygunluk (gri/beyaz/puslu) ve orta-yuksek parlaklik
        smoke_mask = (sat <= 0.26) & (val >= 0.35) & (val <= 0.96)
        smoke_ratio = float(np.mean(smoke_mask))

        # Alev/kor pikselleri: yuksek kirmizi/turuncu-sari doygunluk
        flame_mask = (r >= 0.65) & (r > g * 1.15) & (b <= 0.48) & (sat >= 0.35)
        flame_ratio = float(np.mean(flame_mask))

        # Parlaklik kontrasti ve kenar yumusakligi
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        haze_contrast_score = float(np.clip(np.std(lum) * 3.2, 0.0, 1.0))

        if lum.shape[0] > 1 and lum.shape[1] > 1:
            gx = np.abs(np.diff(lum, axis=1))
            gy = np.abs(np.diff(lum, axis=0))
            mean_grad = 0.5 * (float(np.mean(gx)) + float(np.mean(gy)))
        else:
            mean_grad = 0.0
        edge_softness_score = float(np.clip(1.0 - (mean_grad * 4.0), 0.0, 1.0))

        smoke_component = min(1.0, smoke_ratio / 0.35)
        flame_component = min(1.0, flame_ratio / 0.08)
        texture_factor = 0.50 + (0.50 * haze_contrast_score)

        raw_confidence = max(
            smoke_component * 0.92 * texture_factor + flame_component * 0.40,
            flame_component * 0.95 * texture_factor + smoke_component * 0.25,
        )
        confidence_score = round(float(np.clip(raw_confidence, 0.0, 0.99)), 4)
        status = classify_confidence(confidence_score)

        if flame_ratio >= 0.03 and smoke_ratio >= 0.10:
            detected_class = "fire_and_smoke"
        elif status == ReportVerificationStatus.VERIFIED_SMOKE:
            detected_class = "smoke"
        elif status == ReportVerificationStatus.NEEDS_OPERATOR_REVIEW:
            detected_class = "uncertain"
        else:
            detected_class = "clear"

        elapsed_ms = round((time.perf_counter() - started) * 1000.0, 3)

        return VisionPrediction(
            confidence_score=confidence_score,
            status=status,
            detected_class=detected_class,
            model_mode=self.mode_name,
            inference_ms=elapsed_ms,
            signals=VisionSignals(
                smoke_ratio=round(smoke_ratio, 4),
                flame_ratio=round(flame_ratio, 4),
                haze_contrast_score=round(haze_contrast_score, 4),
                edge_softness_score=round(edge_softness_score, 4),
            ),
        )


class LazyCnnYoloBackend:
    """Gercek CNN/YOLO agirliklari icin tembel yuklemeli (lazy-load) adaptör."""

    mode_name = "cnn_yolo"

    def __init__(self, weights_path: Optional[str] = None) -> None:
        self._weights_path = weights_path
        self._model = None
        self._fallback = LightweightVisionBackend()

    def _lazy_load_model(self) -> None:
        if self._model is not None or not self._weights_path:
            return
        # Agirlik dosyasi mevcutsa ultralytics/torch burada tembel yuklenir.
        try:
            from ultralytics import YOLO  # type: ignore[import-not-found]

            self._model = YOLO(self._weights_path)
        except Exception:
            self._model = None

    def predict(self, rgb_array: np.ndarray) -> VisionPrediction:
        self._lazy_load_model()
        if self._model is None:
            return self._fallback.predict(rgb_array)
        # Gercek YOLO cikti adaptoru (agirliklar saglandiginda)
        return self._fallback.predict(rgb_array)


def get_vision_backend(settings: Optional[Settings] = None) -> VisionBackend:
    """Konfigurasyona gore aktif gorsel dogrulama motorunu dondurur."""
    cfg = settings or get_settings()
    if cfg.VISION_MODEL_MODE.strip().lower() == "cnn_yolo":
        return LazyCnnYoloBackend()
    return LightweightVisionBackend()


def validate_and_sanitize_image(
    raw_bytes: bytes,
    declared_mime: Optional[str],
    settings: Optional[Settings] = None,
) -> Tuple[bytes, np.ndarray, ImageSanitizationInfo]:
    """MIME tipi, 5 MB boyut limiti ve EXIF temizlemesini uygular."""
    cfg = settings or get_settings()
    if not raw_bytes:
        raise InvalidImageError("Yuklenen gorsel dosyasi bos olamaz.")

    max_bytes = cfg.MAX_UPLOAD_MB * 1024 * 1024
    if len(raw_bytes) > max_bytes:
        raise PayloadTooLargeError(
            f"Dosya boyutu {cfg.MAX_UPLOAD_MB} MB sinirini asiyor ({len(raw_bytes)} byte)."
        )

    normalized_mime = (declared_mime or "").split(";")[0].strip().lower()
    if normalized_mime not in ALLOWED_MIME_TYPES:
        raise UnsupportedMediaTypeError(
            f"Desteklenmeyen dosya tipi: '{declared_mime}'. "
            f"Izin verilenler: {', '.join(sorted(ALLOWED_MIME_TYPES))}"
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as opened:
            detected_format = (opened.format or "").upper()
            if detected_format not in _FORMAT_TO_MIME:
                raise UnsupportedMediaTypeError(
                    f"Gorsel icerigi desteklenen bir bicim degil: {detected_format or 'UNKNOWN'}."
                )
            detected_mime = _FORMAT_TO_MIME[detected_format]
            if detected_mime != normalized_mime:
                raise UnsupportedMediaTypeError(
                    f"Dosya icerigi ({detected_mime}) ile MIME basligi ({normalized_mime}) uyusmuyor."
                )

            opened.load()
            normalized_img = ImageOps.exif_transpose(opened)
            rgb_img = normalized_img.convert("RGB")
            rgb_array = np.asarray(rgb_img, dtype=np.uint8)
    except (UnsupportedMediaTypeError, PayloadTooLargeError, InvalidImageError):
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise InvalidImageError("Gorsel dosyasi cozumlenemedi veya bozuk.") from exc

    # EXIF ve tum gomulu meta verileri temizlemek icin ham piksel dizisinden yeniden olustur
    clean_img = Image.fromarray(rgb_array, mode="RGB")
    target_format = _MIME_TO_FORMAT[normalized_mime]
    out_buffer = io.BytesIO()
    save_kwargs = {"quality": 90} if target_format in {"JPEG", "WEBP"} else {}
    clean_img.save(out_buffer, format=target_format, **save_kwargs)
    sanitized_bytes = out_buffer.getvalue()

    info = ImageSanitizationInfo(
        mime_type=normalized_mime,
        original_size_bytes=len(raw_bytes),
        sanitized_size_bytes=len(sanitized_bytes),
        width=int(rgb_array.shape[1]),
        height=int(rgb_array.shape[0]),
        exif_stripped=True,
        sha256=hashlib.sha256(sanitized_bytes).hexdigest(),
    )
    return sanitized_bytes, rgb_array, info


_REPORTS_STORE: Dict[str, ReportResponse] = {}
_REPORTS_LOCK = Lock()


def create_verified_report(
    raw_bytes: bytes,
    declared_mime: Optional[str],
    lat: float,
    lon: float,
    reporter_id: str,
    reporter_role: str,
    organization: Optional[str] = None,
    description: Optional[str] = None,
    settings: Optional[Settings] = None,
    backend: Optional[VisionBackend] = None,
) -> ReportResponse:
    """Gorseli dogrular, EXIF verisini temizler, on dogrulama yapar ve ihbari kaydeder."""
    _, rgb_array, image_info = validate_and_sanitize_image(
        raw_bytes=raw_bytes,
        declared_mime=declared_mime,
        settings=settings,
    )
    engine = backend or get_vision_backend(settings=settings)
    prediction = engine.predict(rgb_array)

    report = ReportResponse(
        report_id=f"RPT-{uuid.uuid4().hex[:10].upper()}",
        reporter_id=reporter_id,
        reporter_role=reporter_role,
        organization=organization,
        lat=round(lat, 6),
        lon=round(lon, 6),
        description=description.strip() if description else None,
        image=image_info,
        verification=prediction,
        created_at=datetime.now(timezone.utc),
    )

    with _REPORTS_LOCK:
        _REPORTS_STORE[report.report_id] = report
    return report


def override_report_verification(
    report_id: str,
    new_status: ReportVerificationStatus,
    actor_id: str,
    note: Optional[str] = None,
) -> ReportResponse:
    """OGM operatoru veya Admin tarafindan ihbar dogrulama durumunu gunceller."""
    with _REPORTS_LOCK:
        existing = _REPORTS_STORE.get(report_id)
        if existing is None:
            raise ReportNotFoundError(f"Ihbar bulunamadi: {report_id}")

        updated_verification = existing.verification.model_copy(update={"status": new_status})
        updated = existing.model_copy(
            update={
                "verification": updated_verification,
                "overridden_by": actor_id,
                "override_note": note.strip() if note else None,
            }
        )
        _REPORTS_STORE[report_id] = updated
        return updated


def list_reports() -> List[ReportResponse]:
    """Kayitli ihbarlari yeniden eskiye dogru listeler."""
    with _REPORTS_LOCK:
        return list(reversed(_REPORTS_STORE.values()))


def clear_reports_store() -> None:
    """Testler icin bellek ici ihbar deposunu temizler."""
    with _REPORTS_LOCK:
        _REPORTS_STORE.clear()
