import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, Camera, RefreshCw } from "lucide-react";
import { getFeatureCentroid } from "../components/DispatchPanel";
import { LayerControlBar } from "../components/LayerControlBar";
import { MapCanvas } from "../components/MapCanvas";
import { ReportModal } from "../components/ReportModal";
import { RiskSidePanel } from "../components/RiskSidePanel";
import { apiClient, ApiError, getAuthToken } from "../services/apiClient";
import type {
  AccessAnalysisResponse,
  AvailableTeam,
  DispatchPlanResponse,
  LayerVisibilityState,
  ReportResponse,
  RiskRegionFeature,
  SpreadPredictResponse,
  XAIExplainResponse,
} from "../types/api";

const DEFAULT_TEAMS: AvailableTeam[] = [
  {
    team_id: "ARZ-MUGLA-01",
    name: "Marmaris Arazöz 1",
    team_type: "arazoz",
    lat: 36.862,
    lon: 28.258,
    capacity_score: 1.4,
  },
  {
    team_id: "ILK-ANTALYA-02",
    name: "Manavgat İlk Müdahale",
    team_type: "ilk_mudahale",
    lat: 36.795,
    lon: 31.435,
    capacity_score: 1.2,
  },
  {
    team_id: "HAVA-IZMIR-01",
    name: "Yangın Söndürme Helikopteri",
    team_type: "hava_araci",
    lat: 38.312,
    lon: 27.155,
    capacity_score: 2.2,
  },
];

