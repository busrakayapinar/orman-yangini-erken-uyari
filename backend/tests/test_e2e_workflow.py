"""Uctan uca (E2E) yangin ihbari, dogrulama, risk, yayilim, XAI ve ekip konuslanma testleri."""

import io
import sys
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.audit import clear_audit_events, get_audit_events  # noqa: E402
from app.core.security import create_access_token  # noqa: E402
from app.main import app  # noqa: E402
from app.schemas.auth import AuditAction, UserRole  # noqa: E402
from app.services.risk_engine import clear_risk_cache  # noqa: E402
from app.services.team_optimizer import clear_dispatch_plans  # noqa: E402
from app.services.vision_verifier import clear_reports_store  # noqa: E402

client = TestClient(app)


def setup_function() -> None:
    clear_audit_events()
    clear_risk_cache()
    clear_dispatch_plans()
    clear_reports_store()


def _make_fire_and_smoke_png() -> bytes:
    """Orman zemininde alev ve yogun duman iceren sentetik test gorseli uretir."""
    h, w = 128, 128
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    arr[:, :] = [25, 90, 30]
    arr[10:70, 25:105] = [195, 198, 202]
    arr[70:105, 45:85] = [245, 95, 20]
    buf = io.BytesIO()
    Image.fromarray(arr, mode="RGB").save(buf, format="PNG")
    return buf.getvalue()


