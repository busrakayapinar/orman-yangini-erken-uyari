"""Uye kaydi, TC/telefon ile giris ve sifremi unuttum akisi testleri."""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings, get_settings  # noqa: E402
from app.core.rate_limit import get_rate_limiter  # noqa: E402
from app.main import app  # noqa: E402
from app.services import account_store, mailer  # noqa: E402
from tests.auth_helpers import register_and_verify  # noqa: E402

client = TestClient(app)


def setup_function() -> None:
    account_store.clear_all()
    get_rate_limiter().reset()


def test_register_and_login_with_tc_or_phone(monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "OPERATOR_INVITE_CODE", "test-davet-kodu")
    reg_resp = register_and_verify(
        client,
        {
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
    register_and_verify(
        client,
        {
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
    code = forgot_resp.json()["dev_code"]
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
    assert register(role="NGO_VOLUNTEER") == 202
    account_store.clear_all()
    assert register(invite_code="dogru-kod") == 202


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


NEW_USER = {
    "full_name": "Yeni Uye",
    "tc_no": "10000000146",
    "phone": "05301112233",
    "email": "yeni@example.com",
    "password": "gucluSifre123",
}


def _login_status(password: str = "gucluSifre123") -> int:
    return client.post(
        "/api/v1/auth/login", json={"identifier": NEW_USER["phone"], "password": password}
    ).status_code


def _verify(registration_id: str, code: str) -> int:
    return client.post(
        "/api/v1/auth/register/verify", json={"registration_id": registration_id, "code": code}
    ).status_code


def _wrong(code: str) -> str:
    return "000000" if code != "000000" else "111111"


def test_account_is_created_only_after_correct_code() -> None:
    pending = client.post("/api/v1/auth/register", json=NEW_USER)
    assert pending.status_code == 202
    body = pending.json()
    assert "access_token" not in body
    assert _login_status() == 401

    assert _verify(body["registration_id"], _wrong(body["dev_code"])) == 400
    assert _login_status() == 401

    assert _verify(body["registration_id"], body["dev_code"]) == 201
    assert _login_status() == 200
    # Kod tek kullanimlik
    assert _verify(body["registration_id"], body["dev_code"]) == 400


def test_code_locks_after_too_many_attempts_and_expires(monkeypatch) -> None:
    body = client.post("/api/v1/auth/register", json=NEW_USER).json()
    for _ in range(account_store.MAX_CODE_ATTEMPTS):
        assert _verify(body["registration_id"], _wrong(body["dev_code"])) == 400
    assert _verify(body["registration_id"], body["dev_code"]) == 400

    account_store.clear_all()
    body = client.post("/api/v1/auth/register", json=NEW_USER).json()
    real_time = account_store.time.time
    monkeypatch.setattr(
        account_store.time, "time", lambda: real_time() + account_store.CODE_TTL_SECONDS + 1
    )
    assert _verify(body["registration_id"], body["dev_code"]) == 400


def test_resend_cooldown_and_daily_limit(monkeypatch) -> None:
    assert client.post("/api/v1/auth/register", json=NEW_USER).status_code == 202
    assert client.post("/api/v1/auth/register", json=NEW_USER).status_code == 429
    monkeypatch.setattr(account_store, "RESEND_COOLDOWN_SECONDS", 0)
    for _ in range(account_store.MAX_CODES_PER_DAY - 1):
        assert client.post("/api/v1/auth/register", json=NEW_USER).status_code == 202
    assert client.post("/api/v1/auth/register", json=NEW_USER).status_code == 429


def test_forgot_password_does_not_reveal_accounts() -> None:
    register_and_verify(client, NEW_USER)
    unknown = client.post("/api/v1/auth/forgot-password", json={"identifier": "05999999999"})
    known = client.post("/api/v1/auth/forgot-password", json={"identifier": NEW_USER["phone"]})
    assert unknown.status_code == known.status_code == 200
    assert unknown.json()["message"] == known.json()["message"]
    bad = client.post(
        "/api/v1/auth/reset-password",
        json={"identifier": "05999999999", "reset_code": "123456", "new_password": "yeniSifre1"},
    )
    assert bad.status_code == 400


def test_production_mails_code_and_never_returns_it(monkeypatch) -> None:
    prod = Settings(APP_ENV="production", BREVO_API_KEY="test", MAIL_FROM="a@example.com")
    sent = []
    monkeypatch.setattr(mailer, "send_code_email", lambda s, to, code, text: sent.append((to, code)))
    app.dependency_overrides[get_settings] = lambda: prod
    try:
        resp = client.post("/api/v1/auth/register", json=NEW_USER)
        assert resp.status_code == 202
        assert resp.json()["dev_code"] is None
        assert sent[0][0] == NEW_USER["email"]
        assert sent[0][1] not in resp.text
        assert _verify(resp.json()["registration_id"], sent[0][1]) == 201

        # Gonderim basarisizsa hesap da bekleyen kod da kalmaz
        def fail(*_args) -> None:
            raise mailer.MailDeliveryError

        account_store.clear_all()
        monkeypatch.setattr(mailer, "send_code_email", fail)
        assert client.post("/api/v1/auth/register", json=NEW_USER).status_code == 502
        assert account_store.latest_code_id("register", NEW_USER["email"]) is None

        # Saglayici ayarli degilse kayit kodsuz tamamlanir, kod hic uretilmez
        prod.BREVO_API_KEY = ""
        direct = client.post("/api/v1/auth/register", json=NEW_USER)
        assert direct.status_code == 201
        assert direct.json()["access_token"]
        assert "dev_code" not in direct.json()
        assert _login_status() == 200
        assert client.post("/api/v1/auth/register", json=NEW_USER).status_code == 409
        operator = {**NEW_USER, "role": "OGM_OPERATOR"}
        assert client.post("/api/v1/auth/register", json=operator).status_code == 403
        # Sifre yenileme kod gerektirdigi icin kapali kalir
        forgot = client.post("/api/v1/auth/forgot-password", json={"identifier": NEW_USER["phone"]})
        assert forgot.status_code == 503
    finally:
        app.dependency_overrides.clear()


def test_tc_no_is_not_stored_in_plain_text() -> None:
    register_and_verify(client, NEW_USER)
    user = account_store.find_user(tc_no=NEW_USER["tc_no"])
    assert user is not None
    assert NEW_USER["tc_no"] not in str(user)


def test_accounts_survive_restart_with_database(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(get_settings(), "DATABASE_URL", f"sqlite:///{(tmp_path / 'a.db').as_posix()}")
    account_store._engine_for.cache_clear()
    try:
        assert register_and_verify(client, NEW_USER).status_code == 201
        account_store._engine().dispose()
        account_store._engine_for.cache_clear()
        assert _login_status() == 200
        account_store._engine().dispose()
    finally:
        account_store._engine_for.cache_clear()
