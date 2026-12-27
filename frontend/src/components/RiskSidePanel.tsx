import {
  Compass,
  Droplets,
  Flame,
  MapPin,
  Route,
  Thermometer,
  Wind,
  X,
} from "lucide-react";
import type {
  AccessAnalysisResponse,
  AvailableTeam,
  DispatchPlanResponse,
  RiskLevel,
  RiskRegionFeature,
  SpreadPredictResponse,
  XAIExplainResponse,
} from "../types/api";
import { DispatchPanel } from "./DispatchPanel";
import { XaiBreakdownCard } from "./XaiBreakdownCard";

interface RiskSidePanelProps {
  region: RiskRegionFeature | null;
  spread: SpreadPredictResponse | null;
  access: AccessAnalysisResponse | null;
  xai: XAIExplainResponse | null;
  loadingDetails: boolean;
  detailsError?: string | null;
  teams: AvailableTeam[];
  dispatchPlan: DispatchPlanResponse | null;
  onDispatchPlanUpdated: (plan: DispatchPlanResponse) => void;
  onClose?: () => void;
}

const RISK_BADGE: Record<RiskLevel, string> = {
  LOW: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
  MODERATE: "bg-yellow-500/20 text-yellow-200 border-yellow-500/40",
  HIGH: "bg-orange-500/20 text-orange-200 border-orange-500/40",
  CRITICAL: "bg-red-500/20 text-red-200 border-red-500/50",
};

const RISK_LABEL: Record<RiskLevel, string> = {
  LOW: "DÜŞÜK",
  MODERATE: "ORTA",
  HIGH: "YÜKSEK",
  CRITICAL: "KRİTİK",
};

