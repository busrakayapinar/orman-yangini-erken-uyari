"""NumPy tabanli vektorlestirilmis yangin risk motoru ve TTL onbellek servisi."""

import json
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import numpy as np

from app.core.config import get_settings
from app.schemas.risk import (
    GeoJSONFeature,
    GeoJSONGeometry,
    RegionRiskProperties,
    RiskComponentBreakdown,
    RiskEvaluationRequest,
    RiskEvaluationResponse,
    RiskLevel,
    RiskRegionsFeatureCollection,
)

_DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "mock_regions.geojson"

# Agirliklar toplami = 1.00
_WEIGHT_TEMP = 0.26
_WEIGHT_HUMIDITY = 0.26
_WEIGHT_WIND = 0.22
_WEIGHT_NDVI = 0.14
_WEIGHT_THERMAL = 0.12


class _TTLCache:
    """Basit thread-safe TTL bellek onbellegi."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[float, Any]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[Any]:
        now = time.monotonic()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if now >= expires_at:
                del self._store[key]
                return None
            return value

    def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        if ttl_seconds <= 0:
            return
        expires_at = time.monotonic() + ttl_seconds
        with self._lock:
            self._store[key] = (expires_at, value)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()


_risk_cache = _TTLCache()


def clear_risk_cache() -> None:
    """Risk hesaplama ve GeoJSON TTL onbellegini temizler."""
    _risk_cache.clear()


def classify_risk_level(score: float) -> RiskLevel:
    """0-100 arasi risk skorunu operasyonel seviyeye donusturur."""
    if score >= 75.0:
        return RiskLevel.CRITICAL
    if score >= 50.0:
        return RiskLevel.HIGH
    if score >= 25.0:
        return RiskLevel.MODERATE
    return RiskLevel.LOW


def compute_risk_scores_vectorized(
    temperature_c: np.ndarray,
    relative_humidity: np.ndarray,
    wind_speed_kmh: np.ndarray,
    ndvi_dryness: np.ndarray,
    thermal_anomaly: np.ndarray,
) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Meteoroloji, NDVI ve uydu termal anomali dizilerinden vektorlestirilmis risk skoru uretir."""
    temp_arr = np.asarray(temperature_c, dtype=np.float64)
    hum_arr = np.asarray(relative_humidity, dtype=np.float64)
    wind_arr = np.asarray(wind_speed_kmh, dtype=np.float64)
    ndvi_arr = np.asarray(ndvi_dryness, dtype=np.float64)
    thermal_arr = np.asarray(thermal_anomaly, dtype=np.float64)

    temp_norm = np.clip((temp_arr - 10.0) / 32.0, 0.0, 1.0)
    hum_norm = np.clip((85.0 - hum_arr) / 70.0, 0.0, 1.0)
    wind_norm = np.clip(wind_arr / 50.0, 0.0, 1.0)
    ndvi_norm = np.clip(ndvi_arr, 0.0, 1.0)
    thermal_norm = np.clip(thermal_arr, 0.0, 1.0)

    temp_contrib = _WEIGHT_TEMP * temp_norm * 100.0
    hum_contrib = _WEIGHT_HUMIDITY * hum_norm * 100.0
    wind_contrib = _WEIGHT_WIND * wind_norm * 100.0
    ndvi_contrib = _WEIGHT_NDVI * ndvi_norm * 100.0
    thermal_contrib = _WEIGHT_THERMAL * thermal_norm * 100.0

    total_scores = np.clip(
        temp_contrib + hum_contrib + wind_contrib + ndvi_contrib + thermal_contrib,
        0.0,
        100.0,
    )

    breakdown = {
        "temperature_factor": np.round(temp_contrib, 2),
        "humidity_factor": np.round(hum_contrib, 2),
        "wind_factor": np.round(wind_contrib, 2),
        "ndvi_dryness_factor": np.round(ndvi_contrib, 2),
        "thermal_anomaly_factor": np.round(thermal_contrib, 2),
    }
    return np.round(total_scores, 2), breakdown


