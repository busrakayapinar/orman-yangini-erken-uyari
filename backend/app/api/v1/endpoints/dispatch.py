"""Mudahale ekibi konuslanma optimizasyonu ve operator onayi API endpoint'leri."""

from typing import Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Request, status

from app.core.audit import record_audit_event
from app.core.security import require_roles, validate_turkey_coordinates
from app.schemas.auth import AuditAction, AuthenticatedUser, UserRole
from app.schemas.dispatch import (
    DispatchApproveRequest,
    DispatchApproveResponse,
    DispatchOptimizeRequest,
    DispatchPlanResponse,
)
from app.services.team_optimizer import (
    PlanAlreadyApprovedError,
    PlanNotFoundError,
    approve_dispatch_plan,
    optimize_dispatch,
)

router = APIRouter(prefix="/dispatch", tags=["dispatch"])


@router.post(
    "/optimize",
    response_model=DispatchPlanResponse,
    summary="Mudahale ekibi konuslanma optimizasyonu onerisi uret",
)
def optimize_team_dispatch(
    request: Request,
    payload: DispatchOptimizeRequest,
    user: AuthenticatedUser = Depends(require_roles(UserRole.OGM_OPERATOR, UserRole.ADMIN)),
) -> DispatchPlanResponse:
    """Risk skoru, yayilim hizi ve su/yol erisim suresine gore ekip atama onerisi uretir."""
    for sector in payload.sectors:
        validate_turkey_coordinates(sector.lat, sector.lon)
    for team in payload.teams:
        validate_turkey_coordinates(team.lat, team.lon)

    plan = optimize_dispatch(payload=payload, created_by=user.subject)

    record_audit_event(
        actor_id=user.subject,
        actor_role=user.role.value,
        action=AuditAction.DISPATCH_RECOMMENDATION,
        resource=request.url.path,
        outcome="recorded",
        details={
            "plan_id": plan.plan_id,
            "incident_id": plan.incident_id,
            "sectors_count": len(payload.sectors),
            "teams_count": len(payload.teams),
            "assignments_count": len(plan.assignments),
        },
    )
    return plan


@router.post(
    "/{plan_id}/approve",
    response_model=DispatchApproveResponse,
    summary="Konuslanma planini OGM operatoru / Admin onayiyla yururluge al",
)
def approve_team_dispatch(
    plan_id: str,
    request: Request,
    payload: Optional[DispatchApproveRequest] = Body(default=None),
    user: AuthenticatedUser = Depends(require_roles(UserRole.OGM_OPERATOR, UserRole.ADMIN)),
) -> DispatchApproveResponse:
    """Yalnizca OGM_OPERATOR veya ADMIN rolunun onaylayabilecegi denetim kayitli plan onayi."""
    note = payload.note if payload is not None else None
    try:
        approval = approve_dispatch_plan(
            plan_id=plan_id,
            actor_id=user.subject,
            actor_role=user.role.value,
            note=note,
        )
    except PlanNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except PlanAlreadyApprovedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    record_audit_event(
        actor_id=user.subject,
        actor_role=user.role.value,
        action=AuditAction.OPERATOR_APPROVAL,
        resource=request.url.path,
        outcome="allowed",
        details={
            "plan_id": approval.plan_id,
            "assignments_count": approval.assignments_count,
            "note": approval.approval_note,
        },
    )
    return approval
