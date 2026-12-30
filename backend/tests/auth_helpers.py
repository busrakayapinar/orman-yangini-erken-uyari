"""Testlerde kodlu uyelik akisini tamamlayan yardimci."""

from app.services import account_store


def register_and_verify(client, payload: dict):
    """Kaydi baslatir, gelistirme kodunu dogrular ve son yaniti dondurur."""
    pending = client.post("/api/v1/auth/register", json=payload)
    if pending.status_code != 202:
        return pending
    body = pending.json()
    response = client.post(
        "/api/v1/auth/register/verify",
        json={"registration_id": body["registration_id"], "code": body["dev_code"]},
    )
    # Ayni adrese hemen ardindan sifre kodu istenebilsin diye bekleme suresini kaldirir
    account_store.discard_code(body["registration_id"])
    return response
