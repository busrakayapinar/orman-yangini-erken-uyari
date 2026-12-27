"""Su kaynaklari ve orman yollarina Haversine + arazi katsayili Altin Dakika erisim servisi."""

import json
import math
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from app.schemas.access import (
    AccessAnalysisRequest,
    AccessAnalysisResponse,
    ForestRoadInfo,
    WaterSourceInfo,
)

_DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "mock_infrastructure.geojson"
_EARTH_RADIUS_KM = 6371.0088

_CACHE_LOCK = threading.Lock()
_CACHED_INFRASTRUCTURE: Optional[tuple[list[dict[str, Any]], list[dict[str, Any]]]] = None


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Iki WGS84 koordinat arasindaki kus ucusu mesafeyi (km) hesaplar."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return _EARTH_RADIUS_KM * c


def point_to_segment_distance_km(
    lat: float,
    lon: float,
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
) -> tuple[float, float, float]:
    """Bir noktanin [p1, p2] dogru parcasina en yakin noktasini ve Haversine mesafesini (km) dondurur."""
    cos_ref = math.cos(math.radians(lat))
    ax = (lon1 - lon) * cos_ref
    ay = lat1 - lat
    bx = (lon2 - lon) * cos_ref
    by = lat2 - lat

    dx = bx - ax
    dy = by - ay
    seg_len_sq = dx * dx + dy * dy

    if seg_len_sq <= 1e-18:
        nearest_lat, nearest_lon = lat1, lon1
    else:
        t = -(ax * dx + ay * dy) / seg_len_sq
        t = max(0.0, min(1.0, t))
        nearest_lat = lat1 + t * (lat2 - lat1)
        nearest_lon = lon1 + t * (lon2 - lon1)

    dist_km = haversine_km(lat, lon, nearest_lat, nearest_lon)
    return dist_km, nearest_lat, nearest_lon


