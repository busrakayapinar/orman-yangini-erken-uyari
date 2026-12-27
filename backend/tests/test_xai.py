"""SHAP / XAI aciklanabilir yapay zeka servisi ve endpoint testleri."""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402

client = TestClient(app)


def test_xai_explain_high_risk_additivity_and_turkish_summary() -> None:
    response = client.post(
        "/api/v1/xai/explain",
        json={
            "region_id": "MUGLA-MARMARIS",
            "lat": 36.85,
            "lon": 28.27,
            "temperature_c": 41.0,
            "relative_humidity": 15.0,
            "wind_speed_kmh": 42.0,
            "ndvi_dryness": 0.85,
            "thermal_anomaly": 0.45,
            "slope_deg": 28.0,
        },
    )
    assert response.status_code == 200
    data = response.json()

    assert data["region_id"] == "MUGLA-MARMARIS"
    assert data["risk_score"] >= 75.0
    assert data["risk_level"] == "CRITICAL"
    assert len(data["contributions"]) == 6

    shap_sum = round(sum(c["shap_value"] for c in data["contributions"]), 2)
    assert round(data["base_score"] + shap_sum, 2) == data["risk_score"]
    assert data["total_contribution"] == round(data["risk_score"] - data["base_score"], 2)

    abs_vals = [abs(c["shap_value"]) for c in data["contributions"]]
    assert abs_vals == sorted(abs_vals, reverse=True)

    assert "%" in data["summary_tr"]
    assert "kaynaklanıyor" in data["summary_tr"]
    assert len(data["top_drivers"]) >= 1


def test_xai_explain_low_risk_negative_contributions() -> None:
    response = client.post(
        "/api/v1/xai/explain",
        json={
            "temperature_c": 12.0,
            "relative_humidity": 82.0,
            "wind_speed_kmh": 4.0,
            "ndvi_dryness": 0.15,
            "thermal_anomaly": 0.0,
            "slope_deg": 2.0,
        },
    )
    assert response.status_code == 200
    data = response.json()

    assert data["risk_score"] < data["base_score"]
    assert data["risk_level"] == "LOW"
    assert all(c["shap_value"] < 0 for c in data["contributions"])
    assert all(c["direction"] == "negative" for c in data["contributions"])

    shap_sum = round(sum(c["shap_value"] for c in data["contributions"]), 2)
    assert round(data["base_score"] + shap_sum, 2) == data["risk_score"]
    assert "altına çekiyor" in data["summary_tr"]


def test_xai_explain_baseline_inputs_yield_zero_shap() -> None:
    response = client.post(
        "/api/v1/xai/explain",
        json={
            "temperature_c": 22.0,
            "relative_humidity": 50.0,
            "wind_speed_kmh": 15.0,
            "ndvi_dryness": 0.40,
            "thermal_anomaly": 0.05,
            "slope_deg": 12.0,
        },
    )
    assert response.status_code == 200
    data = response.json()

    assert data["risk_score"] == data["base_score"]
    assert data["total_contribution"] == 0.0
    assert all(c["shap_value"] == 0.0 for c in data["contributions"])
    assert all(c["direction"] == "neutral" for c in data["contributions"])


def test_xai_explain_mixed_positive_and_negative_drivers() -> None:
    response = client.post(
        "/api/v1/xai/explain",
        json={
            "temperature_c": 39.0,
            "relative_humidity": 78.0,
            "wind_speed_kmh": 30.0,
            "ndvi_dryness": 0.70,
            "thermal_anomaly": 0.0,
            "slope_deg": 5.0,
        },
    )
    assert response.status_code == 200
    data = response.json()

    directions = {c["direction"] for c in data["contributions"]}
    assert "positive" in directions
    assert "negative" in directions

    shap_sum = round(sum(c["shap_value"] for c in data["contributions"]), 2)
    assert round(data["base_score"] + shap_sum, 2) == data["risk_score"]
    assert abs(sum(c["share_percent"] for c in data["contributions"]) - 100.0) <= 0.5
    assert "azaltıyor" in data["summary_tr"]


def test_xai_explain_rejects_invalid_or_outside_turkey_coordinates() -> None:
    resp_partial = client.post(
        "/api/v1/xai/explain",
        json={
            "lat": 37.0,
            "temperature_c": 30.0,
            "relative_humidity": 40.0,
            "wind_speed_kmh": 20.0,
            "ndvi_dryness": 0.5,
        },
    )
    assert resp_partial.status_code == 422

    resp_outside = client.post(
        "/api/v1/xai/explain",
        json={
            "lat": 51.5,
            "lon": -0.1,
            "temperature_c": 30.0,
            "relative_humidity": 40.0,
            "wind_speed_kmh": 20.0,
            "ndvi_dryness": 0.5,
        },
    )
    assert resp_outside.status_code == 422