def evaluate_risk(request: RiskEvaluationRequest) -> RiskEvaluationResponse:
    """Tekil risk degerlendirme istegini TTL onbellek destegiyle hesaplar."""
    settings = get_settings()
    cache_key = (
        f"eval:{request.region_id or '-'}:"
        f"{round(request.temperature_c, 2)}:"
        f"{round(request.relative_humidity, 2)}:"
        f"{round(request.wind_speed_kmh, 2)}:"
        f"{round(request.ndvi_dryness, 3)}:"
        f"{round(request.thermal_anomaly, 3)}"
    )

    cached_resp: Optional[RiskEvaluationResponse] = _risk_cache.get(cache_key)
    if cached_resp is not None:
        return cached_resp.model_copy(update={"cached": True})

    scores, breakdown = compute_risk_scores_vectorized(
        temperature_c=np.array([request.temperature_c]),
        relative_humidity=np.array([request.relative_humidity]),
        wind_speed_kmh=np.array([request.wind_speed_kmh]),
        ndvi_dryness=np.array([request.ndvi_dryness]),
        thermal_anomaly=np.array([request.thermal_anomaly]),
    )

    score = float(scores[0])
    level = classify_risk_level(score)
    response = RiskEvaluationResponse(
        region_id=request.region_id,
        risk_score=score,
        risk_level=level,
        components=RiskComponentBreakdown(
            temperature_factor=float(breakdown["temperature_factor"][0]),
            humidity_factor=float(breakdown["humidity_factor"][0]),
            wind_factor=float(breakdown["wind_factor"][0]),
            ndvi_dryness_factor=float(breakdown["ndvi_dryness_factor"][0]),
            thermal_anomaly_factor=float(breakdown["thermal_anomaly_factor"][0]),
        ),
        cached=False,
        evaluated_at=datetime.now(timezone.utc),
    )
    _risk_cache.set(cache_key, response, settings.CACHE_TTL_SECONDS)
    return response


def _load_raw_regions(data_path: Path = _DATA_PATH) -> list[dict[str, Any]]:
    with data_path.open("r", encoding="utf-8") as fh:
        geojson_data = json.load(fh)
    return geojson_data.get("features", [])


def get_regions_risk_geojson(
    min_level: Optional[RiskLevel] = None,
    province: Optional[str] = None,
) -> RiskRegionsFeatureCollection:
    """Ornek orman bolgelerinin risk skorlarini vektorize hesaplayip GeoJSON dondurur."""
    settings = get_settings()
    province_norm = province.strip().lower() if province else ""
    cache_key = f"regions:{min_level.value if min_level else 'ALL'}:{province_norm or 'ALL'}"

    cached_collection: Optional[RiskRegionsFeatureCollection] = _risk_cache.get(cache_key)
    if cached_collection is not None:
        return cached_collection.model_copy(update={"cached": True})

    raw_features = _load_raw_regions()
    if not raw_features:
        collection = RiskRegionsFeatureCollection(
            features=[],
            cached=False,
            generated_at=datetime.now(timezone.utc),
        )
        _risk_cache.set(cache_key, collection, settings.CACHE_TTL_SECONDS)
        return collection

    temps = np.array([f["properties"]["temperature_c"] for f in raw_features], dtype=np.float64)
    hums = np.array([f["properties"]["relative_humidity"] for f in raw_features], dtype=np.float64)
    winds = np.array([f["properties"]["wind_speed_kmh"] for f in raw_features], dtype=np.float64)
    ndvis = np.array([f["properties"]["ndvi_dryness"] for f in raw_features], dtype=np.float64)
    thermals = np.array([f["properties"]["thermal_anomaly"] for f in raw_features], dtype=np.float64)

    scores, _ = compute_risk_scores_vectorized(temps, hums, winds, ndvis, thermals)

    level_order = {
        RiskLevel.LOW: 0,
        RiskLevel.MODERATE: 1,
        RiskLevel.HIGH: 2,
        RiskLevel.CRITICAL: 3,
    }

    features: list[GeoJSONFeature] = []
    for idx, raw_feat in enumerate(raw_features):
        props = raw_feat["properties"]
        score = float(scores[idx])
        level = classify_risk_level(score)

        if min_level is not None and level_order[level] < level_order[min_level]:
            continue
        if province_norm and props["province"].strip().lower() != province_norm:
            continue

        features.append(
            GeoJSONFeature(
                geometry=GeoJSONGeometry(
                    type=raw_feat["geometry"]["type"],
                    coordinates=raw_feat["geometry"]["coordinates"],
                ),
                properties=RegionRiskProperties(
                    region_id=props["region_id"],
                    name=props["name"],
                    province=props["province"],
                    temperature_c=float(props["temperature_c"]),
                    relative_humidity=float(props["relative_humidity"]),
                    wind_speed_kmh=float(props["wind_speed_kmh"]),
                    ndvi_dryness=float(props["ndvi_dryness"]),
                    thermal_anomaly=float(props["thermal_anomaly"]),
                    risk_score=score,
                    risk_level=level,
                ),
            )
        )

    collection = RiskRegionsFeatureCollection(
        features=features,
        cached=False,
        generated_at=datetime.now(timezone.utc),
    )
    _risk_cache.set(cache_key, collection, settings.CACHE_TTL_SECONDS)
    return collection
