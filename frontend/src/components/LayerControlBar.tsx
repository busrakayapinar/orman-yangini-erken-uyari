import { Droplets, Flame, Navigation, ShieldAlert, Truck } from "lucide-react";
import type { LayerVisibilityState } from "../types/api";

interface LayerControlBarProps {
  layers: LayerVisibilityState;
  onToggleLayer: (key: keyof LayerVisibilityState) => void;
  counts?: {
    regions: number;
    reports: number;
    teams: number;
  };
}

interface LayerItem {
  key: keyof LayerVisibilityState;
  label: string;
  activeClass: string;
  icon: typeof Flame;
  count?: number;
}

export function LayerControlBar({
  layers,
  onToggleLayer,
  counts,
}: LayerControlBarProps) {
  const items: LayerItem[] = [
    {
      key: "riskZones",
      label: "Risk Bölgeleri",
      activeClass: "bg-red-500/20 text-red-200 border-red-400/50",
      icon: Flame,
      count: counts?.regions,
    },
    {
      key: "spreadVectors",
      label: "Yayılım Vektörü",
      activeClass: "bg-amber-500/20 text-amber-200 border-amber-400/50",
      icon: Navigation,
    },
    {
      key: "waterAndRoads",
      label: "Su & Orman Yolu",
      activeClass: "bg-sky-500/20 text-sky-200 border-sky-400/50",
      icon: Droplets,
    },
    {
      key: "teams",
      label: "Ekipler",
      activeClass: "bg-emerald-500/20 text-emerald-200 border-emerald-400/50",
      icon: Truck,
      count: counts?.teams,
    },
    {
      key: "reports",
      label: "Saha İhbarları",
      activeClass: "bg-violet-500/20 text-violet-200 border-violet-400/50",
      icon: ShieldAlert,
      count: counts?.reports,
    },
  ];

  return (
    <div
      className="flex flex-wrap items-center gap-1.5 rounded-xl border border-slate-700/80 bg-slate-900/90 p-1.5 backdrop-blur-md shadow-lg max-w-full"
      role="toolbar"
      aria-label="Harita katman kontrolleri"
    >
      {items.map((item) => {
        const Icon = item.icon;
        const active = layers[item.key];
        return (
          <button
            key={item.key}
            type="button"
            onClick={() => onToggleLayer(item.key)}
            aria-pressed={active}
            className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition-colors min-h-[36px] ${
              active
                ? item.activeClass
                : "border-slate-700/70 bg-slate-800/70 text-slate-400 hover:bg-slate-800 hover:text-slate-200"
            }`}
          >
            <Icon className="h-3.5 w-3.5 shrink-0" />
            <span className="whitespace-nowrap">{item.label}</span>
            {typeof item.count === "number" && (
              <span className="rounded bg-slate-950/60 px-1.5 py-0.5 text-[10px] font-semibold">
                {item.count}
              </span>
            )}
          </button>
        );
      })}
    </div>
  );
}
