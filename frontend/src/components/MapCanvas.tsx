import { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import type {
  AccessAnalysisResponse,
  AvailableTeam,
  LayerVisibilityState,
  ReportResponse,
  RiskLevel,
  RiskRegionFeature,
  SpreadPredictResponse,
} from "../types/api";

interface MapCanvasProps {
  regions: RiskRegionFeature[];
  selectedRegionId: string | null;
  onSelectRegion: (region: RiskRegionFeature) => void;
  spread: SpreadPredictResponse | null;
  access: AccessAnalysisResponse | null;
  teams: AvailableTeam[];
  reports: ReportResponse[];
  layers: LayerVisibilityState;
}

const RISK_COLOR: Record<RiskLevel, string> = {
  LOW: "#22c55e",
  MODERATE: "#eab308",
  HIGH: "#f97316",
  CRITICAL: "#ef4444",
};

export function MapCanvas({
  regions,
  selectedRegionId,
  onSelectRegion,
  spread,
  access,
  teams,
  reports,
  layers,
}: MapCanvasProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const layerGroupsRef = useRef<{
    riskZones: L.LayerGroup;
    spreadVectors: L.LayerGroup;
    waterAndRoads: L.LayerGroup;
    teams: L.LayerGroup;
    reports: L.LayerGroup;
  } | null>(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      center: [37.4, 29.1],
      zoom: 7,
      zoomControl: true,
    });

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 18,
    }).addTo(map);

    layerGroupsRef.current = {
      riskZones: L.layerGroup().addTo(map),
      spreadVectors: L.layerGroup().addTo(map),
      waterAndRoads: L.layerGroup().addTo(map),
      teams: L.layerGroup().addTo(map),
      reports: L.layerGroup().addTo(map),
    };

    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
      layerGroupsRef.current = null;
    };
  }, []);

  // Risk Zones GeoJSON layer
  useEffect(() => {
    const groups = layerGroupsRef.current;
    const map = mapRef.current;
    if (!groups || !map) return;

    groups.riskZones.clearLayers();
    if (!layers.riskZones || regions.length === 0) return;

    const geoJsonLayer = L.geoJSON(
      {
        type: "FeatureCollection",
        features: regions,
      } as GeoJSON.FeatureCollection,
      {
        style: (feature) => {
          const props = feature?.properties as RiskRegionFeature["properties"] | undefined;
          const level = props?.risk_level ?? "MODERATE";
          const isSelected = props?.region_id === selectedRegionId;
          const color = RISK_COLOR[level];
          return {
            color: isSelected ? "#ffffff" : color,
            weight: isSelected ? 3 : 1.5,
            fillColor: color,
            fillOpacity: isSelected ? 0.5 : 0.32,
          };
        },
        onEachFeature: (feature, layer) => {
          const regionFeature = feature as unknown as RiskRegionFeature;
          const p = regionFeature.properties;
          layer.bindTooltip(
            `<div class="text-xs"><strong>${p.name}</strong><br/>Skor: ${p.risk_score.toFixed(1)} (${p.risk_level})</div>`,
            { sticky: true }
          );
          layer.on("click", () => {
            onSelectRegion(regionFeature);
          });
        },
      }
    );

    geoJsonLayer.addTo(groups.riskZones);
  }, [regions, selectedRegionId, layers.riskZones, onSelectRegion]);

  // Spread Vector layer
  useEffect(() => {
    const groups = layerGroupsRef.current;
    if (!groups) return;

    groups.spreadVectors.clearLayers();
    if (!layers.spreadVectors || !spread) return;

    const start: L.LatLngExpression = [spread.start_point.lat, spread.start_point.lon];
    const end: L.LatLngExpression = [spread.end_point.lat, spread.end_point.lon];

    L.polyline([start, end], {
      color: "#f59e0b",
      weight: 4,
      opacity: 0.95,
    })
      .bindPopup(
        `<div class="text-xs"><strong>Yayılım Vektörü</strong><br/>Yön: ${spread.bearing_deg.toFixed(0)}°<br/>Hız: ${spread.spread_rate_m_per_min.toFixed(1)} m/dk</div>`
      )
      .addTo(groups.spreadVectors);

    const arrowIcon = L.divIcon({
      className: "spread-arrow-icon",
      html: `<div style="transform: rotate(${spread.bearing_deg}deg); color: #fbbf24; font-size: 20px; font-weight: bold; line-height: 1;">▲</div>`,
      iconSize: [20, 20],
      iconAnchor: [10, 10],
    });

    L.marker(end, { icon: arrowIcon }).addTo(groups.spreadVectors);
  }, [spread, layers.spreadVectors]);

  // Water Sources & Forest Roads layer
  useEffect(() => {
    const groups = layerGroupsRef.current;
    if (!groups) return;

    groups.waterAndRoads.clearLayers();
    if (!layers.waterAndRoads || !access) return;

    const firePt: L.LatLngExpression = [access.fire_lat, access.fire_lon];
    const waterPt: L.LatLngExpression = [
      access.nearest_water_source.lat,
      access.nearest_water_source.lon,
    ];
    const roadPt: L.LatLngExpression = [
      access.nearest_forest_road.nearest_lat,
      access.nearest_forest_road.nearest_lon,
    ];

    L.polyline([firePt, waterPt], {
      color: "#38bdf8",
      weight: 2,
      dashArray: "6, 6",
    }).addTo(groups.waterAndRoads);

    L.circleMarker(waterPt, {
      radius: 8,
      color: "#0284c7",
      fillColor: "#38bdf8",
      fillOpacity: 0.9,
      weight: 2,
    })
      .bindPopup(
        `<div class="text-xs"><strong>${access.nearest_water_source.name}</strong><br/>Tip: ${access.nearest_water_source.water_type}<br/>Mesafe: ${access.nearest_water_source.distance_km.toFixed(2)} km</div>`
      )
      .addTo(groups.waterAndRoads);

    L.polyline([firePt, roadPt], {
      color: "#34d399",
      weight: 2,
      dashArray: "4, 4",
    }).addTo(groups.waterAndRoads);

    L.circleMarker(roadPt, {
      radius: 7,
      color: "#059669",
      fillColor: "#34d399",
      fillOpacity: 0.9,
      weight: 2,
    })
      .bindPopup(
        `<div class="text-xs"><strong>${access.nearest_forest_road.name}</strong><br/>Mesafe: ${access.nearest_forest_road.distance_km.toFixed(2)} km</div>`
      )
      .addTo(groups.waterAndRoads);
  }, [access, layers.waterAndRoads]);

  // Teams layer
  useEffect(() => {
    const groups = layerGroupsRef.current;
    if (!groups) return;

    groups.teams.clearLayers();
    if (!layers.teams) return;

    for (const team of teams) {
      L.circleMarker([team.lat, team.lon], {
        radius: 7,
        color: "#065f46",
        fillColor: "#10b981",
        fillOpacity: 0.95,
        weight: 2,
      })
        .bindPopup(
          `<div class="text-xs"><strong>${team.name ?? team.team_id}</strong><br/>Tür: ${team.team_type}</div>`
        )
        .addTo(groups.teams);
    }
  }, [teams, layers.teams]);

  // Verified Reports layer
  useEffect(() => {
    const groups = layerGroupsRef.current;
    if (!groups) return;

    groups.reports.clearLayers();
    if (!layers.reports) return;

    for (const report of reports) {
      const color =
        report.verification.status === "VERIFIED_SMOKE"
          ? "#a855f7"
          : report.verification.status === "NEEDS_OPERATOR_REVIEW"
            ? "#f59e0b"
            : "#64748b";

      L.circleMarker([report.lat, report.lon], {
        radius: 8,
        color: "#ffffff",
        fillColor: color,
        fillOpacity: 0.9,
        weight: 2,
      })
        .bindPopup(
          `<div class="text-xs"><strong>İhbar #${report.report_id.slice(0, 8)}</strong><br/>Durum: ${report.verification.status}<br/>Güven: ${(report.verification.confidence_score * 100).toFixed(0)}%</div>`
        )
        .addTo(groups.reports);
    }
  }, [reports, layers.reports]);

  return (
    <div
      ref={containerRef}
      className="h-full w-full min-h-[340px] rounded-2xl border border-slate-800 overflow-hidden z-0"
      aria-label="Orman Yangını Risk ve Komuta Haritası"
    />
  );
}
