"""Gonullu/STK fotografli ihbar yukleme ve CNN/YOLO on dogrulama endpoint'leri."""

import re
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status

from app.core.audit import record_audit_event
from app.core.security import require_roles, validate_turkey_coordinates
from app.schemas.auth import AuditAction, AuthenticatedUser, UserRole
from app.schemas.report import ReportOverrideRequest, ReportResponse
from app.services.vision_verifier import (
    InvalidImageError,
    PayloadTooLargeError,
    ReportNotFoundError,
    UnsupportedMediaTypeError,
    create_verified_report,
    list_reports,
    override_report_verification,
)

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post(
    "",
    response_model=ReportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Fotografli ve GPS konumunu iceren yangin/duman ihbari gonder",
)
async def submit_vision_report(
    lat: float = Form(..., description="Ihbar enlemi (Turkiye sinirlari icinde)"),
    lon: float = Form(..., description="Ihbar boylami (Turkiye sinirlari icinde)"),
    tc_no: Optional[str] = Form(
        default=None,
        min_length=11,
        max_length=11,
        description="Guvenlik amacli 11 haneli TC Kimlik No",
    ),
    description: Optional[str] = Form(default=None, max_length=500, description="Saha gozlem aciklamasi"),
    image: UploadFile = File(..., description="JPEG, PNG veya WEBP formatinda en fazla 5 MB gorsel"),
    user: AuthenticatedUser = Depends(
        require_roles(UserRole.NGO_VOLUNTEER, UserRole.OGM_OPERATOR, UserRole.ADMIN)
    ),
) -> ReportResponse:
    """Koordinat, TC, MIME tipi, 5 MB boyut ve EXIF temizleme sonrasi duman/ates on dogrulamasi yapar."""
    validate_turkey_coordinates(lat, lon)
    tc_masked: Optional[str] = None
    if tc_no is not None and tc_no.strip():
        cleaned_tc = tc_no.strip()
        if not re.fullmatch(r"[1-9]\d{10}", cleaned_tc):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="TC Kimlik No 11 haneli olmali ve 0 ile baslamamalidir.",
            )
        tc_masked = f"{cleaned_tc[:3]}******{cleaned_tc[-2:]}"
    raw_bytes = await image.read()

    try:
        report = create_verified_report(
            raw_bytes=raw_bytes,
            declared_mime=image.content_type,
            lat=lat,
            lon=lon,
            reporter_id=user.subject,
            reporter_role=user.role.value,
            organization=user.organization,
            description=description,
        )
        report.tc_masked = tc_masked
        return report
    except PayloadTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=str(exc),
        ) from exc
    except UnsupportedMediaTypeError as exc:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=str(exc),
        ) from exc
    except InvalidImageError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


@router.get(
    "",
    response_model=List[ReportResponse],
    summary="On dogrulamadan gecen ihbarlari listele",
)
def get_reports(
    _user: AuthenticatedUser = Depends(
        require_roles(UserRole.NGO_VOLUNTEER, UserRole.OGM_OPERATOR, UserRole.ADMIN)
    ),
) -> List[ReportResponse]:
    """Kayitli saha ihbarlarini son eklenenden baslayarak dondurur."""
    return list_reports()


@router.post(
    "/{report_id}/override",
    response_model=ReportResponse,
    summary="Ihbar on dogrulama durumunu OGM operatoru tarafindan guncelle",
)
def override_report_status(
    report_id: str,
    request: Request,
    payload: ReportOverrideRequest,
    user: AuthenticatedUser = Depends(require_roles(UserRole.OGM_OPERATOR, UserRole.ADMIN)),
) -> ReportResponse:
    """Operatorun ihbar durumunu manuel olarak degistirmesini saglar ve denetim kaydi olusturur."""
    try:
        updated = override_report_verification(
            report_id=report_id,
            new_status=payload.status,
            actor_id=user.subject,
            note=payload.note,
        )
    except ReportNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    record_audit_event(
        actor_id=user.subject,
        actor_role=user.role.value,
        action=AuditAction.REPORT_VERIFICATION_OVERRIDE,
        resource=request.url.path,
        outcome="allowed",
        details={
            "report_id": updated.report_id,
            "new_status": updated.verification.status.value,
            "note": updated.override_note,
        },
    )
    return updated
