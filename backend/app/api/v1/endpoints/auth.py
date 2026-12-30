"""Kullanici kaydi, TC/telefon ile giris, sifre sifirlama, demo JWT ve denetim izi endpoint'leri."""

import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, field_validator

from app.core.audit import get_audit_events
from app.core.config import Settings, get_settings
from app.core.security import create_access_token, require_roles
from app.core.tc_identity import is_valid_tc_no
from app.schemas.auth import AuditAction, AuditEvent, AuthenticatedUser, UserRole

router = APIRouter(prefix="/auth", tags=["auth"])


def _normalize_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone)
    if digits.startswith("90") and len(digits) == 12:
        digits = "0" + digits[2:]
    elif len(digits) == 10 and digits.startswith("5"):
        digits = "0" + digits
    return digits


def _hash_password(password: str, salt: Optional[str] = None) -> str:
    salt_hex = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_hex.encode("utf-8"), 100_000)
    return f"{salt_hex}${dk.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    actual = _hash_password(password, salt=salt_hex)
    return hmac.compare_digest(actual, f"{salt_hex}${expected_hex}")


def _is_valid_invite_code(provided: Optional[str], expected: str) -> bool:
    """Davet kodunu sabit sureli karsilastirir; kod tanimli degilse her zaman reddeder."""
    expected = expected.strip()
    if not expected or not provided:
        return False
    return hmac.compare_digest(provided.strip().encode("utf-8"), expected.encode("utf-8"))


# In-memory kullanici ve sifre sifirlama deposu
_USERS_BY_ID: Dict[str, dict] = {}
_RESET_CODES: Dict[str, dict] = {}


def clear_users_store() -> None:
    """Testler icin kullanici ve sifirlama kodu deposunu temizler."""
    _USERS_BY_ID.clear()
    _RESET_CODES.clear()


class RegisterRequest(BaseModel):
    """Yeni kullanici kayit istegi."""

    full_name: str = Field(..., min_length=2, max_length=100, description="Ad Soyad")
    tc_no: str = Field(..., min_length=11, max_length=11, description="11 haneli TC Kimlik No")
    phone: str = Field(..., min_length=10, max_length=20, description="Telefon numarasi")
    email: str = Field(..., min_length=5, max_length=120, description="E-posta adresi")
    password: str = Field(..., min_length=6, max_length=128, description="En az 6 karakterli sifre")
    role: UserRole = Field(default=UserRole.NGO_VOLUNTEER, description="Kullanici rolu")
    organization: Optional[str] = Field(default=None, max_length=64, description="Kurum veya STK adi")
    invite_code: Optional[str] = Field(
        default=None, max_length=256, description="OGM_OPERATOR kaydi icin zorunlu davet kodu"
    )

    @field_validator("role")
    @classmethod
    def validate_role(cls, value: UserRole) -> UserRole:
        if value == UserRole.ADMIN:
            raise ValueError("ADMIN rolu ile kayit olunamaz.")
        return value

    @field_validator("tc_no")
    @classmethod
    def validate_tc_no(cls, value: str) -> str:
        cleaned = value.strip()
        if not is_valid_tc_no(cleaned):
            raise ValueError("Gecerli bir TC Kimlik No girin.")
        return cleaned

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        normalized = _normalize_phone(value)
        if not re.fullmatch(r"05\d{9}", normalized):
            raise ValueError("Gecerli bir Turkiye cep telefonu numarasi girin (orn. 05XXXXXXXXX).")
        return normalized

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", cleaned):
            raise ValueError("Gecerli bir e-posta adresi girin.")
        return cleaned


class LoginRequest(BaseModel):
    """Telefon No veya TC Kimlik No ile giris istegi."""

    identifier: str = Field(..., min_length=10, max_length=32, description="Telefon No veya TC Kimlik No")
    password: str = Field(..., min_length=1, max_length=128, description="Kullanici sifresi")


class AuthUserResponse(BaseModel):
    """Giris/kayit sonrasi donen kullanici ve JWT yaniti."""

    access_token: str
    token_type: str = "bearer"
    user_id: str
    full_name: str
    tc_no: str
    phone: str
    email: str
    role: UserRole
    organization: Optional[str] = None


