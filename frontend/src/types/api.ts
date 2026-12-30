export type RiskLevel = "LOW" | "MODERATE" | "HIGH" | "CRITICAL";

export type TeamType = "arazoz" | "ilk_mudahale" | "hava_araci";

export type PlanStatus = "PENDING_APPROVAL" | "APPROVED";

export type ReportVerificationStatus =
  | "VERIFIED_SMOKE"
  | "NEEDS_OPERATOR_REVIEW"
  | "LOW_CONFIDENCE_FILTERED";

export interface GeoJSONGeometry {
  type: "Polygon" | "MultiPolygon" | "Point" | "LineString";
  coordinates: unknown;
}

export interface RegionRiskProperties {
  region_id: string;
  name: string;
  province: string;
  temperature_c: number;
  relative_humidity: number;
  wind_speed_kmh: number;
  ndvi_dryness: number;
  thermal_anomaly: number;
  risk_score: number;
  risk_level: RiskLevel;
}

export interface RiskRegionFeature {
  type: "Feature";
  geometry: GeoJSONGeometry;
  properties: RegionRiskProperties;
}

export interface RiskRegionsFeatureCollection {
  type: "FeatureCollection";
  features: RiskRegionFeature[];
  cached: boolean;
  generated_at: string;
}

export interface RiskEvaluationRequest {
  region_id?: string;
  lat?: number;
  lon?: number;
  temperature_c: number;
  relative_humidity: number;
  wind_speed_kmh: number;
  ndvi_dryness: number;
  thermal_anomaly?: number;
}

export interface RiskComponentBreakdown {
  temperature_factor: number;
  humidity_factor: number;
  wind_factor: number;
  ndvi_dryness_factor: number;
  thermal_anomaly_factor: number;
}

export interface RiskEvaluationResponse {
  region_id?: string | null;
  risk_score: number;
  risk_level: RiskLevel;
  components: RiskComponentBreakdown;
  cached: boolean;
  evaluated_at: string;
}

export interface CoordinatePoint {
  lat: number;
  lon: number;
}

export interface SpreadPredictRequest {
  region_id?: string;
  lat: number;
  lon: number;
  wind_azimuth_deg: number;
  wind_speed_kmh: number;
  slope_percent?: number;
  upslope_azimuth_deg?: number;
  aspect_deg?: number;
  fuel_dryness_factor?: number;
  horizon_minutes?: number;
}

export interface SpreadVectorProperties {
  region_id?: string | null;
  bearing_deg: number;
  spread_rate_m_per_min: number;
  spread_rate_kmh: number;
  projected_distance_m: number;
  horizon_minutes: number;
  wind_azimuth_deg: number;
  wind_speed_kmh: number;
  slope_percent: number;
  upslope_azimuth_deg: number;
}

export interface SpreadGeoJSONFeature {
  type: "Feature";
  geometry: {
    type: "LineString";
    coordinates: [number, number][];
  };
  properties: SpreadVectorProperties;
}

export interface SpreadComponentBreakdown {
  base_rate_m_per_min: number;
  wind_contribution_m_per_min: number;
  slope_contribution_m_per_min: number;
  wind_slope_alignment: number;
}

export interface SpreadPredictResponse {
  region_id?: string | null;
  bearing_deg: number;
  spread_rate_m_per_min: number;
  spread_rate_kmh: number;
  projected_distance_m: number;
  horizon_minutes: number;
  start_point: CoordinatePoint;
  end_point: CoordinatePoint;
  vector_geojson: SpreadGeoJSONFeature;
  components: SpreadComponentBreakdown;
  evaluated_at: string;
}

export interface AccessAnalysisRequest {
  region_id?: string;
  lat: number;
  lon: number;
  terrain_factor?: number;
  average_speed_kmh?: number;
  golden_minute_threshold_min?: number;
}

export interface WaterSourceInfo {
  id: string;
  name: string;
  water_type: string;
  distance_km: number;
  lat: number;
  lon: number;
  capacity_m3?: number | null;
}

export interface ForestRoadInfo {
  id: string;
  name: string;
  road_class?: string | null;
  distance_km: number;
  nearest_lat: number;
  nearest_lon: number;
}