export function DashboardPage() {
  const [regions, setRegions] = useState<RiskRegionFeature[]>([]);
  const [selectedRegion, setSelectedRegion] = useState<RiskRegionFeature | null>(
    null
  );
  const [spread, setSpread] = useState<SpreadPredictResponse | null>(null);
  const [access, setAccess] = useState<AccessAnalysisResponse | null>(null);
  const [xai, setXai] = useState<XAIExplainResponse | null>(null);
  const [dispatchPlan, setDispatchPlan] = useState<DispatchPlanResponse | null>(
    null
  );
  const [reports, setReports] = useState<ReportResponse[]>([]);

  const [loadingMap, setLoadingMap] = useState(true);
  const [loadingDetails, setLoadingDetails] = useState(false);
  const [mapError, setMapError] = useState<string | null>(null);
  const [detailsError, setDetailsError] = useState<string | null>(null);
  const [reportModalOpen, setReportModalOpen] = useState(false);

  const [layers, setLayers] = useState<LayerVisibilityState>({
    riskZones: true,
    spreadVectors: true,
    waterAndRoads: true,
    teams: true,
    reports: true,
  });

  const handleToggleLayer = (key: keyof LayerVisibilityState) => {
    setLayers((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const loadRegionDetails = useCallback(async (region: RiskRegionFeature) => {
    setSelectedRegion(region);
    setDispatchPlan(null);
    setLoadingDetails(true);
    setDetailsError(null);

    const centroid = getFeatureCentroid(region);
    const p = region.properties;

    try {
      const [spreadRes, accessRes, xaiRes] = await Promise.all([
        apiClient.predictSpread({
          region_id: p.region_id,
          lat: centroid.lat,
          lon: centroid.lon,
          wind_azimuth_deg: 215,
          wind_speed_kmh: p.wind_speed_kmh,
          slope_percent: 18,
          fuel_dryness_factor: p.ndvi_dryness,
          horizon_minutes: 60,
        }),
        apiClient.analyzeAccess({
          region_id: p.region_id,
          lat: centroid.lat,
          lon: centroid.lon,
          terrain_factor: 1.25,
          average_speed_kmh: 35,
          golden_minute_threshold_min: 15,
        }),
        apiClient.explainXai({
          region_id: p.region_id,
          lat: centroid.lat,
          lon: centroid.lon,
          temperature_c: p.temperature_c,
          relative_humidity: p.relative_humidity,
          wind_speed_kmh: p.wind_speed_kmh,
          ndvi_dryness: p.ndvi_dryness,
          thermal_anomaly: p.thermal_anomaly,
          slope_deg: 12,
        }),
      ]);

      setSpread(spreadRes);
      setAccess(accessRes);
      setXai(xaiRes);
    } catch (err) {
      if (err instanceof ApiError) {
        setDetailsError(err.detail);
      } else {
        setDetailsError("Bölge analiz verileri yüklenemedi.");
      }
    } finally {
      setLoadingDetails(false);
    }
  }, []);

  const loadDashboardData = useCallback(async () => {
    setLoadingMap(true);
    setMapError(null);

    try {
      const geo = await apiClient.getRiskRegions();
      setRegions(geo.features);
      if (geo.features.length > 0) {
        const sorted = [...geo.features].sort(
          (a, b) => b.properties.risk_score - a.properties.risk_score
        );
        void loadRegionDetails(sorted[0]);
      }
    } catch (err) {
      if (err instanceof ApiError) {
        setMapError(err.detail);
      } else {
        setMapError(
          "Backend API bağlantısı kurulamadı. Sunucunun çalıştığından emin olun."
        );
      }
    } finally {
      setLoadingMap(false);
    }

    if (getAuthToken()) {
      try {
        const reportList = await apiClient.listReports();
        setReports(reportList);
      } catch {
        // Reports endpoint requires valid JWT; ignore if expired or missing
      }
    }
  }, [loadRegionDetails]);

  useEffect(() => {
    void loadDashboardData();
  }, [loadDashboardData]);

  return (
    <div className="flex flex-col gap-3 p-3 lg:p-4 lg:h-[calc(100vh-56px)] max-w-full overflow-x-hidden">
      {/* Top Toolbar */}
      <div className="flex flex-col gap-2 lg:flex-row lg:items-center lg:justify-between">
        <LayerControlBar
          layers={layers}
          onToggleLayer={handleToggleLayer}
          counts={{
            regions: regions.length,
            reports: reports.length,
            teams: DEFAULT_TEAMS.length,
          }}
        />

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => void loadDashboardData()}
            disabled={loadingMap}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800/90 hover:bg-slate-700 px-3 py-2 text-xs font-medium text-slate-200 min-h-[36px]"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loadingMap ? "animate-spin" : ""}`} />
            Yenile
          </button>
          <button
            type="button"
            onClick={() => setReportModalOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-amber-600 hover:bg-amber-500 px-3 py-2 text-xs font-semibold text-white min-h-[36px]"
          >
            <Camera className="h-3.5 w-3.5" />
            Hızlı İhbar
          </button>
        </div>
      </div>

      {mapError && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-500/40 bg-rose-950/40 px-4 py-3 text-xs text-rose-200">
          <AlertTriangle className="h-4 w-4 text-rose-400 shrink-0" />
          <span>{mapError}</span>
        </div>
      )}

      {/* Main Split View: Map + Detail Drawer */}
      <div className="grid grid-cols-1 lg:grid-cols-[1fr_400px] gap-3 flex-1 min-h-0">
        <div className="relative h-[380px] sm:h-[460px] lg:h-full min-h-0">
          <MapCanvas
            regions={regions}
            selectedRegionId={selectedRegion?.properties.region_id ?? null}
            onSelectRegion={(r) => void loadRegionDetails(r)}
            spread={spread}
            access={access}
            teams={DEFAULT_TEAMS}
            reports={reports}
            layers={layers}
          />
        </div>

        <div className="min-h-0 lg:h-full">
          <RiskSidePanel
            region={selectedRegion}
            spread={spread}
            access={access}
            xai={xai}
            loadingDetails={loadingDetails}
            detailsError={detailsError}
            teams={DEFAULT_TEAMS}
            dispatchPlan={dispatchPlan}
            onDispatchPlanUpdated={setDispatchPlan}
            onClose={() => setSelectedRegion(null)}
          />
        </div>
      </div>

      <ReportModal
        open={reportModalOpen}
        onClose={() => setReportModalOpen(false)}
        onSubmitted={(newReport) => {
          setReports((prev) => [newReport, ...prev]);
        }}
      />
    </div>
  );
}
