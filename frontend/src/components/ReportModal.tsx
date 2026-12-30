import { useState, type FormEvent } from "react";
import { Camera, CheckCircle2, MapPin, Upload, X } from "lucide-react";
import { apiClient, ApiError } from "../services/apiClient";
import type { ReportResponse } from "../types/api";

interface ReportModalProps {
  open: boolean;
  onClose: () => void;
  onSubmitted?: (report: ReportResponse) => void;
}

export function ReportModal({ open, onClose, onSubmitted }: ReportModalProps) {
  const [lat, setLat] = useState("36.8542");
  const [lon, setLon] = useState("28.2741");
  const [tcNo, setTcNo] = useState("");
  const [description, setDescription] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ReportResponse | null>(null);

  if (!open) return null;

  const handleUseGps = () => {
    setError(null);
    if (!navigator.geolocation) {
      setError("Tarayıcı konum servisi desteklenmiyor.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLat(pos.coords.latitude.toFixed(5));
        setLon(pos.coords.longitude.toFixed(5));
      },
      () => {
        setError("GPS konumu alınamadı. Koordinatları elle girebilirsiniz.");
      },
      { enableHighAccuracy: true, timeout: 8000 }
    );
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!file) {
      setError("Lütfen JPEG, PNG veya WEBP formatında bir fotoğraf seçin.");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setError("Dosya boyutu en fazla 5 MB olabilir.");
      return;
    }

    setSubmitting(true);
    try {
      if (!/^[1-9]\d{10}$/.test(tcNo.trim())) {
        setError("Güvenlik amaçlı 11 haneli geçerli TC Kimlik No giriniz.");
        return;
      }
      const response = await apiClient.submitReport({
        lat: Number(lat),
        lon: Number(lon),
        tc_no: tcNo.trim(),
        description,
        image: file,
      });
      setResult(response);
      onSubmitted?.(response);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.detail);
      } else {
        setError("İhbar gönderilirken hata oluştu.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-label="Hızlı Saha İhbarı"
    >
      <div className="w-full max-w-md rounded-2xl border border-slate-700 bg-slate-900 p-5 shadow-2xl space-y-4">
        <div className="flex items-center justify-between border-b border-slate-800 pb-3">
          <div className="flex items-center gap-2">
            <Camera className="h-5 w-5 text-amber-400" />
            <h2 className="text-base font-bold text-slate-100">
              Yeni Saha İhbarı Gönder
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Kapat"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <label className="block text-xs text-slate-400 mb-1">
              TC Kimlik No <span className="text-amber-400">(Güvenlik Amaçlı Zorunlu)</span>
            </label>
            <input
              type="text"
              required
              maxLength={11}
              value={tcNo}
              onChange={(e) => setTcNo(e.target.value.replace(/\D/g, ""))}
              placeholder="11 haneli TC Kimlik No"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-slate-100"
            />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Enlem (Lat)
              </label>
              <input
                type="number"
                step="0.00001"
                value={lat}
                onChange={(e) => setLat(e.target.value)}
                required
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Boylam (Lon)
              </label>
              <input
                type="number"
                step="0.00001"
                value={lon}
                onChange={(e) => setLon(e.target.value)}
                required
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100"
              />
            </div>
          </div>

          <button
            type="button"
            onClick={handleUseGps}
            className="w-full inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 hover:bg-slate-700 px-3 py-2 text-xs font-medium text-slate-200"
          >
            <MapPin className="h-3.5 w-3.5 text-sky-400" />
            GPS Konumunu Al
          </button>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Fotoğraf (JPEG / PNG / WEBP, maks. 5 MB)
            </label>
            <label className="flex cursor-pointer items-center justify-center gap-2 rounded-lg border border-dashed border-slate-700 bg-slate-950/60 px-3 py-3 text-xs text-slate-300 hover:border-amber-500/60">
              <Upload className="h-4 w-4 text-amber-400" />
              <span className="truncate">
                {file ? file.name : "Fotoğraf seçin veya çekin"}
              </span>
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="hidden"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              />
            </label>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Saha Notu (Opsiyonel)
            </label>
            <textarea
              rows={2}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Duman yoğunluğu, yön veya arazi bilgisi..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100"
            />
          </div>

          {error && (
            <div className="rounded-lg border border-rose-500/40 bg-rose-950/40 p-2.5 text-xs text-rose-200">
              {error}
            </div>
          )}

          {result && (
            <div className="rounded-lg border border-emerald-500/40 bg-emerald-950/30 p-3 text-xs text-emerald-200 space-y-1">
              <div className="flex items-center gap-1.5 font-semibold">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                Ön Doğrulama: {result.verification.status}
              </div>
              <p>
                Güven: {(result.verification.confidence_score * 100).toFixed(1)}% •
                Sınıf: {result.verification.detected_class}
              </p>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-amber-600 hover:bg-amber-500 disabled:opacity-60 px-4 py-2.5 text-xs font-semibold text-white min-h-[42px]"
          >
            {submitting ? "Doğrulanıyor..." : "İhbarı Gönder ve Ön Doğrula"}
          </button>
        </form>
      </div>
    </div>
  );
}
