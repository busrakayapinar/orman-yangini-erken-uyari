import { useState } from "react";
import { CheckCircle2, Clock, Send, ShieldCheck, Truck } from "lucide-react";
import type {
  AccessAnalysisResponse,
  AvailableTeam,
  DispatchPlanResponse,
  RiskRegionFeature,
  SpreadPredictResponse,
} from "../types/api";
import { apiClient, ApiError } from "../services/apiClient";

interface DispatchPanelProps {
  region: RiskRegionFeature;
  spread: SpreadPredictResponse | null;
  access: AccessAnalysisResponse | null;
  teams: AvailableTeam[];
  plan: DispatchPlanResponse | null;
  onPlanUpdated: (plan: DispatchPlanResponse) => void;
}

const TEAM_TYPE_LABEL: Record<string, string> = {
  arazoz: "Arazöz",
  ilk_mudahale: "İlk Müdahale",
  hava_araci: "Hava Aracı",
};

export function DispatchPanel({
  region,
  spread,
  access,
  teams,
  plan,
  onPlanUpdated,
}: DispatchPanelProps) {
  const [loadingOptimize, setLoadingOptimize] = useState(false);
  const [loadingApprove, setLoadingApprove] = useState(false);
  const [approvalNote, setApprovalNote] = useState("");
  const [error, setError] = useState<string | null>(null);

  const centroid = getFeatureCentroid(region);

  const handleOptimize = async () => {
    setError(null);
    setLoadingOptimize(true);
    try {
      const response = await apiClient.optimizeDispatch({
        incident_id: `INC-${region.properties.region_id}`,
        sectors: [
          {
            sector_id: region.properties.region_id,
            name: region.properties.name,
            lat: centroid.lat,
            lon: centroid.lon,
            risk_score: region.properties.risk_score,
            spread_rate_m_per_min: spread?.spread_rate_m_per_min ?? 12.5,
            water_access_minutes: access?.estimated_arrival_minutes,
            road_distance_km: access?.nearest_forest_road.distance_km,
            terrain_factor: access?.terrain_factor ?? 1.25,
          },
        ],
        teams,
      });
      onPlanUpdated(response);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.detail);
      } else {
        setError("Ekip optimizasyonu sırasında beklenmeyen bir hata oluştu.");
      }
    } finally {
      setLoadingOptimize(false);
    }
  };

  const handleApprove = async () => {
    if (!plan) return;
    setError(null);
    setLoadingApprove(true);
    try {
      const approved = await apiClient.approveDispatch(
        plan.plan_id,
        approvalNote.trim() || undefined
      );
      onPlanUpdated({
        ...plan,
        status: approved.status,
        approved_by: approved.approved_by,
        approved_role: approved.approved_role,
        approved_at: approved.approved_at,
        approval_note: approved.approval_note ?? null,
      });
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.detail);
      } else {
        setError("Plan onaylanırken hata oluştu.");
      }
    } finally {
      setLoadingApprove(false);
    }
  };

  return (
    <section
      className="rounded-xl border border-slate-800 bg-slate-900/80 p-4 space-y-3"
      aria-label="Ekip Konuşlanma Onayı"
    >
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Truck className="h-4 w-4 text-sky-400 shrink-0" />
          <h3 className="text-sm font-semibold text-slate-100">
            Ekip Konuşlanma Optimizasyonu
          </h3>
        </div>
        {plan && (
          <span
            className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
              plan.status === "APPROVED"
                ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
                : "bg-amber-500/20 text-amber-300 border border-amber-500/40"
            }`}
          >
            {plan.status === "APPROVED" ? "ONAYLANDI" : "ONAY BEKLİYOR"}
          </span>
        )}
      </div>

      <button
        type="button"
        onClick={handleOptimize}
        disabled={loadingOptimize}
        className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-60 px-3 py-2.5 text-xs font-semibold text-white transition-colors min-h-[42px]"
      >
        <Send className="h-3.5 w-3.5" />
        {loadingOptimize ? "Konuşlanma Hesaplanıyor..." : "Ekip Önerisi Oluştur"}
      </button>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-950/40 p-2.5 text-xs text-rose-200">
          {error}
        </div>
      )}

      {plan && (
        <div className="space-y-3 pt-1">
          {plan.assignments.length === 0 ? (
            <p className="text-xs text-slate-400">
              Bu sektör için uygun ekip ataması bulunamadı.
            </p>
          ) : (
            <div className="space-y-2">
              {plan.assignments.map((assignment) => (
                <div
                  key={`${assignment.team_id}-${assignment.sector_id}`}
                  className="rounded-lg border border-slate-800 bg-slate-950/70 p-2.5 space-y-1.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-slate-100">
                      {assignment.team_id} •{" "}
                      <span className="text-sky-300">
                        {TEAM_TYPE_LABEL[assignment.team_type] ?? assignment.team_type}
                      </span>
                    </span>
                    <span className="inline-flex items-center gap-1 rounded bg-slate-800 px-1.5 py-0.5 text-[11px] font-medium text-emerald-300">
                      <Clock className="h-3 w-3" />
                      {assignment.estimated_eta_minutes.toFixed(1)} dk
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-400 leading-relaxed">
                    {assignment.rationale}
                  </p>
                  <div className="flex items-center justify-between text-[11px] text-slate-500">
                    <span>Mesafe: {assignment.travel_distance_km.toFixed(1)} km</span>
                    <span>Skor: {assignment.assignment_score.toFixed(1)}/100</span>
                  </div>
                </div>
              ))}
            </div>
          )}

          {plan.status === "PENDING_APPROVAL" ? (
            <div className="space-y-2 border-t border-slate-800 pt-2.5">
              <label className="block text-[11px] font-medium text-slate-300">
                Operatör Onay Notu (Opsiyonel)
              </label>
              <input
                type="text"
                value={approvalNote}
                onChange={(e) => setApprovalNote(e.target.value)}
                placeholder="Örn: 1. aşama sevk onaylandı"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100 placeholder:text-slate-500 focus:border-emerald-500 focus:outline-none"
              />
              <button
                type="button"
                onClick={handleApprove}
                disabled={loadingApprove}
                className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-60 px-3 py-2.5 text-xs font-semibold text-white transition-colors min-h-[42px]"
              >
                <ShieldCheck className="h-4 w-4" />
                {loadingApprove ? "Onaylanıyor..." : "Planı OGM Operatörü Olarak Onayla"}
              </button>
            </div>
          ) : (
            <div className="flex items-start gap-2 rounded-lg border border-emerald-500/30 bg-emerald-950/30 p-2.5 text-xs text-emerald-200">
              <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold">
                  Onaylayan: {plan.approved_by} ({plan.approved_role})
                </p>
                {plan.approval_note && (
                  <p className="text-[11px] text-emerald-300/80 mt-0.5">
                    Not: {plan.approval_note}
                  </p>
                )}
              </div>
            </div>
          )}
        </div>
      )}
    </section>
  );
}

export function getFeatureCentroid(feature: RiskRegionFeature): {
  lat: number;
  lon: number;
} {
  const coords = feature.geometry.coordinates;
  if (feature.geometry.type === "Point" && Array.isArray(coords) && coords.length >= 2) {
    return { lon: Number(coords[0]), lat: Number(coords[1]) };
  }

  const ring =
    feature.geometry.type === "Polygon" && Array.isArray(coords)
      ? (coords[0] as number[][])
      : feature.geometry.type === "MultiPolygon" && Array.isArray(coords)
        ? ((coords[0] as number[][][])[0] as number[][])
        : [];

  if (!ring || ring.length === 0) {
    return { lat: 36.85, lon: 28.27 };
  }

  let sumLon = 0;
  let sumLat = 0;
  for (const pt of ring) {
    sumLon += Number(pt[0]);
    sumLat += Number(pt[1]);
  }
  return {
    lat: Number((sumLat / ring.length).toFixed(5)),
    lon: Number((sumLon / ring.length).toFixed(5)),
  };
}
