"""Ruzgar ve arazi egimi/baki tabanli yangin yayilim vektoru hesaplama servisi."""

from datetime import datetime, timezone
from typing import Optional

import numpy as np

from app.schemas.spread import (
    CoordinatePoint,
    SpreadComponentBreakdown,
    SpreadGeoJSONFeature,
    SpreadLineStringGeometry,
    SpreadPredictRequest,
    SpreadPredictResponse,
    SpreadVectorProperties,
)

_EARTH_RADIUS_M = 6_371_000.0


def resolve_upslope_azimuth(
    wind_azimuth_deg: float,
    upslope_azimuth_deg: Optional[float] = None,
    aspect_deg: Optional[float] = None,
) -> float:
    """Yokus yukari tirmanis azimut acisini (0-360°) cozumler."""
    if upslope_azimuth_deg is not None:
        return float(upslope_azimuth_deg % 360.0)
    if aspect_deg is not None:
        return float((aspect_deg + 180.0) % 360.0)
    return float(wind_azimuth_deg % 360.0)


def _azimuth_to_unit_vector(azimuth_deg: float) -> np.ndarray:
    """Saat yonunde Kuzey'den (0°) olculen azimutu [dogu, kuzey] birim vektorune donusturur."""
    rad = np.deg2rad(azimuth_deg)
    return np.array([np.sin(rad), np.cos(rad)], dtype=np.float64)


def destination_point(
    lat: float,
    lon: float,
    bearing_deg: float,
    distance_m: float,
) -> tuple[float, float]:
    """Baslangic koordinatindan verilen yon ve mesafedeki WGS84 hedef koordinati hesaplar."""
    if distance_m <= 0.0:
        return round(lat, 6), round(lon, 6)

    lat1 = np.deg2rad(lat)
    lon1 = np.deg2rad(lon)
    brng = np.deg2rad(bearing_deg)
    ang_dist = distance_m / _EARTH_RADIUS_M

    sin_lat1 = np.sin(lat1)
    cos_lat1 = np.cos(lat1)
    sin_ang = np.sin(ang_dist)
    cos_ang = np.cos(ang_dist)

    lat2 = np.arcsin(sin_lat1 * cos_ang + cos_lat1 * sin_ang * np.cos(brng))
    lon2 = lon1 + np.arctan2(
        np.sin(brng) * sin_ang * cos_lat1,
        cos_ang - sin_lat1 * np.sin(lat2),
    )

    return round(float(np.rad2deg(lat2)), 6), round(float(np.rad2deg(lon2)), 6)


def compute_spread_vector(
    wind_azimuth_deg: float,
    wind_speed_kmh: float,
    slope_percent: float,
    upslope_azimuth_deg: Optional[float] = None,
    aspect_deg: Optional[float] = None,
    fuel_dryness_factor: float = 0.5,
) -> dict[str, float]:
    """Ruzgar ve egim vektorlerini birlestirerek bileske yayilim yonu ve hizini hesaplar."""
    wind_az = float(wind_azimuth_deg % 360.0)
    upslope_az = resolve_upslope_azimuth(
        wind_azimuth_deg=wind_az,
        upslope_azimuth_deg=upslope_azimuth_deg,
        aspect_deg=aspect_deg,
    )

    base_rate = 1.5 + (2.5 * fuel_dryness_factor)

    wind_ms = wind_speed_kmh / 3.6
    wind_mag = 0.85 * (wind_ms ** 1.25)

    slope_tan = slope_percent / 100.0
    slope_mag = base_rate * 5.275 * (slope_tan ** 1.5)

    v_wind = wind_mag * _azimuth_to_unit_vector(wind_az)
    v_slope = slope_mag * _azimuth_to_unit_vector(upslope_az)
    v_resultant = v_wind + v_slope

    dir_mag = float(np.linalg.norm(v_resultant))
    if dir_mag > 1e-6:
        bearing_deg = float((np.rad2deg(np.arctan2(v_resultant[0], v_resultant[1])) + 360.0) % 360.0)
    else:
        bearing_deg = wind_az

    alignment = float(np.clip(np.cos(np.deg2rad(wind_az - upslope_az)), -1.0, 1.0))
    spread_rate_m_per_min = base_rate + dir_mag

    return {
        "bearing_deg": round(bearing_deg, 2),
        "spread_rate_m_per_min": round(spread_rate_m_per_min, 2),
        "spread_rate_kmh": round(spread_rate_m_per_min * 0.06, 3),
        "base_rate_m_per_min": round(base_rate, 2),
        "wind_contribution_m_per_min": round(float(wind_mag), 2),
        "slope_contribution_m_per_min": round(float(slope_mag), 2),
        "wind_slope_alignment": round(alignment, 3),
        "upslope_azimuth_deg": round(upslope_az, 2),
    }


def predict_fire_spread(payload: SpreadPredictRequest) -> SpreadPredictResponse:
    """Istek parametrelerinden bileske yayilim vektoru ve GeoJSON LineString uretir."""
    metrics = compute_spread_vector(
        wind_azimuth_deg=payload.wind_azimuth_deg,
        wind_speed_kmh=payload.wind_speed_kmh,
        slope_percent=payload.slope_percent,
        upslope_azimuth_deg=payload.upslope_azimuth_deg,
        aspect_deg=payload.aspect_deg,
        fuel_dryness_factor=payload.fuel_dryness_factor,
    )

    projected_distance_m = round(metrics["spread_rate_m_per_min"] * payload.horizon_minutes, 2)
    end_lat, end_lon = destination_point(
        lat=payload.lat,
        lon=payload.lon,
        bearing_deg=metrics["bearing_deg"],
        distance_m=projected_distance_m,
    )

    start_lon_r = round(payload.lon, 6)
    start_lat_r = round(payload.lat, 6)

    feature = SpreadGeoJSONFeature(
        geometry=SpreadLineStringGeometry(
            coordinates=[[start_lon_r, start_lat_r], [end_lon, end_lat]],
        ),
        properties=SpreadVectorProperties(
            region_id=payload.region_id,
            bearing_deg=metrics["bearing_deg"],
            spread_rate_m_per_min=metrics["spread_rate_m_per_min"],
            spread_rate_kmh=metrics["spread_rate_kmh"],
            projected_distance_m=projected_distance_m,
            horizon_minutes=payload.horizon_minutes,
            wind_azimuth_deg=round(payload.wind_azimuth_deg % 360.0, 2),
            wind_speed_kmh=payload.wind_speed_kmh,
            slope_percent=payload.slope_percent,
            upslope_azimuth_deg=metrics["upslope_azimuth_deg"],
        ),
    )

    return SpreadPredictResponse(
        region_id=payload.region_id,
        bearing_deg=metrics["bearing_deg"],
        spread_rate_m_per_min=metrics["spread_rate_m_per_min"],
        spread_rate_kmh=metrics["spread_rate_kmh"],
        projected_distance_m=projected_distance_m,
        horizon_minutes=payload.horizon_minutes,
        start_point=CoordinatePoint(lat=start_lat_r, lon=start_lon_r),
        end_point=CoordinatePoint(lat=end_lat, lon=end_lon),
        vector_geojson=feature,
        components=SpreadComponentBreakdown(
            base_rate_m_per_min=metrics["base_rate_m_per_min"],
            wind_contribution_m_per_min=metrics["wind_contribution_m_per_min"],
            slope_contribution_m_per_min=metrics["slope_contribution_m_per_min"],
            wind_slope_alignment=metrics["wind_slope_alignment"],
        ),
        evaluated_at=datetime.now(timezone.utc),
    )