def test_full_wildfire_early_warning_e2e_workflow() -> None:
    """Ihbar -> CNN/YOLO dogrulama -> Risk & Yayilim & Altin Dakika -> XAI -> Ekip konuslanma onayi."""
    ngo_token = create_access_token(
        subject="akut-gonullu-42",
        role=UserRole.NGO_VOLUNTEER,
        organization="AKUT",
    )
    ogm_token = create_access_token(
        subject="ogm-operator-7",
        role=UserRole.OGM_OPERATOR,
        organization="OGM Mugla",
    )
    ngo_headers = {"Authorization": f"Bearer {ngo_token}"}
    ogm_headers = {"Authorization": f"Bearer {ogm_token}"}

    incident_lat = 36.862
    incident_lon = 28.280

    # 1. STK / Gonullu ihbar gonderimi ve CNN/YOLO on dogrulama
    report_resp = client.post(
        "/api/v1/reports",
        headers=ngo_headers,
        data={
            "tc_no": "10000000146",
            "lat": str(incident_lat),
            "lon": str(incident_lon),
            "description": "Marmaris kuzey yamacinda yogun duman ve alev gozlemi",
        },
        files={"image": ("marmaris_ihbar.png", _make_fire_and_smoke_png(), "image/png")},
    )
    assert report_resp.status_code == 201
    report_data = report_resp.json()
    assert report_data["verification"]["status"] == "VERIFIED_SMOKE"
    assert report_data["image"]["exif_stripped"] is True
    assert report_data["verification"]["confidence_score"] >= 0.45

    list_resp = client.get("/api/v1/reports", headers=ogm_headers)
    assert list_resp.status_code == 200
    assert any(item["report_id"] == report_data["report_id"] for item in list_resp.json())

    # 2. Risk motoru ve GeoJSON bolge guncellemesi
    risk_payload = {
        "region_id": "MUGLA-MARMARIS",
        "lat": incident_lat,
        "lon": incident_lon,
        "temperature_c": 41.0,
        "relative_humidity": 14.0,
        "wind_speed_kmh": 44.0,
        "ndvi_dryness": 0.84,
        "thermal_anomaly": 0.65,
    }
    risk_resp = client.post("/api/v1/risk/evaluate", json=risk_payload)
    assert risk_resp.status_code == 200
    risk_data = risk_resp.json()
    assert risk_data["risk_level"] == "CRITICAL"
    assert risk_data["risk_score"] >= 75.0

    regions_resp = client.get("/api/v1/risk/regions", params={"province": "Mugla"})
    assert regions_resp.status_code == 200
    assert regions_resp.json()["type"] == "FeatureCollection"
    assert len(regions_resp.json()["features"]) >= 1

    # 3. Yayilim vektoru ve Altin Dakika su/yol erisim analizi
    spread_resp = client.post(
        "/api/v1/spread/predict",
        json={
            "region_id": "MUGLA-MARMARIS",
            "lat": incident_lat,
            "lon": incident_lon,
            "wind_azimuth_deg": 45.0,
            "wind_speed_kmh": 44.0,
            "slope_percent": 32.0,
            "upslope_azimuth_deg": 45.0,
            "fuel_dryness_factor": 0.84,
            "horizon_minutes": 60,
        },
    )
    assert spread_resp.status_code == 200
    spread_data = spread_resp.json()
    assert spread_data["spread_rate_m_per_min"] > 0.0
    assert spread_data["vector_geojson"]["geometry"]["type"] == "LineString"

    access_resp = client.post(
        "/api/v1/access/golden-minute",
        json={"lat": incident_lat, "lon": incident_lon},
    )
    assert access_resp.status_code == 200
    access_data = access_resp.json()
    assert access_data["estimated_arrival_minutes"] > 0.0
    assert access_data["nearest_water_source"] is not None

    # 4. XAI (SHAP) aciklanabilirlik ozeti
    xai_resp = client.post(
        "/api/v1/xai/explain",
        json={**risk_payload, "slope_deg": 24.0},
    )
    assert xai_resp.status_code == 200
    xai_data = xai_resp.json()
    assert len(xai_data["contributions"]) == 6
    shap_sum = round(sum(c["shap_value"] for c in xai_data["contributions"]), 2)
    assert round(xai_data["base_score"] + shap_sum, 2) == xai_data["risk_score"]
    assert "%" in xai_data["summary_tr"]

    # 5. Ekip konuslanma optimizasyonu ve RBAC denetimli operator onayi
    optimize_resp = client.post(
        "/api/v1/dispatch/optimize",
        headers=ogm_headers,
        json={
            "incident_id": f"INC-{report_data['report_id']}",
            "sectors": [
                {
                    "sector_id": "SEC-MARMARIS-1",
                    "name": "Marmaris Kuzey Yamaci",
                    "lat": incident_lat,
                    "lon": incident_lon,
                    "risk_score": risk_data["risk_score"],
                    "spread_rate_m_per_min": spread_data["spread_rate_m_per_min"],
                    "water_access_minutes": access_data["estimated_arrival_minutes"],
                    "road_distance_km": access_data["nearest_forest_road"]["distance_km"],
                }
            ],
            "teams": [
                {
                    "team_id": "TEAM-ARAZOZ-01",
                    "name": "Marmaris Arazoz 1",
                    "team_type": "arazoz",
                    "lat": 36.870,
                    "lon": 28.290,
                }
            ],
        },
    )
    assert optimize_resp.status_code == 200
    plan_data = optimize_resp.json()
    assert plan_data["status"] == "PENDING_APPROVAL"
    assert len(plan_data["assignments"]) == 1
    plan_id = plan_data["plan_id"]

    # STK gonullusu konuslanma onaylayamaz (403 + audit)
    forbidden_approve = client.post(
        f"/api/v1/dispatch/{plan_id}/approve",
        headers=ngo_headers,
        json={"note": "Yetkisiz onay denemesi"},
    )
    assert forbidden_approve.status_code == 403

    # OGM operatoru konuslanma planini onaylar (200 + audit)
    approve_resp = client.post(
        f"/api/v1/dispatch/{plan_id}/approve",
        headers=ogm_headers,
        json={"note": "E2E dogrulama sonrasi ekip sevk edildi"},
    )
    assert approve_resp.status_code == 200
    approval_data = approve_resp.json()
    assert approval_data["status"] == "APPROVED"
    assert approval_data["approved_by"] == "ogm-operator-7"

    # Denetim izi (Audit trail) kontrolu
    assert len(get_audit_events(action=AuditAction.DISPATCH_RECOMMENDATION)) == 1
    assert len(get_audit_events(action=AuditAction.OPERATOR_APPROVAL)) == 1
    assert len(get_audit_events(action=AuditAction.AUTH_ACCESS_DENIED)) == 1
