"""Yangin yayilim vektoru, arazi egimi/baki birlesimi ve GeoJSON LineString testleri."""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402
from app.services.spread_vector import compute_spread_vector, destination_point  # noqa: E402

client = TestClient(app)


def test_uphill_aligned_wind_spreads_significantly_faster_than_flat_terrain() -> None:
    """Kabul kriteri: Yokus yukari ve ruzgarla ayni yondeki senaryoda yayilim hizi duz araziye gore anlamli bicimde yuksektir."""
    base_payload = {
        "region_id": "MUGLA-MARMARIS",
        "lat": 36.85,
        "lon": 28.27,
        "wind_azimuth_deg": 45.0,
        "wind_speed_kmh": 30.0,
        "fuel_dryness_factor": 0.75,
        "horizon_minutes": 60,
    }

    flat_resp = client.post("/api/v1/spread/predict", json={**base_payload, "slope_percent": 0.0})
    assert flat_resp.status_code == 200
    flat_data = flat_resp.json()

    uphill_resp = client.post(
        "/api/v1/spread/predict",
        json={**base_payload, "slope_percent": 45.0, "upslope_azimuth_deg": 45.0},
    )
    assert uphill_resp.status_code == 200
    uphill_data = uphill_resp.json()

    assert uphill_data["spread_rate_m_per_min"] > flat_data["spread_rate_m_per_min"] * 1.25
    assert uphill_data["components"]["slope_contribution_m_per_min"] > 0.0
    assert uphill_data["components"]["wind_slope_alignment"] == 1.0
    assert abs(uphill_data["bearing_deg"] - 45.0) < 0.01


def test_opposing_slope_reduces_spread_rate() -> None:
    aligned = compute_spread_vector(
        wind_azimuth_deg=90.0,
        wind_speed_kmh=25.0,
        slope_percent=35.0,
        upslope_azimuth_deg=90.0,
    )
    opposing = compute_spread_vector(
        wind_azimuth_deg=90.0,
        wind_speed_kmh=25.0,
        slope_percent=35.0,
        upslope_azimuth_deg=270.0,
    )

    assert aligned["spread_rate_m_per_min"] > opposing["spread_rate_m_per_min"]
    assert opposing["wind_slope_alignment"] == -1.0


def test_aspect_deg_resolves_upslope_opposite_direction() -> None:
    # Guneye bakan yamac (aspect=180°) -> yokus yukari yon Kuzey (0°)
    result = compute_spread_vector(
        wind_azimuth_deg=0.0,
        wind_speed_kmh=20.0,
        slope_percent=30.0,
        aspect_deg=180.0,
    )
    assert result["upslope_azimuth_deg"] == 0.0
    assert result["wind_slope_alignment"] == 1.0
    assert result["bearing_deg"] == 0.0


def test_geojson_linestring_and_coordinate_projection() -> None:
    response = client.post(
        "/api/v1/spread/predict",
        json={
            "lat": 37.0,
            "lon": 29.0,
            "wind_azimuth_deg": 90.0,
            "wind_speed_kmh": 36.0,
            "slope_percent": 0.0,
            "horizon_minutes": 60,
        },
    )
    assert response.status_code == 200
    data = response.json()

    assert data["bearing_deg"] == 90.0
    feature = data["vector_geojson"]
    assert feature["type"] == "Feature"
    assert feature["geometry"]["type"] == "LineString"
    coords = feature["geometry"]["coordinates"]
    assert len(coords) == 2

    start_lon, start_lat = coords[0]
    end_lon, end_lat = coords[1]
    assert start_lon == 29.0
    assert start_lat == 37.0
    # 90° Dogu yonunde boylam artmali, enlem neredeyse sabit kalmali
    assert end_lon > start_lon
    assert abs(end_lat - start_lat) < 0.001


def test_zero_wind_and_flat_terrain_uses_base_rate() -> None:
    end_lat, end_lon = destination_point(38.0, 27.0, bearing_deg=0.0, distance_m=0.0)
    assert (end_lat, end_lon) == (38.0, 27.0)

    response = client.post(
        "/api/v1/spread/predict",
        json={
            "lat": 38.0,
            "lon": 27.0,
            "wind_azimuth_deg": 360.0,
            "wind_speed_kmh": 0.0,
            "slope_percent": 0.0,
            "fuel_dryness_factor": 0.0,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["bearing_deg"] == 0.0
    assert data["spread_rate_m_per_min"] == 1.5
    assert data["components"]["wind_contribution_m_per_min"] == 0.0
    assert data["components"]["slope_contribution_m_per_min"] == 0.0


def test_spread_rejects_outside_turkey_coordinates_and_invalid_angles() -> None:
    resp_outside = client.post(
        "/api/v1/spread/predict",
        json={
            "lat": 51.5,
            "lon": -0.12,
            "wind_azimuth_deg": 90.0,
            "wind_speed_kmh": 20.0,
        },
    )
    assert resp_outside.status_code == 422

    resp_bad_angle = client.post(
        "/api/v1/spread/predict",
        json={
            "lat": 37.0,
            "lon": 29.0,
            "wind_azimuth_deg": 400.0,
            "wind_speed_kmh": 20.0,
        },
    )
    assert resp_bad_angle.status_code == 422
