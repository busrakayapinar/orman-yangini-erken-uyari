"""Mudahale ekibi konuslanma optimizasyonu ve operator onayi testleri."""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.audit import clear_audit_events, get_audit_events  # noqa: E402
from app.core.security import create_access_token  # noqa: E402
from app.main import app  # noqa: E402
from app.schemas.auth import AuditAction, UserRole  # noqa: E402
from app.services.team_optimizer import clear_dispatch_plans  # noqa: E402

client = TestClient(app)


def setup_function() -> None:
    clear_audit_events()
    clear_dispatch_plans()


def _sample_optimize_payload() -> dict:
    return {
        "incident_id": "INC-2026-061",
        "sectors": [
            {
                "sector_id": "SEC-LOW",
                "name": "Ikincil Yamaç Sektoru",
                "lat": 37.210,
                "lon": 28.360,
                "risk_score": 45.0,
                "spread_rate_m_per_min": 8.0,
                "water_access_minutes": 28.0,
                "road_distance_km": 6.5,
            },
            {
                "sector_id": "SEC-CRITICAL",
                "name": "Marmaris Stratejik Su Havzasi",
                "lat": 36.862,
                "lon": 28.280,
                "risk_score": 92.0,
                "spread_rate_m_per_min": 36.0,
                "water_access_minutes": 5.5,
                "road_distance_km": 0.6,
            },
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
    }


def test_critical_sector_with_close_water_gets_highest_priority_and_team() -> None:
    """Kabul kriteri: Kritik riskli ve su ikmaline yakin stratejik sektorler en yuksek oncelikle ekip alir."""
    token = create_access_token(subject="ogm-op-1", role=UserRole.OGM_OPERATOR, organization="OGM")
    response = client.post(
        "/api/v1/dispatch/optimize",
        headers={"Authorization": f"Bearer {token}"},
        json=_sample_optimize_payload(),
    )
    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "PENDING_APPROVAL"
    assert data["plan_id"].startswith("PLAN-")
    assert data["sector_priorities"][0]["sector_id"] == "SEC-CRITICAL"
    assert data["sector_priorities"][0]["priority_score"] > data["sector_priorities"][1]["priority_score"]
    assert data["sector_priorities"][0]["is_within_golden_minute"] is True

    # Tek ekip en kritik sektore atanmali
    assert len(data["assignments"]) == 1
    assert data["assignments"][0]["sector_id"] == "SEC-CRITICAL"
    assert data["assignments"][0]["team_id"] == "TEAM-ARAZOZ-01"
    assert data["unassigned_sector_ids"] == ["SEC-LOW"]
    assert data["unassigned_team_ids"] == []

    rec_events = get_audit_events(action=AuditAction.DISPATCH_RECOMMENDATION)
    assert len(rec_events) == 1
    assert rec_events[0].actor_id == "ogm-op-1"
    assert rec_events[0].details["plan_id"] == data["plan_id"]


def test_optimize_computes_water_access_automatically_when_omitted() -> None:
    token = create_access_token(subject="admin-1", role=UserRole.ADMIN)
    payload = {
        "sectors": [
            {
                "sector_id": "SEC-MARMARIS",
                "lat": 36.862,
                "lon": 28.280,
                "risk_score": 85.0,
                "spread_rate_m_per_min": 22.0,
            }
        ],
        "teams": [
            {
                "team_id": "TEAM-HELI-01",
                "team_type": "hava_araci",
                "lat": 36.950,
                "lon": 28.450,
            }
        ],
    }
    response = client.post(
        "/api/v1/dispatch/optimize",
        headers={"Authorization": f"Bearer {token}"},
        json=payload,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["sector_priorities"][0]["water_access_minutes"] <= 15.0
    assert data["sector_priorities"][0]["is_within_golden_minute"] is True
    assert data["assignments"][0]["team_type"] == "hava_araci"


def test_approve_requires_ogm_operator_or_admin_and_records_audit() -> None:
    """Kabul kriteri: Yalnizca OGM_OPERATOR / ADMIN onaylayabilir ve onay audit.py'ye kaydedilir."""
    ogm_token = create_access_token(subject="ogm-op-99", role=UserRole.OGM_OPERATOR, organization="OGM")
    opt_resp = client.post(
        "/api/v1/dispatch/optimize",
        headers={"Authorization": f"Bearer {ogm_token}"},
        json=_sample_optimize_payload(),
    )
    assert opt_resp.status_code == 200
    plan_id = opt_resp.json()["plan_id"]

    # Kimliksiz istek 401 donmeli
    unauth_resp = client.post(f"/api/v1/dispatch/{plan_id}/approve")
    assert unauth_resp.status_code == 401

    # STK gonullusu 403 donmeli ve red olayi denetim gunlugune yazilmali
    ngo_token = create_access_token(subject="ngo-vol-1", role=UserRole.NGO_VOLUNTEER, organization="AKUT")
    ngo_resp = client.post(
        f"/api/v1/dispatch/{plan_id}/approve",
        headers={"Authorization": f"Bearer {ngo_token}"},
        json={"note": "Onay denemesi"},
    )
    assert ngo_resp.status_code == 403
    denied = get_audit_events(action=AuditAction.AUTH_ACCESS_DENIED)
    assert len(denied) == 1
    assert denied[0].actor_id == "ngo-vol-1"

    # OGM_OPERATOR onayi basarili olmali ve OPERATOR_APPROVAL denetim kaydi olusmali
    approve_resp = client.post(
        f"/api/v1/dispatch/{plan_id}/approve",
        headers={"Authorization": f"Bearer {ogm_token}"},
        json={"note": "Arazoz Marmaris stratejik sektorune sevk edildi."},
    )
    assert approve_resp.status_code == 200
    approved = approve_resp.json()
    assert approved["plan_id"] == plan_id
    assert approved["status"] == "APPROVED"
    assert approved["approved_by"] == "ogm-op-99"
    assert approved["approved_role"] == "OGM_OPERATOR"
    assert approved["assignments_count"] == 1

    approvals = get_audit_events(action=AuditAction.OPERATOR_APPROVAL)
    assert len(approvals) == 1
    assert approvals[0].actor_id == "ogm-op-99"
    assert approvals[0].details["plan_id"] == plan_id

    # Ayni plan ikinci kez onaylanmaya calisilirsa 409 Conflict donmeli
    second_resp = client.post(
        f"/api/v1/dispatch/{plan_id}/approve",
        headers={"Authorization": f"Bearer {ogm_token}"},
    )
    assert second_resp.status_code == 409


def test_dispatch_error_cases_and_coordinate_validation() -> None:
    admin_token = create_access_token(subject="admin-2", role=UserRole.ADMIN)

    # Bilinmeyen plan_id -> 404
    not_found = client.post(
        "/api/v1/dispatch/PLAN-UNKNOWN/approve",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert not_found.status_code == 404

    # Turkiye sinirlari disindaki koordinat -> 422
    bad_coords = _sample_optimize_payload()
    bad_coords["sectors"][0]["lat"] = 51.50
    bad_coords["sectors"][0]["lon"] = -0.12
    coord_resp = client.post(
        "/api/v1/dispatch/optimize",
        headers={"Authorization": f"Bearer {admin_token}"},
        json=bad_coords,
    )
    assert coord_resp.status_code == 422
