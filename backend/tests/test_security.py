"""RBAC yetkilendirme, JWT, cografi sinir, hiz sinirlama ve denetim gunlugu testleri."""

import sys
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.audit import clear_audit_events, get_audit_events, record_audit_event  # noqa: E402
from app.core.rate_limit import get_rate_limiter, rate_limit  # noqa: E402
from app.core.security import (  # noqa: E402
    create_access_token,
    require_roles,
    validate_turkey_coordinates,
)
from app.schemas.auth import AuditAction, AuthenticatedUser, CoordinatePoint, UserRole  # noqa: E402


def _build_test_app() -> FastAPI:
    test_app = FastAPI()
    router = APIRouter()

    @router.post("/dispatch/approve")
    def approve_dispatch(
        point: CoordinatePoint,
        user: AuthenticatedUser = Depends(require_roles(UserRole.OGM_OPERATOR, UserRole.ADMIN)),
    ) -> dict:
        lat, lon = validate_turkey_coordinates(point.lat, point.lon)
        record_audit_event(
            actor_id=user.subject,
            actor_role=user.role.value,
            action=AuditAction.OPERATOR_APPROVAL,
            resource="/dispatch/approve",
            outcome="allowed",
            details={"lat": lat, "lon": lon},
        )
        return {"approved_by": user.subject, "role": user.role.value, "lat": lat, "lon": lon}

    @router.post("/reports/submit")
    def submit_report(
        point: CoordinatePoint,
        user: AuthenticatedUser = Depends(
            require_roles(UserRole.NGO_VOLUNTEER, UserRole.OGM_OPERATOR, UserRole.ADMIN)
        ),
        _: None = Depends(rate_limit(max_requests=3, scope="test_submit_report")),
    ) -> dict:
        lat, lon = validate_turkey_coordinates(point.lat, point.lon)
        return {"submitted_by": user.subject, "role": user.role.value, "lat": lat, "lon": lon}

    test_app.include_router(router)
    return test_app


client = TestClient(_build_test_app())


def setup_function() -> None:
    clear_audit_events()
    get_rate_limiter().reset()


def test_unauthenticated_request_returns_401() -> None:
    response = client.post("/dispatch/approve", json={"lat": 37.2153, "lon": 28.3636})
    assert response.status_code == 401


def test_ngo_volunteer_cannot_approve_dispatch_returns_403_and_audits() -> None:
    response = client.post(
        "/dispatch/approve",
        headers={"X-User-Role": "NGO_VOLUNTEER", "X-User-Id": "stk-gonullu-1"},
        json={"lat": 37.2153, "lon": 28.3636},
    )
    assert response.status_code == 403

    denied_events = get_audit_events(action=AuditAction.AUTH_ACCESS_DENIED)
    assert len(denied_events) == 1
    assert denied_events[0].actor_id == "stk-gonullu-1"
    assert denied_events[0].outcome == "denied"


def test_ogm_operator_and_admin_can_approve_dispatch_with_jwt() -> None:
    ogm_token = create_access_token(subject="ogm-op-42", role=UserRole.OGM_OPERATOR, organization="OGM")
    resp_ogm = client.post(
        "/dispatch/approve",
        headers={"Authorization": f"Bearer {ogm_token}"},
        json={"lat": 36.8969, "lon": 30.7133},
    )
    assert resp_ogm.status_code == 200
    assert resp_ogm.json()["role"] == "OGM_OPERATOR"

    admin_token = create_access_token(subject="admin-1", role=UserRole.ADMIN)
    resp_admin = client.post(
        "/dispatch/approve",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"lat": 38.4237, "lon": 27.1428},
    )
    assert resp_admin.status_code == 200
    assert resp_admin.json()["role"] == "ADMIN"

    approvals = get_audit_events(action=AuditAction.OPERATOR_APPROVAL)
    assert len(approvals) == 2


def test_expired_or_tampered_jwt_returns_401() -> None:
    expired_token = create_access_token(subject="ogm-op-1", role=UserRole.OGM_OPERATOR, expires_minutes=-5)
    resp_expired = client.post(
        "/dispatch/approve",
        headers={"Authorization": f"Bearer {expired_token}"},
        json={"lat": 37.2153, "lon": 28.3636},
    )
    assert resp_expired.status_code == 401

    valid_token = create_access_token(subject="ogm-op-1", role=UserRole.OGM_OPERATOR)
    tampered_token = valid_token[:-4] + "AAAA"
    resp_tampered = client.post(
        "/dispatch/approve",
        headers={"Authorization": f"Bearer {tampered_token}"},
        json={"lat": 37.2153, "lon": 28.3636},
    )
    assert resp_tampered.status_code == 401


def test_coordinates_outside_turkey_return_422() -> None:
    # Atina koordinatlari (Turkiye sinirlari disinda)
    resp_outside = client.post(
        "/reports/submit",
        headers={"X-User-Role": "NGO_VOLUNTEER"},
        json={"lat": 37.9838, "lon": 23.7275},
    )
    assert resp_outside.status_code == 422

    # Guneyde sinir disi
    resp_south = client.post(
        "/reports/submit",
        headers={"X-User-Role": "NGO_VOLUNTEER"},
        json={"lat": 35.5, "lon": 30.0},
    )
    assert resp_south.status_code == 422


def test_turkey_boundary_coordinates_are_accepted() -> None:
    assert validate_turkey_coordinates(35.8, 25.6) == (35.8, 25.6)
    assert validate_turkey_coordinates(42.2, 44.9) == (42.2, 44.9)


def test_rate_limit_blocks_excess_requests_with_429() -> None:
    headers = {"X-User-Role": "NGO_VOLUNTEER", "X-User-Id": "vol-1"}
    payload = {"lat": 37.0, "lon": 29.0}

    for _ in range(3):
        resp = client.post("/reports/submit", headers=headers, json=payload)
        assert resp.status_code == 200

    blocked = client.post("/reports/submit", headers=headers, json=payload)
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers
