"""RBAC yetkilendirme, JWT dogrulama ve Turkiye cografi sinir denetimi."""

import base64
import hashlib
import hmac
import json
import math
import time
from typing import Callable, Optional

from fastapi import Depends, Header, HTTPException, Request, status

from app.core.audit import record_audit_event
from app.core.config import Settings, get_settings
from app.schemas.auth import AuditAction, AuthenticatedUser, TokenPayload, UserRole


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + padding)


def create_access_token(
    subject: str,
    role: UserRole,
    organization: Optional[str] = None,
    expires_minutes: Optional[int] = None,
    settings: Optional[Settings] = None,
) -> str:
    """HS256 algoritmasi ile imzalanmis JWT erisim belirteci uretir."""
    cfg = settings or get_settings()
    now = int(time.time())
    ttl_minutes = expires_minutes if expires_minutes is not None else cfg.ACCESS_TOKEN_EXPIRE_MINUTES
    payload = TokenPayload(
        sub=subject,
        role=role,
        org=organization,
        iat=now,
        exp=now + (ttl_minutes * 60),
    )

    header_b64 = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(payload.model_dump_json().encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    signature = hmac.new(cfg.SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(signature)}"


def decode_access_token(token: str, settings: Optional[Settings] = None) -> TokenPayload:
    """JWT belirtecini dogrular, suresini kontrol eder ve icerigini dondurur."""
    cfg = settings or get_settings()
    parts = token.split(".")
    if len(parts) != 3:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Gecersiz JWT bicimi.",
        )

    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(cfg.SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256).digest()

    try:
        provided_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="JWT imzasi dogrulanamadi.",
            )
        payload_data = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        payload = TokenPayload(**payload_data)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="JWT icerigi cozumlenemedi.",
        ) from exc

    if payload.exp < int(time.time()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="JWT suresi dolmus.",
        )
    return payload


def get_current_user(
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    x_user_role: Optional[str] = Header(default=None, alias="X-User-Role"),
    x_user_id: Optional[str] = Header(default=None, alias="X-User-Id"),
    x_user_org: Optional[str] = Header(default=None, alias="X-User-Org"),
    settings: Settings = Depends(get_settings),
) -> AuthenticatedUser:
    """Bearer JWT uzerinden aktif kullaniciyi cozumler.

    X-User-Role basligi dogrulanmamis bir beyandir; yalnizca gelistirme ortaminda kabul edilir.
    """
    if authorization:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token.strip():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Gecersiz Authorization basligi. 'Bearer <token>' bekleniyor.",
            )
        payload = decode_access_token(token.strip(), settings=settings)
        return AuthenticatedUser(
            subject=payload.sub,
            role=payload.role,
            organization=payload.org,
            auth_method="bearer",
        )

    if x_user_role and settings.APP_ENV.strip().lower() == "development":
        try:
            role = UserRole(x_user_role.strip().upper())
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Tanimsiz kullanici rolu: {x_user_role}",
            ) from exc

        return AuthenticatedUser(
            subject=(x_user_id or f"header:{role.value.lower()}").strip(),
            role=role,
            organization=x_user_org.strip() if x_user_org else None,
            auth_method="header",
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Kimlik dogrulama gerekli (Bearer token).",
    )


def require_roles(*allowed_roles: UserRole) -> Callable[..., AuthenticatedUser]:
    """Belirtilen rollere sahip olmayan istekleri 403 Forbidden ile reddeden bagimlilik."""
    if not allowed_roles:
        raise ValueError("En az bir rol belirtilmelidir.")

    allowed_set = set(allowed_roles)

    def _role_guard(
        request: Request,
        user: AuthenticatedUser = Depends(get_current_user),
    ) -> AuthenticatedUser:
        if user.role not in allowed_set:
            record_audit_event(
                actor_id=user.subject,
                actor_role=user.role.value,
                action=AuditAction.AUTH_ACCESS_DENIED,
                resource=request.url.path,
                outcome="denied",
                details={
                    "method": request.method,
                    "required_roles": sorted(r.value for r in allowed_set),
                },
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Bu islem icin yetkiniz yok. Gerekli roller: "
                    f"{', '.join(sorted(r.value for r in allowed_set))}"
                ),
            )
        return user

    return _role_guard


def validate_turkey_coordinates(
    lat: float,
    lon: float,
    settings: Optional[Settings] = None,
) -> tuple[float, float]:
    """Koordinatlarin Turkiye sinirlari (35.8..42.2 N, 25.6..44.9 E) icinde oldugunu dogrular."""
    if not (math.isfinite(lat) and math.isfinite(lon)):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Koordinatlar gecerli sonlu sayilar olmalidir.",
        )

    cfg = settings or get_settings()
    in_lat = cfg.TR_MIN_LAT <= lat <= cfg.TR_MAX_LAT
    in_lon = cfg.TR_MIN_LON <= lon <= cfg.TR_MAX_LON

    if not (in_lat and in_lon):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Koordinatlar Turkiye sinirlari disinda "
                f"(lat: {cfg.TR_MIN_LAT}..{cfg.TR_MAX_LAT}, "
                f"lon: {cfg.TR_MIN_LON}..{cfg.TR_MAX_LON}). "
                f"Verilen: lat={lat}, lon={lon}"
            ),
        )
    return lat, lon
