"""Uye kaydi, TC/telefon ile giris ve sifremi unuttum akisi testleri."""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.v1.endpoints.auth import clear_users_store  # noqa: E402
from app.core.config import Settings, get_settings  # noqa: E402
from app.main import app  # noqa: E402

client = TestClient(app)


def setup_function() -> None:
    clear_users_store()


def test_register_and_login_with_tc_or_phone(monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "OPERATOR_INVITE_CODE", "test-davet-kodu")
    reg_resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ahmet Yilmaz",
            "tc_no": "12345678950",
            "phone": "05321234567",
            "email": "ahmet@example.com",
            "password": "gucluSifre123",
            "role": "OGM_OPERATOR",
            "invite_code": "test-davet-kodu",
        },
    )
    assert reg_resp.status_code == 201
    reg_data = reg_resp.json()
    assert reg_data["access_token"]
    assert reg_data["full_name"] == "Ahmet Yilmaz"
    assert reg_data["role"] == "OGM_OPERATOR"

    # Ayni TC ile tekrar kayit 409 donmeli
    dup_resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Mehmet Yilmaz",
            "tc_no": "12345678950",
            "phone": "05339998877",
            "email": "mehmet@example.com",
            "password": "gucluSifre123",
        },
    )
    assert dup_resp.status_code == 409

    # TC ile giris
    tc_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "12345678950", "password": "gucluSifre123"},
    )
    assert tc_login.status_code == 200
    assert tc_login.json()["access_token"]

    # Telefon ile giris
    phone_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "0532 123 45 67", "password": "gucluSifre123"},
    )
    assert phone_login.status_code == 200
    assert phone_login.json()["full_name"] == "Ahmet Yilmaz"

    # Hatali sifre 401
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "12345678950", "password": "yanlisSifre"},
    )
    assert bad_login.status_code == 401


def test_forgot_and_reset_password_flow() -> None:
    client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Zeynep Kaya",
            "tc_no": "23456789060",
            "phone": "05441112233",
            "email": "zeynep@example.com",
            "password": "ilkSifre123",
        },
    )

    forgot_resp = client.post(
        "/api/v1/auth/forgot-password",
        json={"identifier": "05441112233"},
    )
    assert forgot_resp.status_code == 200
    code = forgot_resp.json()["reset_code"]
    assert len(code) == 6

    reset_resp = client.post(
        "/api/v1/auth/reset-password",
        json={
            "identifier": "23456789060",
            "reset_code": code,
            "new_password": "yeniSifre456",
        },
    )
    assert reset_resp.status_code == 200

    # Eski sifre reddedilmeli, yeni sifre kabul edilmeli
    old_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "05441112233", "password": "ilkSifre123"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "23456789060", "password": "yeniSifre456"},
    )
    assert new_login.status_code == 200


def test_register_rejects_admin_role() -> None:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Sahte Yonetici",
            "tc_no": "34567890170",
            "phone": "05551112233",
            "email": "sahte@example.com",
            "password": "gucluSifre123",
            "role": "ADMIN",
        },
    )
    assert resp.status_code == 422


def test_role_header_is_ignored_outside_development() -> None:
    headers = {"X-User-Role": "ADMIN"}
    try:
        for env in ("production", "staging"):
            app.dependency_overrides[get_settings] = lambda env=env: Settings(APP_ENV=env)
            assert client.get("/api/v1/auth/audit", headers=headers).status_code == 401
            assert client.get("/api/v1/reports", headers=headers).status_code == 401
    finally:
        app.dependency_overrides.clear()


def test_operator_signup_requires_valid_invite_code(monkeypatch) -> None:
    payload = {
        "full_name": "Davetsiz Operator",
        "tc_no": "45678901280",
        "phone": "05561112233",
        "email": "davetsiz@example.com",
        "password": "gucluSifre123",
        "role": "OGM_OPERATOR",
    }

    def register(**extra) -> int:
        return client.post("/api/v1/auth/register", json={**payload, **extra}).status_code

    # Kod tanimli degilse operator kaydi tamamen kapali
    monkeypatch.setattr(get_settings(), "OPERATOR_INVITE_CODE", "")
    assert register() == 403
    assert register(invite_code="") == 403
    assert register(invite_code="herhangi") == 403

    monkeypatch.setattr(get_settings(), "OPERATOR_INVITE_CODE", "dogru-kod")
    assert register() == 403
    assert register(invite_code="yanlış-kod") == 403
    # Gonullu kaydi kod istemez; reddedilen denemeler hesap olusturmamis olmali
    assert register(role="NGO_VOLUNTEER") == 201
    clear_users_store()
    assert register(invite_code="dogru-kod") == 201


def test_register_rejects_tc_with_wrong_check_digits() -> None:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Hatali Tc",
            "tc_no": "12345678901",
            "phone": "05571112233",
            "email": "hatali@example.com",
            "password": "gucluSifre123",
        },
    )
    assert resp.status_code == 422
