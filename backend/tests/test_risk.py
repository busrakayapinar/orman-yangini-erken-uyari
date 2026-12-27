"""Yangin risk motoru, TTL onbellekleme ve GeoJSON endpoint testleri."""

import sys
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402
from app.services.risk_engine import (  # noqa: E402
    classify_risk_level,
    clear_risk_cache,
    compute_risk_scores_vectorized,
)

client = TestClient(app)


def setup_function() -> None:
    clear_risk_cache()


def test_high_temp_low_humidity_high_wind_returns_critical() -> None:
    response = client.post(
        "/api/v1/risk/evaluate",
        json={
            "region_id": "MUGLA-MARMARIS",
            "lat": 36.85,
            "lon": 28.27,
            "temperature_c": 41.0,
            "relative_humidity": 14.0,
            "wind_speed_kmh": 46.0,
            "ndvi_dryness": 0.82,
            "thermal_anomaly": 0.4,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["risk_score"] >= 75.0
    assert data["risk_level"] == "CRITICAL"
    assert data["cached"] is False
    assert 0.0 <= data["components"]["temperature_factor"] <= 100.0


def test_cool_humid_calm_scenario_returns_low() -> None:
    response = client.post(
        "/api/v1/risk/evaluate",
        json={
            "temperature_c": 14.0,
            "relative_humidity": 78.0,
            "wind_speed_kmh": 6.0,
            "ndvi_dryness": 0.18,
            "thermal_anomaly": 0.0,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["risk_score"] < 25.0
    assert data["risk_level"] == "LOW"


def test_vectorized_batch_scoring_consistency() -> None:
    temps = np.array([12.0, 28.0, 42.0])
    hums = np.array([80.0, 45.0, 12.0])
    winds = np.array([5.0, 22.0, 50.0])
    ndvis = np.array([0.15, 0.50, 0.90])
    thermals = np.array([0.0, 0.10, 0.80])

    scores, breakdown = compute_risk_scores_vectorized(temps, hums, winds, ndvis, thermals)
    assert scores.shape == (3,)
    assert scores[0] < scores[1] < scores[2]
    assert classify_risk_level(float(scores[0])).value == "LOW"
    assert classify_risk_level(float(scores[2])).value == "CRITICAL"
    assert len(breakdown["temperature_factor"]) == 3


def test_regions_geojson_returns_valid_feature_collection() -> None:
    response = client.get("/api/v1/risk/regions")
    assert response.status_code == 200
    data = response.json()

    assert data["type"] == "FeatureCollection"
    assert isinstance(data["features"], list)
    assert len(data["features"]) >= 5
    assert data["cached"] is False

    for feature in data["features"]:
        assert feature["type"] == "Feature"
        assert feature["geometry"]["type"] == "Polygon"
        coords = feature["geometry"]["coordinates"][0]
        assert len(coords) >= 4
        # Polygon kapanis ve Turkiye sinir kontrolu (lon, lat)
        assert coords[0] == coords[-1]
        for lon, lat in coords:
            assert 25.6 <= lon <= 44.9
            assert 35.8 <= lat <= 42.2

        props = feature["properties"]
        assert 0.0 <= props["risk_score"] <= 100.0
        assert props["risk_level"] in {"LOW", "MODERATE", "HIGH", "CRITICAL"}


def test_regions_geojson_filters_by_min_level_and_province() -> None:
    resp_critical = client.get("/api/v1/risk/regions", params={"min_level": "CRITICAL"})
    assert resp_critical.status_code == 200
    features = resp_critical.json()["features"]
    assert len(features) >= 1
    assert all(f["properties"]["risk_level"] == "CRITICAL" for f in features)

    resp_province = client.get("/api/v1/risk/regions", params={"province": "Mugla"})
    assert resp_province.status_code == 200
    prov_features = resp_province.json()["features"]
    assert len(prov_features) == 1
    assert prov_features[0]["properties"]["region_id"] == "MUGLA-MARMARIS"


def test_ttl_cache_hits_on_repeated_requests() -> None:
    first_regions = client.get("/api/v1/risk/regions").json()
    second_regions = client.get("/api/v1/risk/regions").json()
    assert first_regions["cached"] is False
    assert second_regions["cached"] is True

    payload = {
        "region_id": "ANTALYA-MANAVGAT",
        "temperature_c": 38.0,
        "relative_humidity": 20.0,
        "wind_speed_kmh": 35.0,
        "ndvi_dryness": 0.75,
        "thermal_anomaly": 0.25,
    }
    first_eval = client.post("/api/v1/risk/evaluate", json=payload).json()
    second_eval = client.post("/api/v1/risk/evaluate", json=payload).json()
    assert first_eval["cached"] is False
    assert second_eval["cached"] is True
    assert first_eval["risk_score"] == second_eval["risk_score"]

    clear_risk_cache()
    after_clear = client.post("/api/v1/risk/evaluate", json=payload).json()
    assert after_clear["cached"] is False


def test_evaluate_rejects_invalid_or_outside_turkey_coordinates() -> None:
    resp_outside = client.post(
        "/api/v1/risk/evaluate",
        json={
            "lat": 48.8566,
            "lon": 2.3522,
            "temperature_c": 30.0,
            "relative_humidity": 40.0,
            "wind_speed_kmh": 20.0,
            "ndvi_dryness": 0.5,
        },
    )
    assert resp_outside.status_code == 422

    resp_partial = client.post(
        "/api/v1/risk/evaluate",
        json={
            "lat": 37.0,
            "temperature_c": 30.0,
            "relative_humidity": 40.0,
            "wind_speed_kmh": 20.0,
            "ndvi_dryness": 0.5,
        },
    )
    assert resp_partial.status_code == 422
