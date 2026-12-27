"""Mudahale ekibi konuslanma optimizasyonu ve plan onay servisi."""

import math
import threading
import uuid
from datetime import datetime, timezone
from typing import Optional

from app.schemas.access import AccessAnalysisRequest
from app.schemas.dispatch import (
    AvailableTeam,
    DispatchApproveResponse,
    DispatchOptimizeRequest,
    DispatchPlanResponse,
    SectorCandidate,
    SectorPriorityScore,
    TeamAssignment,
    TeamType,
)
from app.services.access_routing import analyze_golden_minute_access, haversine_km

_DEFAULT_SPEED_KMH: dict[TeamType, float] = {
    "arazoz": 40.0,
    "ilk_mudahale": 55.0,
    "hava_araci": 180.0,
}

# Sektor oncelik agirliklari (toplam = 1.00)
_WEIGHT_RISK = 0.45
_WEIGHT_SPREAD = 0.30
_WEIGHT_WATER_PROXIMITY = 0.25

_PLAN_LOCK = threading.Lock()
_PLAN_STORE: dict[str, DispatchPlanResponse] = {}


class PlanNotFoundError(KeyError):
    """Belirtilen plan_id bulunamadiginda firlatilir."""


class PlanAlreadyApprovedError(ValueError):
    """Plan zaten onaylanmis oldugunda firlatilir."""


def _resolve_water_access(sector: SectorCandidate) -> tuple[float, float]:
    """Sektorun su/yol erisim suresini (dk) ve orman yolu mesafesini (km) dondurur."""
    if sector.water_access_minutes is not None:
        road_km = sector.road_distance_km if sector.road_distance_km is not None else 1.0
        return float(sector.water_access_minutes), float(road_km)

    access = analyze_golden_minute_access(
        AccessAnalysisRequest(
            region_id=sector.sector_id,
            lat=sector.lat,
            lon=sector.lon,
            terrain_factor=sector.terrain_factor,
        )
    )
    road_km = (
        sector.road_distance_km
        if sector.road_distance_km is not None
        else access.nearest_forest_road.distance_km
    )
    return access.estimated_arrival_minutes, road_km


def compute_sector_priority(sector: SectorCandidate) -> tuple[SectorPriorityScore, float]:
    """Bolge risk skoru, yayilim hizi ve su/yol erisim suresini birlestirerek oncelik puani uretir."""
    water_minutes, road_km = _resolve_water_access(sector)

    risk_component = min(max(sector.risk_score, 0.0), 100.0)
    spread_component = min(sector.spread_rate_m_per_min / 60.0, 1.0) * 100.0
    # Su ikmaline ve yola yakinlik (Altin Dakika <= 15 dk) stratejik mudahale degerini artirir
    water_proximity_component = 100.0 * math.exp(-water_minutes / 15.0)

    priority = (
        _WEIGHT_RISK * risk_component
        + _WEIGHT_SPREAD * spread_component
        + _WEIGHT_WATER_PROXIMITY * water_proximity_component
    )
    priority_clamped = round(min(max(priority, 0.0), 100.0), 2)

    score_obj = SectorPriorityScore(
        sector_id=sector.sector_id,
        name=sector.name,
        priority_score=priority_clamped,
        risk_score=round(sector.risk_score, 2),
        spread_rate_m_per_min=round(sector.spread_rate_m_per_min, 2),
        water_access_minutes=round(water_minutes, 2),
        is_within_golden_minute=water_minutes <= 15.0,
    )
    return score_obj, road_km


def _team_suitability_multiplier(
    team: AvailableTeam,
    sector_priority: SectorPriorityScore,
    road_km: float,
) -> float:
    """Ekip turunun sektor kosullarina gore uygunluk katsayisini hesaplar."""
    multiplier = 1.0
    if team.team_type == "arazoz":
        if sector_priority.is_within_golden_minute and road_km <= 3.0:
            multiplier += 0.12
        elif road_km > 8.0:
            multiplier -= 0.15
    elif team.team_type == "hava_araci":
        if sector_priority.spread_rate_m_per_min >= 25.0 or not sector_priority.is_within_golden_minute:
            multiplier += 0.14
    elif team.team_type == "ilk_mudahale":
        if sector_priority.priority_score >= 70.0:
            multiplier += 0.08
    return max(0.5, multiplier)


def _score_team_for_sector(
    team: AvailableTeam,
    sector: SectorCandidate,
    sector_priority: SectorPriorityScore,
    road_km: float,
) -> tuple[float, float, float]:
    """Bir ekibin verilen sektore atanma skorunu, mesafesini ve ETA'sini hesaplar."""
    distance_km = haversine_km(team.lat, team.lon, sector.lat, sector.lon)
    speed_kmh = team.speed_kmh or _DEFAULT_SPEED_KMH[team.team_type]
    # Kara ekipleri arazi katsayisindan etkilenir, hava araci dogrudan ucar
    effective_dist_km = distance_km if team.team_type == "hava_araci" else distance_km * sector.terrain_factor
    eta_minutes = (effective_dist_km / speed_kmh) * 60.0

    eta_factor = math.exp(-eta_minutes / 45.0)
    suitability = _team_suitability_multiplier(team, sector_priority, road_km)
    capacity_bonus = min(1.0 + (team.capacity_score - 1.0) * 0.1, 1.25)

    raw_score = sector_priority.priority_score * (0.55 + 0.45 * eta_factor) * suitability * capacity_bonus
    assignment_score = round(min(max(raw_score, 0.0), 100.0), 2)
    return assignment_score, round(distance_km, 3), round(eta_minutes, 2)


