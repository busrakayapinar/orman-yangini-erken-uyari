"""Mudahale ekibi konuslanma optimizasyonu ve operator onayi Pydantic v2 semalari."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

TeamType = Literal["arazoz", "ilk_mudahale", "hava_araci"]
PlanStatus = Literal["PENDING_APPROVAL", "APPROVED"]


class SectorCandidate(BaseModel):
    """Mudahale onceligi hesaplanacak yangin veya risk sektoru."""

    sector_id: str = Field(..., min_length=1, max_length=64, description="Sektor kimligi")
    name: Optional[str] = Field(default=None, max_length=128, description="Sektor adi")
    lat: float = Field(..., description="Sektor enlemi (WGS84, Turkiye sinirlari)")
    lon: float = Field(..., description="Sektor boylami (WGS84, Turkiye sinirlari)")
    risk_score: float = Field(..., ge=0.0, le=100.0, description="Bolge yangin risk skoru (0-100)")
    spread_rate_m_per_min: float = Field(
        ...,
        ge=0.0,
        le=500.0,
        description="Tahmini yangin yayilim hizi (m/dk)",
    )
    water_access_minutes: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=240.0,
        description="Su ve orman yolu erisim suresi (dk); verilmezse Altin Dakika servisiyle hesaplanir",
    )
    road_distance_km: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=200.0,
        description="En yakin orman yoluna mesafe (km)",
    )
    terrain_factor: float = Field(
        default=1.25,
        ge=1.0,
        le=3.0,
        description="Arazi engebe ve egim katsayisi",
    )


class AvailableTeam(BaseModel):
    """Konuslandirilabilecek mevcut mudahale ekibi."""

    team_id: str = Field(..., min_length=1, max_length=64, description="Ekip kimligi")
    name: Optional[str] = Field(default=None, max_length=128, description="Ekip veya arac adi")
    team_type: TeamType = Field(..., description="Ekip turu (arazoz, ilk_mudahale, hava_araci)")
    lat: float = Field(..., description="Ekibin mevcut enlemi (WGS84, Turkiye sinirlari)")
    lon: float = Field(..., description="Ekibin mevcut boylami (WGS84, Turkiye sinirlari)")
    speed_kmh: Optional[float] = Field(
        default=None,
        ge=5.0,
        le=400.0,
        description="Ortalama intikal hizi (km/sa); verilmezse ekip turune gore varsayilan atanir",
    )
    capacity_score: float = Field(
        default=1.0,
        ge=0.1,
        le=5.0,
        description="Ekip mudahale kapasite katsayisi",
    )


class DispatchOptimizeRequest(BaseModel):
    """Ekip konuslanma optimizasyonu istegi."""

    incident_id: Optional[str] = Field(
        default=None,
        max_length=64,
        description="Opsiyonel olay veya ihbar kimligi",
    )
    sectors: list[SectorCandidate] = Field(
        ...,
        min_length=1,
        description="Degerlendirilecek aday sektorler",
    )
    teams: list[AvailableTeam] = Field(
        ...,
        min_length=1,
        description="Atanabilecek mevcut ekipler",
    )


class SectorPriorityScore(BaseModel):
    """Sektor icin birlesik oncelik skoru ozeti."""

    sector_id: str
    name: Optional[str] = None
    priority_score: float = Field(..., ge=0.0, le=100.0)
    risk_score: float = Field(..., ge=0.0, le=100.0)
    spread_rate_m_per_min: float = Field(..., ge=0.0)
    water_access_minutes: float = Field(..., ge=0.0)
    is_within_golden_minute: bool


class TeamAssignment(BaseModel):
    """Optimize edilmis ekip-sektor atamasi."""

    team_id: str
    team_type: TeamType
    sector_id: str
    sector_priority_score: float = Field(..., ge=0.0, le=100.0)
    travel_distance_km: float = Field(..., ge=0.0)
    estimated_eta_minutes: float = Field(..., ge=0.0)
    assignment_score: float = Field(..., ge=0.0, le=100.0)
    rationale: str


class DispatchPlanResponse(BaseModel):
    """Uretilen konuslanma optimizasyon plani."""

    plan_id: str
    status: PlanStatus
    incident_id: Optional[str] = None
    created_at: datetime
    created_by: str
    sector_priorities: list[SectorPriorityScore]
    assignments: list[TeamAssignment]
    unassigned_team_ids: list[str]
    unassigned_sector_ids: list[str]
    approved_by: Optional[str] = None
    approved_role: Optional[str] = None
    approved_at: Optional[datetime] = None
    approval_note: Optional[str] = None


class DispatchApproveRequest(BaseModel):
    """Operator onay istegi."""

    note: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Opsiyonel operator onay notu",
    )


class DispatchApproveResponse(BaseModel):
    """Operator onay yaniti."""

    plan_id: str
    status: PlanStatus
    approved_by: str
    approved_role: str
    approved_at: datetime
    approval_note: Optional[str] = None
    assignments_count: int = Field(..., ge=0)
