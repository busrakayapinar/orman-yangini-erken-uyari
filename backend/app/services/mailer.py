"""Brevo HTTP API ile dogrulama kodu e-postasi gonderimi."""

import logging

import httpx

from app.core.config import Settings

logger = logging.getLogger(__name__)

_BREVO_URL = "https://api.brevo.com/v3/smtp/email"


class MailDeliveryError(Exception):
    """E-posta saglayicisi iletiyi kabul etmedi."""


def is_configured(settings: Settings) -> bool:
    return bool(settings.BREVO_API_KEY.strip() and settings.MAIL_FROM.strip())


def send_code_email(settings: Settings, to_email: str, code: str, purpose_text: str) -> None:
    """Kodu gonderir. Kod ve alici adresi gunluklere yazilmaz."""
    body = (
        f"{purpose_text} için doğrulama kodunuz: {code}\n\n"
        "Kod 15 dakika geçerlidir. Kodu kimseyle paylaşmayın.\n"
        "Bu işlemi siz yapmadıysanız bu e-postayı yok sayabilirsiniz."
    )
    try:
        response = httpx.post(
            _BREVO_URL,
            headers={"api-key": settings.BREVO_API_KEY.strip()},
            json={
                "sender": {"name": "Orman Yangını Erken Uyarı", "email": settings.MAIL_FROM.strip()},
                "to": [{"email": to_email}],
                "subject": f"{purpose_text} doğrulama kodu",
                "textContent": body,
            },
            timeout=15,
        )
    except httpx.HTTPError as exc:
        logger.error("E-posta servisine ulasilamadi: %s", type(exc).__name__)
        raise MailDeliveryError from exc
    if response.status_code >= 300:
        logger.error("E-posta servisi iletiyi reddetti: HTTP %s", response.status_code)
        raise MailDeliveryError
