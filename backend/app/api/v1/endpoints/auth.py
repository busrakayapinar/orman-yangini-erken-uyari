"""Kullanici kaydi, TC/telefon ile giris, sifre sifirlama, demo JWT ve denetim izi endpoint'leri."""

import hashlib
import hmac
import re
import secrets
from typing import List, Optional, Union

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field, field_validator

from app.core.audit import get_audit_events
from app.core.config import Settings, get_settings
from app.core.rate_limit import rate_limit
from app.core.security import create_access_token, require_roles
from app.core.tc_identity import is_valid_tc_no, mask_tc_no
from app.schemas.auth import AuditAction, AuditEvent, AuthenticatedUser, UserRole
from app.services import account_store, mailer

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
    tc_masked: str
    phone: str
    email: str
    role: UserRole
    organization: Optional[str] = None


class RegisterPendingResponse(BaseModel):
    """Kayit kodu gonderildi; hesap kod dogrulanana kadar olusmaz."""

    message: str
    registration_id: str = Field(..., description="Kod dogrulama adiminda gonderilecek kimlik")
    dev_code: Optional[str] = Field(default=None, description="Yalnizca gelistirme ortaminda dolu gelir")


class RegisterVerifyRequest(BaseModel):
    """E-postaya gelen kodla kaydi tamamlama istegi."""

    registration_id: str = Field(..., min_length=10, max_length=64)
    code: str = Field(..., pattern=r"^[0-9]{6}$", description="6 haneli dogrulama kodu")


class ForgotPasswordRequest(BaseModel):
    """Sifre sifirlama kodu talep istegi."""

    identifier: str = Field(..., min_length=5, max_length=120, description="TC Kimlik No, Telefon No veya E-posta")


class ForgotPasswordResponse(BaseModel):
    """Sifre sifirlama kodu yaniti."""

    message: str
    dev_code: Optional[str] = Field(default=None, description="Yalnizca gelistirme ortaminda dolu gelir")


class ResetPasswordRequest(BaseModel):
    """Dogrulama kodu ile yeni sifre belirleme istegi."""

    identifier: str = Field(..., min_length=5, max_length=120, description="TC Kimlik No, Telefon No veya E-posta")
    reset_code: str = Field(..., pattern=r"^[0-9]{6}$", description="6 haneli dogrulama kodu")
    new_password: str = Field(..., min_length=6, max_length=128, description="Yeni sifre")


def _find_user_by_identifier(identifier: str) -> Optional[dict]:
    raw = identifier.strip()
    if "@" in raw:
        return account_store.find_user(email=raw.lower())
    return account_store.find_user(tc_no=raw, phone=_normalize_phone(raw))


def _exposes_dev_code(settings: Settings) -> bool:
    return settings.APP_ENV.strip().lower() == "development" and not mailer.is_configured(settings)


def _can_deliver_code(settings: Settings) -> bool:
    return mailer.is_configured(settings) or _exposes_dev_code(settings)


def _ensure_not_registered(tc_no: str, phone: str, email: str) -> None:
    checks = (
        ({"tc_no": tc_no}, "Bu TC Kimlik No ile kayitli bir hesap zaten var."),
        ({"phone": phone}, "Bu telefon numarasi ile kayitli bir hesap zaten var."),
        ({"email": email}, "Bu e-posta adresi ile kayitli bir hesap zaten var."),
    )
    for query, message in checks:
        if account_store.find_user(**query) is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=message)


def _auth_response(user: dict) -> AuthUserResponse:
    role = UserRole(user["role"])
    token = create_access_token(
        subject=user["user_id"], role=role, organization=user["organization"]
    )
    return AuthUserResponse(
        access_token=token,
        user_id=user["user_id"],
        full_name=user["full_name"],
        tc_masked=user["tc_masked"],
        phone=user["phone"],
        email=user["email"],
        role=role,
        organization=user["organization"],
    )


def _create_account(record: dict) -> AuthUserResponse:
    try:
        user = account_store.create_user(record)
    except account_store.DuplicateAccountError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu bilgilerle kayitli bir hesap zaten var.",
        ) from exc
    return _auth_response(user)


