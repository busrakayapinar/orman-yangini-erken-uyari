"""Kimlik dogrulama, RBAC rolleri ve cografi koordinat semalari."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class UserRole(str, Enum):
    """Sistemdeki kurumsal yetki rolleri."""

    OGM_OPERATOR = "OGM_OPERATOR"
    NGO_VOLUNTEER = "NGO_VOLUNTEER"
    ADMIN = "ADMIN"


class AuthenticatedUser(BaseModel):
    """Istek baglaminda dogrulanmis kullanici bilgisi."""

    subject: str = Field(..., min_length=1, description="Kullanici veya servis kimligi")
    role: UserRole = Field(..., description="Atanmis RBAC rolu")
    organization: Optional[str] = Field(default=None, description="Kurum veya STK adi")
    auth_method: str = Field(default="bearer", description="Dogrulama yontemi (bearer | header)")


class TokenPayload(BaseModel):
    """JWT erisim belirteci icerigi."""

    sub: str = Field(..., min_length=1, description="Kullanici kimligi")
    role: UserRole = Field(..., description="Kullanici rolu")
    org: Optional[str] = Field(default=None, description="Kurum kodu")
    exp: int = Field(..., description="Bitis zamani (Unix epoch saniye)")
    iat: int = Field(..., description="Olusturulma zamani (Unix epoch saniye)")


class CoordinatePoint(BaseModel):
    """Turkiye sinirlari icinde dogrulanacak cografi nokta."""

    lat: float = Field(..., description="Enlem (WGS84)")
    lon: float = Field(..., description="Boylam (WGS84)")


class AuditAction(str, Enum):
    """Denetim gunlugune kaydedilecek kritik islem turleri."""

    DISPATCH_RECOMMENDATION = "DISPATCH_RECOMMENDATION"
    OPERATOR_APPROVAL = "OPERATOR_APPROVAL"
    REPORT_VERIFICATION_OVERRIDE = "REPORT_VERIFICATION_OVERRIDE"
    AUTH_ACCESS_DENIED = "AUTH_ACCESS_DENIED"


class AuditEvent(BaseModel):
    """Yapilandirilmis denetim kaydi semasi."""

    timestamp: datetime = Field(..., description="UTC islem zamani")
    actor_id: str = Field(..., description="Islemi yapan kullanici kimligi")
    actor_role: str = Field(..., description="Islemi yapan kullanici rolu")
    action: AuditAction = Field(..., description="Islem turu")
    resource: str = Field(..., description="Etkilenen kaynak veya endpoint")
    outcome: str = Field(..., description="Sonuc (allowed | denied | recorded)")
    details: dict = Field(default_factory=dict, description="Ek baglam verisi")