def optimize_dispatch(
    payload: DispatchOptimizeRequest,
    created_by: str,
) -> DispatchPlanResponse:
    """Sektorleri onceliklendirir ve mevcut ekipleri en kritik sektorlere atar."""
    scored_sectors: list[tuple[SectorCandidate, SectorPriorityScore, float]] = []
    for sector in payload.sectors:
        priority_obj, road_km = compute_sector_priority(sector)
        scored_sectors.append((sector, priority_obj, road_km))

    # En yuksek oncelik puanindan dusuge sirala
    scored_sectors.sort(key=lambda item: item[1].priority_score, reverse=True)
    ordered_priorities = [item[1] for item in scored_sectors]

    remaining_teams = list(payload.teams)
    assignments: list[TeamAssignment] = []
    unassigned_sector_ids: list[str] = []

    for sector, priority_obj, road_km in scored_sectors:
        if not remaining_teams:
            unassigned_sector_ids.append(sector.sector_id)
            continue

        best_idx = 0
        best_metrics: Optional[tuple[float, float, float]] = None
        for idx, team in enumerate(remaining_teams):
            metrics = _score_team_for_sector(team, sector, priority_obj, road_km)
            if best_metrics is None or metrics[0] > best_metrics[0]:
                best_metrics = metrics
                best_idx = idx

        chosen_team = remaining_teams.pop(best_idx)
        assert best_metrics is not None
        assign_score, dist_km, eta_min = best_metrics

        rationale = (
            f"Oncelik={priority_obj.priority_score} "
            f"(risk={priority_obj.risk_score}, yayilim={priority_obj.spread_rate_m_per_min} m/dk, "
            f"su_erisimi={priority_obj.water_access_minutes} dk); "
            f"{chosen_team.team_type} intikal={eta_min} dk."
        )
        assignments.append(
            TeamAssignment(
                team_id=chosen_team.team_id,
                team_type=chosen_team.team_type,
                sector_id=sector.sector_id,
                sector_priority_score=priority_obj.priority_score,
                travel_distance_km=dist_km,
                estimated_eta_minutes=eta_min,
                assignment_score=assign_score,
                rationale=rationale,
            )
        )

    plan = DispatchPlanResponse(
        plan_id=f"PLAN-{uuid.uuid4().hex[:8].upper()}",
        status="PENDING_APPROVAL",
        incident_id=payload.incident_id,
        created_at=datetime.now(timezone.utc),
        created_by=created_by,
        sector_priorities=ordered_priorities,
        assignments=assignments,
        unassigned_team_ids=[t.team_id for t in remaining_teams],
        unassigned_sector_ids=unassigned_sector_ids,
    )

    with _PLAN_LOCK:
        _PLAN_STORE[plan.plan_id] = plan

    return plan


def approve_dispatch_plan(
    plan_id: str,
    actor_id: str,
    actor_role: str,
    note: Optional[str] = None,
) -> DispatchApproveResponse:
    """Bekleyen konuslanma planini operator onayiyla aktif hale getirir."""
    with _PLAN_LOCK:
        plan = _PLAN_STORE.get(plan_id)
        if plan is None:
            raise PlanNotFoundError(f"Konuslanma plani bulunamadi: {plan_id}")
        if plan.status == "APPROVED":
            raise PlanAlreadyApprovedError(f"Konuslanma plani zaten onaylanmis: {plan_id}")

        now = datetime.now(timezone.utc)
        updated = plan.model_copy(
            update={
                "status": "APPROVED",
                "approved_by": actor_id,
                "approved_role": actor_role,
                "approved_at": now,
                "approval_note": note,
            }
        )
        _PLAN_STORE[plan_id] = updated

    return DispatchApproveResponse(
        plan_id=updated.plan_id,
        status=updated.status,
        approved_by=actor_id,
        approved_role=actor_role,
        approved_at=now,
        approval_note=note,
        assignments_count=len(updated.assignments),
    )


def get_dispatch_plan(plan_id: str) -> Optional[DispatchPlanResponse]:
    """Kayitli konuslanma planini dondurur."""
    with _PLAN_LOCK:
        return _PLAN_STORE.get(plan_id)


def clear_dispatch_plans() -> None:
    """Testler icin bellek ici plan deposunu temizler."""
    with _PLAN_LOCK:
        _PLAN_STORE.clear()
