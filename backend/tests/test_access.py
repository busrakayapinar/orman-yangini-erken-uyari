"""Altin Dakika su kaynagi ve orman yolu erisim analizi testleri."""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402
from app.services.access_routing import haversine_km, point_to_segment_distance_km  # noqa: E402

client = TestClient(app)


def test_haversine_and_point_to_segment_geometry() -> None:
    assert haversine_km(36.865, 28.285, 36.865, 28.285) == 0.0
    # Yaklasik 1 derece enlem ~ 111.19 km
    deg_lat_km = haversine_km(36.0, 28.0, 37.0, 28.0)
    assert 110.0 < deg_lat_km < 112.5

    # Nokta dogru parcasinin orta noktasinin tam uzerinde ise mesafe ~ 0 olmali
    dist_km, n_lat, n_lon = point_to_segment_distance_km(
        lat=37.0,
        lon=29.0,
        lat1=37.0,
        lon1=28.5,
        lat2=37.0,
        lon2=29.5,
    )
    assert dist_km < 0.01
    assert abs(n_lat - 37.0) < 0.001
    assert abs(n_lon - 29.0) < 0.001


def test_golden_minute_within_15_min_for_marmaris_point() -> None:
    """Kabul kriteri: En yakin su kaynagi adi, tipi, mesafesi, orman yolu mesafesi ve ulasim suresi <= 15 dk doner."""
    response = client.post(
        "/api/v1/access/golden-minute",
        json={
            "region_id": "MUGLA-MARMARIS",
            "lat": 36.862,
            "lon": 28.280,
            "terrain_factor": 1.25,
            "average_speed_kmh": 35.0,
        },
    )
    assert response.status_code == 200
    data = response.json()

    assert data["region_id"] == "MUGLA-MARMARIS"
    water = data["nearest_water_source"]
    assert water["id"] == "WS-MUGLA-01"
    assert water["name"] == "Marmaris Icmeler Yangin Havuzu"
    assert water["water_type"] == "yangin_havuzu"
    assert water["distance_km"] < 1.0

    road = data["nearest_forest_road"]
    assert road["id"] == "FR-MUGLA-01"
    assert road["distance_km"] < 1.0

    assert data["effective_distance_km"] > 0.0
    assert data["estimated_arrival_minutes"] <= 15.0
    assert data["is_within_golden_minute"] is True


def test_remote_coordinate_exceeds_golden_minute_threshold() -> None:
    """Altyapi noktalarindan uzak bir koordinat Altin Dakika (>15 dk) disinda bayraklanmalidir."""
    response = client.post(
        "/api/v1/access/golden-minute",
        json={
            "lat": 39.920,
            "lon": 32.854,
            "terrain_factor": 1.3,
            "average_speed_kmh": 40.0,
        },
    )
    assert response.status_code == 200
    data = response.json()

    assert data["nearest_water_source"]["distance_km"] > 50.0
    assert data["nearest_forest_road"]["distance_km"] > 50.0
    assert data["estimated_arrival_minutes"] > 15.0
    assert data["is_within_golden_minute"] is False


def test_access_rejects_outside_turkey_coordinates_and_invalid_params() -> None:
    resp_outside = client.post(
        "/api/v1/access/golden-minute",
        json={"lat": 48.85, "lon": 2.35},
    )
    assert resp_outside.status_code == 422

    resp_bad_terrain = client.post(
        "/api/v1/access/golden-minute",
        json={"lat": 36.86, "lon": 28.28, "terrain_factor": 0.5},
    )
    assert resp_bad_terrain.status_code == 422