@router.post(
    "/register",
    response_model=Union[AuthUserResponse, RegisterPendingResponse],
    status_code=status.HTTP_202_ACCEPTED,
    responses={201: {"model": AuthUserResponse, "description": "E-posta ayari yok: hesap kodsuz olustu"}},
    summary="Uye kaydini baslat; e-posta ayarliysa dogrulama kodu gonder",
    dependencies=[Depends(rate_limit(max_requests=10))],
)
def register_user(
    payload: RegisterRequest,
    response: Response,
    settings: Settings = Depends(get_settings),
) -> Union[AuthUserResponse, RegisterPendingResponse]:
    """E-posta ayarliysa hesap kod dogrulaninca olusur; ayarli degilse kayit kodsuz tamamlanir."""
    if payload.role == UserRole.OGM_OPERATOR and not _is_valid_invite_code(
        payload.invite_code, settings.OPERATOR_INVITE_CODE
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="OGM operatoru kaydi icin gecerli bir davet kodu gerekli.",
        )
    _ensure_not_registered(payload.tc_no, payload.phone, payload.email)

    pending = {
        "full_name": payload.full_name.strip(),
        "tc_hash": account_store.hash_tc_no(payload.tc_no),
        "tc_masked": mask_tc_no(payload.tc_no),
        "phone": payload.phone,
        "email": payload.email,
        "password_hash": _hash_password(payload.password),
        "role": payload.role.value,
        "organization": payload.organization
        or ("OGM" if payload.role == UserRole.OGM_OPERATOR else "STK"),
    }
    if not _can_deliver_code(settings):
        response.status_code = status.HTTP_201_CREATED
        return _create_account(pending)

    try:
        registration_id, code = account_store.issue_code(
            account_store.PURPOSE_REGISTER, payload.email, pending
        )
    except account_store.CodeLimitError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Bu adrese yakin zamanda kod gonderildi. En az 1 dakika bekleyin; gunluk sinir 5 koddur.",
        ) from exc

    if _exposes_dev_code(settings):
        return RegisterPendingResponse(
            message="Gelistirme ortami: kod e-posta yerine yanitta dondu.",
            registration_id=registration_id,
            dev_code=code,
        )
    try:
        mailer.send_code_email(settings, payload.email, code, "Üyelik kaydı")
    except mailer.MailDeliveryError as exc:
        account_store.discard_code(registration_id)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Dogrulama e-postasi gonderilemedi. E-posta adresinizi kontrol edip yeniden deneyin.",
        ) from exc
    return RegisterPendingResponse(
        message="6 haneli dogrulama kodu e-posta adresinize gonderildi (15 dakika gecerli).",
        registration_id=registration_id,
    )


@router.post(
    "/register/verify",
    response_model=AuthUserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="E-postaya gelen kodla uyeligi tamamla",
    dependencies=[Depends(rate_limit(max_requests=20))],
)
def verify_registration(payload: RegisterVerifyRequest) -> AuthUserResponse:
    pending = account_store.consume_code(
        account_store.PURPOSE_REGISTER, payload.registration_id, payload.code
    )
    if pending is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Dogrulama kodu hatali veya suresi dolmus. Hesap olusturulmadi.",
        )
    return _create_account(pending)


@router.post(
    "/login",
    response_model=AuthUserResponse,
    summary="Telefon No veya TC Kimlik No ve sifre ile giris yap",
    dependencies=[Depends(rate_limit(max_requests=20))],
)
def login_user(payload: LoginRequest) -> AuthUserResponse:
    user = _find_user_by_identifier(payload.identifier)
    if user is None or not _verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="TC/Telefon numarasi veya sifre hatali.",
        )
    return _auth_response(user)


def _send_reset_email(settings: Settings, code_id: str, email: str, code: str) -> None:
    try:
        mailer.send_code_email(settings, email, code, "Şifre yenileme")
    except mailer.MailDeliveryError:
        account_store.discard_code(code_id)


@router.post(
    "/forgot-password",
    response_model=ForgotPasswordResponse,
    summary="Sifre yenileme kodunu kayitli e-postaya gonder",
    dependencies=[Depends(rate_limit(max_requests=10))],
)
def forgot_password(
    payload: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    settings: Settings = Depends(get_settings),
) -> ForgotPasswordResponse:
    """Hesap olsa da olmasa da ayni yaniti verir; boylece kimin kayitli oldugu ogrenilemez."""
    if not _can_deliver_code(settings):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Sifre yenileme su an kullanilamiyor.",
        )
    response = ForgotPasswordResponse(
        message=(
            "Bu bilgiye ait bir hesap varsa kayitli e-posta adresine 6 haneli kod gonderildi "
            "(15 dakika gecerli). Yeni kod icin en az 1 dakika bekleyin."
        )
    )
    user = _find_user_by_identifier(payload.identifier)
    if user is None:
        return response
    try:
        code_id, code = account_store.issue_code(
            account_store.PURPOSE_RESET, user["email"], {"user_id": user["user_id"]}
        )
    except account_store.CodeLimitError:
        return response
    if _exposes_dev_code(settings):
        response.dev_code = code
    else:
        background_tasks.add_task(_send_reset_email, settings, code_id, user["email"], code)
    return response


@router.post(
    "/reset-password",
    summary="Dogrulama kodu ile yeni sifre belirle",
    dependencies=[Depends(rate_limit(max_requests=20))],
)
def reset_password(payload: ResetPasswordRequest) -> dict:
    user = _find_user_by_identifier(payload.identifier)
    code_id = (
        account_store.latest_code_id(account_store.PURPOSE_RESET, user["email"]) if user else None
    )
    used = (
        account_store.consume_code(account_store.PURPOSE_RESET, code_id, payload.reset_code)
        if code_id
        else None
    )
    if user is None or used is None or used["user_id"] != user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Dogrulama kodu hatali veya suresi dolmus.",
        )
    account_store.set_password_hash(user["user_id"], _hash_password(payload.new_password))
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