class ForgotPasswordRequest(BaseModel):
    """Sifre sifirlama kodu talep istegi."""

    identifier: str = Field(..., min_length=5, max_length=120, description="TC Kimlik No, Telefon No veya E-posta")


class ForgotPasswordResponse(BaseModel):
    """Sifre sifirlama kodu yaniti."""

    message: str
    reset_code: Optional[str] = Field(
        default=None,
        description="Gelistirme/demo ortami icin uretilen 6 haneli dogrulama kodu",
    )


class ResetPasswordRequest(BaseModel):
    """Dogrulama kodu ile yeni sifre belirleme istegi."""

    identifier: str = Field(..., min_length=5, max_length=120, description="TC Kimlik No, Telefon No veya E-posta")
    reset_code: str = Field(..., min_length=6, max_length=6, description="6 haneli dogrulama kodu")
    new_password: str = Field(..., min_length=6, max_length=128, description="Yeni sifre")


def get_account_tc_no(user_id: str) -> Optional[str]:
    """Kayitli hesabin TC Kimlik No bilgisini dondurur; hesap bellekte yoksa None."""
    user = _USERS_BY_ID.get(user_id)
    return user["tc_no"] if user else None


def _find_user_by_identifier(identifier: str) -> Optional[dict]:
    raw = identifier.strip()
    lower = raw.lower()
    norm_phone = _normalize_phone(raw)
    for user in _USERS_BY_ID.values():
        if user["tc_no"] == raw or user["phone"] == norm_phone or user["email"] == lower:
            return user
    return None


@router.post(
    "/register",
    response_model=AuthUserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ad soyad, TC, telefon no, e-posta ve sifre ile uye kaydi",
)
def register_user(
    payload: RegisterRequest,
    settings: Settings = Depends(get_settings),
) -> AuthUserResponse:
    if payload.role == UserRole.OGM_OPERATOR and not _is_valid_invite_code(
        payload.invite_code, settings.OPERATOR_INVITE_CODE
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="OGM operatoru kaydi icin gecerli bir davet kodu gerekli.",
        )

    for existing in _USERS_BY_ID.values():
        if existing["tc_no"] == payload.tc_no:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu TC Kimlik No ile kayitli bir hesap zaten var.",
            )
        if existing["phone"] == payload.phone:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu telefon numarasi ile kayitli bir hesap zaten var.",
            )
        if existing["email"] == payload.email:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu e-posta adresi ile kayitli bir hesap zaten var.",
            )

    user_id = f"usr-{secrets.token_hex(4)}"
    org = payload.organization or ("OGM" if payload.role == UserRole.OGM_OPERATOR else "STK")
    user_record = {
        "user_id": user_id,
        "full_name": payload.full_name.strip(),
        "tc_no": payload.tc_no,
        "phone": payload.phone,
        "email": payload.email,
        "password_hash": _hash_password(payload.password),
        "role": payload.role,
        "organization": org,
    }
    _USERS_BY_ID[user_id] = user_record

    token = create_access_token(
        subject=user_id,
        role=payload.role,
        organization=org,
    )
    return AuthUserResponse(
        access_token=token,
        user_id=user_id,
        full_name=user_record["full_name"],
        tc_no=user_record["tc_no"],
        phone=user_record["phone"],
        email=user_record["email"],
        role=user_record["role"],
        organization=user_record["organization"],
    )


@router.post(
    "/login",
    response_model=AuthUserResponse,
    summary="Telefon No veya TC Kimlik No ve sifre ile giris yap",
)
def login_user(payload: LoginRequest) -> AuthUserResponse:
    user = _find_user_by_identifier(payload.identifier)
    if user is None or not _verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="TC/Telefon numarasi veya sifre hatali.",
        )

    token = create_access_token(
        subject=user["user_id"],
        role=user["role"],
        organization=user["organization"],
    )
    return AuthUserResponse(
        access_token=token,
        user_id=user["user_id"],
        full_name=user["full_name"],
        tc_no=user["tc_no"],
        phone=user["phone"],
        email=user["email"],
        role=user["role"],
        organization=user["organization"],
    )