export interface AccessAnalysisResponse {
  region_id?: string | null;
  fire_lat: number;
  fire_lon: number;
  nearest_water_source: WaterSourceInfo;
  nearest_forest_road: ForestRoadInfo;
  effective_distance_km: number;
  estimated_arrival_minutes: number;
  golden_minute_threshold_min: number;
  is_within_golden_minute: boolean;
  terrain_factor: number;
  average_speed_kmh: number;
  evaluated_at: string;
}

export interface XAIExplainRequest {
  region_id?: string;
  lat?: number;
  lon?: number;
  temperature_c: number;
  relative_humidity: number;
  wind_speed_kmh: number;
  ndvi_dryness: number;
  thermal_anomaly?: number;
  slope_deg?: number;
}

export interface FeatureContribution {
  feature_key: string;
  feature_label_tr: string;
  value: number;
  unit: string;
  baseline_value: number;
  shap_value: number;
  direction: "positive" | "negative" | "neutral";
  share_percent: number;
}

export interface XAIExplainResponse {
  region_id?: string | null;
  base_score: number;
  risk_score: number;
  risk_level: RiskLevel;
  total_contribution: number;
  contributions: FeatureContribution[];
  top_drivers: string[];
  summary_tr: string;
  model_mode: string;
  explained_at: string;
}

export interface SectorCandidate {
  sector_id: string;
  name?: string;
  lat: number;
  lon: number;
  risk_score: number;
  spread_rate_m_per_min: number;
  water_access_minutes?: number;
  road_distance_km?: number;
  terrain_factor?: number;
}

export interface AvailableTeam {
  team_id: string;
  name?: string;
  team_type: TeamType;
  lat: number;
  lon: number;
  speed_kmh?: number;
  capacity_score?: number;
}

export interface DispatchOptimizeRequest {
  incident_id?: string;
  sectors: SectorCandidate[];
  teams: AvailableTeam[];
}

export interface SectorPriorityScore {
  sector_id: string;
  name?: string | null;
  priority_score: number;
  risk_score: number;
  spread_rate_m_per_min: number;
  water_access_minutes: number;
  is_within_golden_minute: boolean;
}

export interface TeamAssignment {
  team_id: string;
  team_type: TeamType;
  sector_id: string;
  sector_priority_score: number;
  travel_distance_km: number;
  estimated_eta_minutes: number;
  assignment_score: number;
  rationale: string;
}

export interface DispatchPlanResponse {
  plan_id: string;
  status: PlanStatus;
  incident_id?: string | null;
  created_at: string;
  created_by: string;
  sector_priorities: SectorPriorityScore[];
  assignments: TeamAssignment[];
  unassigned_team_ids: string[];
  unassigned_sector_ids: string[];
  approved_by?: string | null;
  approved_role?: string | null;
  approved_at?: string | null;
  approval_note?: string | null;
}

export interface DispatchApproveResponse {
  plan_id: string;
  status: PlanStatus;
  approved_by: string;
  approved_role: string;
  approved_at: string;
  approval_note?: string | null;
  assignments_count: number;
}

export interface VisionSignals {
  smoke_ratio: number;
  flame_ratio: number;
  haze_contrast_score: number;
  edge_softness_score: number;
}

export interface VisionPrediction {
  confidence_score: number;
  status: ReportVerificationStatus;
  detected_class: string;
  model_mode: string;
  inference_ms: number;
  signals: VisionSignals;
}

export interface ImageSanitizationInfo {
  mime_type: string;
  original_size_bytes: number;
  sanitized_size_bytes: number;
  width: number;
  height: number;
  exif_stripped: boolean;
  sha256: string;
}

export interface ReportResponse {
  report_id: string;
  reporter_id: string;
  reporter_role: string;
  organization?: string | null;
  tc_masked?: string | null;
  lat: number;
  lon: number;
  description?: string | null;
  image: ImageSanitizationInfo;
  verification: VisionPrediction;
  overridden_by?: string | null;
  override_note?: string | null;
  created_at: string;
}

export interface ReportOverrideRequest {
  status: ReportVerificationStatus;
  note?: string;
}

export interface LayerVisibilityState {
  riskZones: boolean;
  spreadVectors: boolean;
  waterAndRoads: boolean;
  teams: boolean;
  reports: boolean;
}