def _parse_infrastructure_geojson(
    data_path: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """GeoJSON dosyasini su kaynaklari ve orman yollari olarak ayristirir."""
    with data_path.open("r", encoding="utf-8") as fh:
        geojson = json.load(fh)

    water_sources: list[dict[str, Any]] = []
    forest_roads: list[dict[str, Any]] = []

    for feature in geojson.get("features", []):
        props = feature.get("properties") or {}
        geom = feature.get("geometry") or {}
        feature_type = props.get("feature_type")
        geom_type = geom.get("type")
        coords = geom.get("coordinates")

        if feature_type == "water_source" and geom_type == "Point" and isinstance(coords, list) and len(coords) >= 2:
            water_sources.append(
                {
                    "id": str(props.get("id", "")),
                    "name": str(props.get("name", "Bilinmeyen Su Kaynagi")),
                    "water_type": str(props.get("water_type", "yangin_havuzu")),
                    "capacity_m3": props.get("capacity_m3"),
                    "lon": float(coords[0]),
                    "lat": float(coords[1]),
                }
            )
        elif feature_type == "forest_road" and isinstance(coords, list):
            if geom_type == "Point" and len(coords) >= 2:
                line_coords = [[float(coords[0]), float(coords[1])]]
            elif geom_type == "LineString" and len(coords) >= 2:
                line_coords = [[float(c[0]), float(c[1])] for c in coords]
            else:
                continue

            forest_roads.append(
                {
                    "id": str(props.get("id", "")),
                    "name": str(props.get("name", "Orman Yolu")),
                    "road_class": props.get("road_class"),
                    "coordinates": line_coords,
                }
            )

    return water_sources, forest_roads


def load_infrastructure(
    data_path: Optional[Path] = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Altyapi GeoJSON verisini yukler (varsayilan dosya bellek onbelleginden okunur)."""
    global _CACHED_INFRASTRUCTURE
    if data_path is not None:
        return _parse_infrastructure_geojson(data_path)

    with _CACHE_LOCK:
        if _CACHED_INFRASTRUCTURE is None:
            _CACHED_INFRASTRUCTURE = _parse_infrastructure_geojson(_DATA_PATH)
        return _CACHED_INFRASTRUCTURE


def find_nearest_water_source(
    lat: float,
    lon: float,
    water_sources: list[dict[str, Any]],
) -> WaterSourceInfo:
    """Verilen koordinata Haversine mesafesiyle en yakin su kaynagini bulur."""
    if not water_sources:
        raise ValueError("Altyapi veri setinde su kaynagi bulunamadi.")

    best_source: Optional[dict[str, Any]] = None
    best_dist = float("inf")

    for src in water_sources:
        dist = haversine_km(lat, lon, src["lat"], src["lon"])
        if dist < best_dist:
            best_dist = dist
            best_source = src

    assert best_source is not None
    return WaterSourceInfo(
        id=best_source["id"],
        name=best_source["name"],
        water_type=best_source["water_type"],
        distance_km=round(best_dist, 3),
        lat=best_source["lat"],
        lon=best_source["lon"],
        capacity_m3=best_source.get("capacity_m3"),
    )


def find_nearest_forest_road(
    lat: float,
    lon: float,
    forest_roads: list[dict[str, Any]],
) -> ForestRoadInfo:
    """Verilen koordinata en yakin orman yolu baglanti noktasini bulur."""
    if not forest_roads:
        raise ValueError("Altyapi veri setinde orman yolu bulunamadi.")

    best_road: Optional[dict[str, Any]] = None
    best_dist = float("inf")
    best_lat = lat
    best_lon = lon

    for road in forest_roads:
        pts = road["coordinates"]
        if len(pts) == 1:
            pt_lon, pt_lat = pts[0]
            dist = haversine_km(lat, lon, pt_lat, pt_lon)
            n_lat, n_lon = pt_lat, pt_lon
            if dist < best_dist:
                best_dist = dist
                best_road = road
                best_lat, best_lon = n_lat, n_lon
        else:
            for idx in range(len(pts) - 1):
                lon1, lat1 = pts[idx]
                lon2, lat2 = pts[idx + 1]
                dist, n_lat, n_lon = point_to_segment_distance_km(
                    lat, lon, lat1, lon1, lat2, lon2
                )
                if dist < best_dist:
                    best_dist = dist
                    best_road = road
                    best_lat, best_lon = n_lat, n_lon

    assert best_road is not None
    return ForestRoadInfo(
        id=best_road["id"],
        name=best_road["name"],
        road_class=best_road.get("road_class"),
        distance_km=round(best_dist, 3),
        nearest_lat=round(best_lat, 6),
        nearest_lon=round(best_lon, 6),
    )


def analyze_golden_minute_access(
    payload: AccessAnalysisRequest,
    data_path: Optional[Path] = None,
) -> AccessAnalysisResponse:
    """En yakin su kaynagi ve orman yolu mesafesi ile Altin Dakika erisim analizini hesaplar."""
    water_sources, forest_roads = load_infrastructure(data_path=data_path)

    nearest_water = find_nearest_water_source(payload.lat, payload.lon, water_sources)
    nearest_road = find_nearest_forest_road(payload.lat, payload.lon, forest_roads)

    effective_distance_km = round(
        (nearest_water.distance_km + nearest_road.distance_km) * payload.terrain_factor,
        3,
    )
    estimated_arrival_minutes = round(
        (effective_distance_km / payload.average_speed_kmh) * 60.0,
        2,
    )
    is_within_golden_minute = (
        estimated_arrival_minutes <= payload.golden_minute_threshold_min
    )

    return AccessAnalysisResponse(
        region_id=payload.region_id,
        fire_lat=payload.lat,
        fire_lon=payload.lon,
        nearest_water_source=nearest_water,
        nearest_forest_road=nearest_road,
        effective_distance_km=effective_distance_km,
        estimated_arrival_minutes=estimated_arrival_minutes,
        golden_minute_threshold_min=payload.golden_minute_threshold_min,
        is_within_golden_minute=is_within_golden_minute,
        terrain_factor=payload.terrain_factor,
        average_speed_kmh=payload.average_speed_kmh,
        evaluated_at=datetime.now(timezone.utc),
    )