export function RiskSidePanel({
  region,
  spread,
  access,
  xai,
  loadingDetails,
  detailsError,
  teams,
  dispatchPlan,
  onDispatchPlanUpdated,
  onClose,
}: RiskSidePanelProps) {
  if (!region) {
    return (
      <aside className="flex h-full flex-col items-center justify-center rounded-2xl border border-slate-800 bg-slate-900/70 p-6 text-center">
        <MapPin className="h-10 w-10 text-slate-600 mb-3" />
        <h2 className="text-sm font-semibold text-slate-200">
          Orman Bölgesi Seçilmedi
        </h2>
        <p className="mt-1.5 text-xs text-slate-400 max-w-xs leading-relaxed">
          Haritadaki bir risk poligonuna tıklayarak yangın risk skoru, XAI gerekçe
          çubukları, Altın Dakika su/yol erişimi ve ekip konuşlanma önerisini
          görüntüleyin.
        </p>
      </aside>
    );
  }

  const p = region.properties;

  return (
    <aside
      className="flex flex-col gap-3 rounded-2xl border border-slate-800 bg-slate-900/90 p-4 overflow-y-auto max-h-full"
      aria-label="Seçili Bölge Detay Çekmecesi"
    >
      {/* Header */}
      <div className="flex items-start justify-between gap-2 border-b border-slate-800 pb-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-[11px] font-mono text-slate-400">
              {p.region_id}
            </span>
            <span
              className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold ${RISK_BADGE[p.risk_level]}`}
            >
              {RISK_LABEL[p.risk_level]}
            </span>
          </div>
          <h2 className="mt-1 text-base font-bold text-slate-100 truncate">
            {p.name}
          </h2>
          <p className="text-xs text-slate-400">{p.province}</p>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <div className="text-right">
            <div className="text-[10px] uppercase tracking-wider text-slate-400">
              Risk Skoru
            </div>
            <div className="text-xl font-extrabold text-slate-100 tabular-nums">
              {p.risk_score.toFixed(1)}
              <span className="text-xs font-normal text-slate-500">/100</span>
            </div>
          </div>
          {onClose && (
            <button
              type="button"
              onClick={onClose}
              aria-label="Detay panelini kapat"
              className="rounded-lg border border-slate-700 bg-slate-800 p-1.5 text-slate-300 hover:text-white lg:hidden"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>

      {/* Weather & Fuel Metrics */}
      <div className="grid grid-cols-2 gap-2">
        <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-2.5">
          <div className="flex items-center gap-1.5 text-[11px] text-slate-400">
            <Thermometer className="h-3.5 w-3.5 text-amber-400" />
            Sıcaklık / Nem
          </div>
          <div className="mt-1 text-xs font-semibold text-slate-100">
            {p.temperature_c.toFixed(1)} °C • %{p.relative_humidity.toFixed(0)}
          </div>
        </div>
        <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-2.5">
          <div className="flex items-center gap-1.5 text-[11px] text-slate-400">
            <Wind className="h-3.5 w-3.5 text-sky-400" />
            Rüzgar / Kuruluk
          </div>
          <div className="mt-1 text-xs font-semibold text-slate-100">
            {p.wind_speed_kmh.toFixed(1)} km/sa • NDVI {p.ndvi_dryness.toFixed(2)}
          </div>
        </div>
      </div>

      {/* Spread Vector Summary */}
      {spread && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-950/20 p-3 space-y-1.5">
          <div className="flex items-center justify-between">
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-amber-200">
              <Compass className="h-3.5 w-3.5" />
              Yayılım Vektörü ({spread.horizon_minutes} dk)
            </span>
            <span className="text-xs font-mono font-bold text-amber-300">
              {spread.bearing_deg.toFixed(0)}° • {spread.spread_rate_m_per_min.toFixed(1)} m/dk
            </span>
          </div>
          <p className="text-[11px] text-amber-100/80">
            Tahmini ilerleme: {spread.projected_distance_m.toFixed(0)} m (
            {spread.spread_rate_kmh.toFixed(2)} km/sa)
          </p>
        </div>
      )}

      {/* Golden Minute Access Analysis */}
      {access && (
        <section
          className="rounded-xl border border-slate-800 bg-slate-900/80 p-3.5 space-y-2.5"
          aria-label="Altın Dakika Su ve Yol Erişimi"
        >
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-100">
              <Flame className="h-3.5 w-3.5 text-orange-400" />
              Altın Dakika Erişimi
            </span>
            <span
              className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                access.is_within_golden_minute
                  ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
                  : "bg-rose-500/20 text-rose-300 border border-rose-500/40"
              }`}
            >
              {access.estimated_arrival_minutes.toFixed(1)} dk (
              {access.is_within_golden_minute ? "Hedef İçi ≤15 dk" : "Hedef Dışı"})
            </span>
          </div>

          <div className="grid grid-cols-1 gap-2 text-xs">
            <div className="flex items-start gap-2 rounded-lg border border-slate-800 bg-slate-950/60 p-2">
              <Droplets className="h-4 w-4 text-sky-400 shrink-0 mt-0.5" />
              <div className="min-w-0">
                <div className="font-medium text-slate-200 truncate">
                  {access.nearest_water_source.name}
                </div>
                <div className="text-[11px] text-slate-400">
                  {access.nearest_water_source.water_type} •{" "}
                  {access.nearest_water_source.distance_km.toFixed(2)} km
                  {access.nearest_water_source.capacity_m3
                    ? ` • ${access.nearest_water_source.capacity_m3} m³`
                    : ""}
                </div>
              </div>
            </div>

            <div className="flex items-start gap-2 rounded-lg border border-slate-800 bg-slate-950/60 p-2">
              <Route className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
              <div className="min-w-0">
                <div className="font-medium text-slate-200 truncate">
                  {access.nearest_forest_road.name}
                </div>
                <div className="text-[11px] text-slate-400">
                  Sınıf: {access.nearest_forest_road.road_class ?? "Belirtilmemiş"} •{" "}
                  {access.nearest_forest_road.distance_km.toFixed(2)} km
                </div>
              </div>
            </div>
          </div>
        </section>
      )}

      {/* XAI Breakdown */}
      <XaiBreakdownCard
        xai={xai}
        loading={loadingDetails}
        error={detailsError}
      />

      {/* Team Dispatch */}
      <DispatchPanel
        region={region}
        spread={spread}
        access={access}
        teams={teams}
        plan={dispatchPlan}
        onPlanUpdated={onDispatchPlanUpdated}
      />
    </aside>
  );
}
