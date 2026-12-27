import { BrainCircuit, TrendingDown, TrendingUp } from "lucide-react";
import type { XAIExplainResponse } from "../types/api";

interface XaiBreakdownCardProps {
  xai: XAIExplainResponse | null;
  loading: boolean;
  error?: string | null;
}

export function XaiBreakdownCard({ xai, loading, error }: XaiBreakdownCardProps) {
  if (loading) {
    return (
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
          <BrainCircuit className="h-4 w-4 text-emerald-400 animate-pulse" />
          XAI Gerekçe Analizi Hesaplanıyor...
        </div>
        <div className="mt-3 space-y-2">
          <div className="h-3 w-full rounded bg-slate-800 animate-pulse" />
          <div className="h-3 w-4/5 rounded bg-slate-800 animate-pulse" />
          <div className="h-3 w-3/5 rounded bg-slate-800 animate-pulse" />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-xl border border-rose-500/40 bg-rose-950/30 p-3 text-xs text-rose-200">
        XAI açıklaması alınamadı: {error}
      </div>
    );
  }

  if (!xai) {
    return null;
  }

  const maxAbsShap = Math.max(
    1,
    ...xai.contributions.map((item) => Math.abs(item.shap_value))
  );

  return (
    <section
      className="rounded-xl border border-slate-800 bg-slate-900/80 p-4 space-y-3"
      aria-label="XAI Risk Gerekçesi"
    >
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <BrainCircuit className="h-4 w-4 text-emerald-400 shrink-0" />
          <h3 className="text-sm font-semibold text-slate-100">
            XAI Risk Gerekçesi
          </h3>
        </div>
        <span className="rounded-full border border-slate-700 bg-slate-800 px-2 py-0.5 text-[11px] font-medium text-slate-300">
          Baz: {xai.base_score.toFixed(1)} → {xai.risk_score.toFixed(1)}
        </span>
      </div>

      <p className="rounded-lg border border-slate-800 bg-slate-950/60 p-2.5 text-xs leading-relaxed text-slate-200">
        {xai.summary_tr}
      </p>

      {xai.top_drivers.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {xai.top_drivers.map((driver) => (
            <span
              key={driver}
              className="rounded-md bg-amber-500/15 border border-amber-500/30 px-2 py-0.5 text-[11px] font-medium text-amber-200"
            >
              {driver}
            </span>
          ))}
        </div>
      )}

      <div className="space-y-2.5 pt-1">
        {xai.contributions.map((item) => {
          const widthPct = Math.min(
            100,
            Math.max(6, (Math.abs(item.shap_value) / maxAbsShap) * 100)
          );
          const isPositive = item.direction === "positive";
          const isNegative = item.direction === "negative";

          return (
            <div key={item.feature_key} className="space-y-1">
              <div className="flex items-center justify-between gap-2 text-xs">
                <div className="flex items-center gap-1.5 min-w-0">
                  {isPositive ? (
                    <TrendingUp className="h-3.5 w-3.5 text-rose-400 shrink-0" />
                  ) : isNegative ? (
                    <TrendingDown className="h-3.5 w-3.5 text-emerald-400 shrink-0" />
                  ) : (
                    <span className="h-2 w-2 rounded-full bg-slate-500 shrink-0" />
                  )}
                  <span className="truncate font-medium text-slate-200">
                    {item.feature_label_tr}
                  </span>
                  <span className="text-[11px] text-slate-400 shrink-0">
                    ({item.value}
                    {item.unit})
                  </span>
                </div>
                <span
                  className={`font-mono text-xs font-semibold shrink-0 ${
                    isPositive
                      ? "text-rose-300"
                      : isNegative
                        ? "text-emerald-300"
                        : "text-slate-400"
                  }`}
                >
                  {item.shap_value >= 0 ? "+" : ""}
                  {item.shap_value.toFixed(1)} ({item.share_percent.toFixed(0)}%)
                </span>
              </div>

              <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800">
                <div
                  className={`h-full rounded-full transition-all duration-300 ${
                    isPositive
                      ? "bg-gradient-to-r from-amber-500 to-rose-500"
                      : isNegative
                        ? "bg-gradient-to-r from-emerald-500 to-teal-400"
                        : "bg-slate-600"
                  }`}
                  style={{ width: `${widthPct}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>

      <div className="flex items-center justify-between text-[11px] text-slate-500 pt-1 border-t border-slate-800/80">
        <span>Mod: {xai.model_mode}</span>
        <span>
          Sapma: {xai.total_contribution >= 0 ? "+" : ""}
          {xai.total_contribution.toFixed(1)} puan
        </span>
      </div>
    </section>
  );
}