@router.post(
    "/forgot-password",
    response_model=ForgotPasswordResponse,
    summary="Sifre sifirlama kodu olustur",
)
def forgot_password(
    payload: ForgotPasswordRequest,
    settings: Settings = Depends(get_settings),
) -> ForgotPasswordResponse:
    user = _find_user_by_identifier(payload.identifier)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bu bilgiye ait kayitli kullanici bulunamadi.",
        )

    code = f"{secrets.randbelow(900000) + 100000}"
    _RESET_CODES[user["user_id"]] = {
        "code": code,
        "expires_at": datetime.now(timezone.utc) + timedelta(minutes=15),
    }

    return ForgotPasswordResponse(
        message="6 haneli sifre sifirlama kodu olusturuldu (15 dakika gecerli).",
        reset_code=code if settings.APP_ENV.lower() != "production" else None,
    )


@router.post(
    "/reset-password",
    summary="Dogrulama kodu ile yeni sifre belirle",
)
def reset_password(payload: ResetPasswordRequest) -> dict:
    user = _find_user_by_identifier(payload.identifier)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Kullanici bulunamadi.",
        )

    record = _RESET_CODES.get(user["user_id"])
    if record is None or record["code"] != payload.reset_code.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sifirlama kodu gecersiz.",
        )

    if datetime.now(timezone.utc) > record["expires_at"]:
        _RESET_CODES.pop(user["user_id"], None)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sifirlama kodunun suresi dolmus.",
        )

    user["password_hash"] = _hash_password(payload.new_password)
    _RESET_CODES.pop(user["user_id"], None)
    return {"message": "Sifreniz basariyla guncellendi. Yeni sifrenizle giris yapabilirsiniz."}


class DemoTokenRequest(BaseModel):
    """Gelistirme/demo ortami icin tek tikla JWT uretim istegi."""

    role: UserRole = Field(default=UserRole.OGM_OPERATOR, description="Hedef RBAC rolu")
    subject: Optional[str] = Field(default=None, max_length=64, description="Opsiyonel kullanici kimligi")
    organization: Optional[str] = Field(default=None, max_length=64, description="Kurum veya STK adi")


class DemoTokenResponse(BaseModel):
    """Uretilen JWT erisim belirteci yaniti."""

    access_token: str
    token_type: str = "bearer"
    role: UserRole
    subject: str
    organization: Optional[str] = None


@router.post(
    "/demo-token",
    response_model=DemoTokenResponse,
    summary="Gelistirme ve canli demo ortami icin rol bazli JWT uret",
)
def issue_demo_token(
    payload: DemoTokenRequest,
    settings: Settings = Depends(get_settings),
) -> DemoTokenResponse:
    """Yalnizca production disi ortamlarda hizli demo JWT belirteci uretir."""
    if settings.APP_ENV.lower() == "production":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo token uretimi production ortaminda kapalidir.",
        )

    default_subjects = {
        UserRole.OGM_OPERATOR: ("ogm-operator-demo", "OGM"),
        UserRole.NGO_VOLUNTEER: ("stk-gonullu-demo", "AKUT"),
        UserRole.ADMIN: ("admin-demo", "OGM-Merkez"),
    }
    default_sub, default_org = default_subjects[payload.role]
    subject = payload.subject or default_sub
    organization = payload.organization or default_org

    token = create_access_token(
        subject=subject,
        role=payload.role,
        organization=organization,
    )
    return DemoTokenResponse(
        access_token=token,
        role=payload.role,
        subject=subject,
        organization=organization,
    )


@router.get(
    "/audit",
    response_model=List[AuditEvent],
    summary="Denetim gunlugu kayitlarini listele",
)
def list_audit_events(
    action: Optional[AuditAction] = Query(default=None, description="Islem turu filtresi"),
    _user: AuthenticatedUser = Depends(require_roles(UserRole.OGM_OPERATOR, UserRole.ADMIN)),
) -> List[AuditEvent]:
    """Yalnizca OGM_OPERATOR ve ADMIN rollerinin erisebildigi denetim izi listesi."""
    return get_audit_events(action=action)
