import { useEffect, useState, type FormEvent } from "react";
import {
  AlertCircle,
  Camera,
  CheckCircle2,
  LocateFixed,
  Send,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { apiClient, ApiError } from "../services/apiClient";
import type { ReportResponse, ReportVerificationStatus } from "../types/api";

const STATUS_CONFIG: Record<
  ReportVerificationStatus,
  { label: string; badgeClass: string; desc: string }
> = {
  VERIFIED_SMOKE: {
    label: "Doğrulanmış Duman / Yangın",
    badgeClass: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
    desc: "CNN/YOLO ön doğrulama yüksek güvenle duman/yangın tespit etti.",
  },
  NEEDS_OPERATOR_REVIEW: {
    label: "OGM Operatör İncelemesi Gerekli",
    badgeClass: "bg-amber-500/20 text-amber-200 border-amber-500/40",
    desc: "Görsel orta güven düzeyinde; komuta merkezi operatörü inceleyecek.",
  },
  LOW_CONFIDENCE_FILTERED: {
    label: "Düşük Güven (Filtrelendi)",
    badgeClass: "bg-slate-700/60 text-slate-300 border-slate-600",
    desc: "Belirgin duman veya alev sinyali tespit edilmedi.",
  },
};

export function FieldReportPage() {
  const [tcNo, setTcNo] = useState("");
  const [lat, setLat] = useState("36.85420");
  const [lon, setLon] = useState("28.27410");
  const [gpsStatus, setGpsStatus] = useState<string | null>(null);
  const [description, setDescription] = useState("");
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ReportResponse | null>(null);

  useEffect(() => {
    return () => {
      if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
      }
    };
  }, [previewUrl]);

  const handleGetGps = () => {
    setError(null);
    if (!navigator.geolocation) {
      setGpsStatus("Cihazda GPS desteklenmiyor, varsayılan koordinat kullanılıyor.");
      return;
    }

    setGpsStatus("GPS konumu alınıyor...");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const nextLat = pos.coords.latitude;
        const nextLon = pos.coords.longitude;
        setLat(nextLat.toFixed(5));
        setLon(nextLon.toFixed(5));
        if (
          nextLat < 35.8 ||
          nextLat > 42.2 ||
          nextLon < 25.6 ||
          nextLon > 44.9
        ) {
          setGpsStatus("Uyarı: Konum Türkiye sınırları dışında görünüyor.");
        } else {
          setGpsStatus(
            `GPS doğrulandı (±${Math.round(pos.coords.accuracy)} m)`
          );
        }
      },
      () => {
        setGpsStatus("GPS izni verilmedi veya zaman aşımı. Elle düzenleyebilirsiniz.");
      },
      { enableHighAccuracy: true, timeout: 8000 }
    );
  };

  const handleFileChange = (file: File | null) => {
    setError(null);
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
    }
    if (!file) {
      setImageFile(null);
      return;
    }
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
      setError("Yalnızca JPEG, PNG veya WEBP görseller kabul edilir.");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setError("Görsel boyutu 5 MB sınırını aşamaz.");
      return;
    }
    setImageFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);

    const parsedLat = Number(lat);
    const parsedLon = Number(lon);
    if (
      Number.isNaN(parsedLat) ||
      Number.isNaN(parsedLon) ||
      parsedLat < 35.8 ||
      parsedLat > 42.2 ||
      parsedLon < 25.6 ||
      parsedLon > 44.9
    ) {
      setError("Koordinatlar Türkiye sınırları (35.8-42.2 K, 25.6-44.9 D) içinde olmalıdır.");
      return;
    }

    if (!/^[1-9]\d{10}$/.test(tcNo.trim())) {
      setError("Güvenlik amaçlı 11 haneli geçerli TC Kimlik No giriniz.");
      return;
    }

    if (!imageFile) {
      setError("Lütfen saha fotoğrafı çekin veya yükleyin.");
      return;
    }

    setSubmitting(true);
    try {
      const report = await apiClient.submitReport({
        lat: parsedLat,
        lon: parsedLon,
        tc_no: tcNo.trim(),
        description,
        image: imageFile,
      });
      setResult(report);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.detail);
      } else {
        setError("İhbar gönderilirken bağlantı hatası oluştu.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="mx-auto w-full max-w-md px-3 py-4 pb-24 space-y-4 overflow-x-hidden">
      <header className="rounded-2xl border border-slate-800 bg-slate-900/90 p-4">
        <div className="flex items-center gap-2 text-amber-400 text-xs font-semibold uppercase tracking-wider">
          <Sparkles className="h-4 w-4" />
          STK & Gönüllü Saha Modu
        </div>
        <h1 className="mt-1 text-lg font-bold text-slate-100">
          Anlık Yangın / Duman İhbarı
        </h1>
        <p className="mt-1 text-xs text-slate-400 leading-relaxed">
          Tek elle GPS konumunuzu alın, fotoğraf yükleyin. Görsel EXIF verileri
          otomatik temizlenir ve CNN/YOLO ön doğrulaması anında gösterilir.
        </p>
      </header>

      <form onSubmit={handleSubmit} className="space-y-3">
        {/* Security TC Card */}
        <section className="rounded-2xl border border-slate-800 bg-slate-900/80 p-4 space-y-2">
          <label className="block text-xs font-medium text-slate-300">
            TC Kimlik No <span className="text-amber-400">(Güvenlik Amaçlı Zorunlu)</span>
          </label>
          <input
            type="text"
            required
            maxLength={11}
            value={tcNo}
            onChange={(e) => setTcNo(e.target.value.replace(/\D/g, ""))}
            placeholder="11 haneli TC Kimlik No"
            className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-slate-100"
          />
        </section>

        {/* GPS Card */}
        <section className="rounded-2xl border border-slate-800 bg-slate-900/80 p-4 space-y-3">
          <button
            type="button"
            onClick={handleGetGps}
            className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-sky-600 hover:bg-sky-500 active:scale-[0.99] px-4 py-3 text-sm font-semibold text-white transition min-h-[48px]"
          >
            <LocateFixed className="h-5 w-5" />
            Tek Dokunuşla GPS Konumu Al
          </button>

          {gpsStatus && (
            <p className="text-xs text-sky-300 text-center">{gpsStatus}</p>
          )}

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block text-[11px] font-medium text-slate-400 mb-1">
                Enlem (35.8 - 42.2)
              </label>
              <input
                type="number"
                step="0.00001"
                value={lat}
                onChange={(e) => setLat(e.target.value)}
                required
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-slate-100 min-h-[44px]"
              />
            </div>
            <div>
              <label className="block text-[11px] font-medium text-slate-400 mb-1">
                Boylam (25.6 - 44.9)
              </label>
              <input
                type="number"
                step="0.00001"
                value={lon}
                onChange={(e) => setLon(e.target.value)}
                required
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-slate-100 min-h-[44px]"
              />
            </div>
          </div>
        </section>

        {/* Camera / Photo Upload Card */}
        <section className="rounded-2xl border border-slate-800 bg-slate-900/80 p-4 space-y-3">
          <label className="flex flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed border-slate-700 bg-slate-950/70 p-5 text-center cursor-pointer hover:border-amber-500/60 min-h-[120px]">
            <Camera className="h-8 w-8 text-amber-400" />
            <span className="text-sm font-semibold text-slate-200">
              {imageFile ? imageFile.name : "Fotoğraf Çek veya Galeriden Seç"}
            </span>
            <span className="text-[11px] text-slate-400">
              JPEG, PNG, WEBP • Maksimum 5 MB
            </span>
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              capture="environment"
              className="hidden"
              onChange={(e) => handleFileChange(e.target.files?.[0] ?? null)}
            />
          </label>

          {previewUrl && (
            <div className="overflow-hidden rounded-xl border border-slate-800">
              <img
                src={previewUrl}
                alt="Seçilen saha fotoğrafı önizlemesi"
                className="h-44 w-full object-cover"
              />
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Saha Gözlem Notu (Opsiyonel)
            </label>
            <textarea
              rows={2}
              maxLength={500}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Örn: Çamlık sırtından yoğun beyaz duman yükseliyor..."
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-slate-100 placeholder:text-slate-500"
            />
          </div>
        </section>

        {error && (
          <div className="flex items-start gap-2 rounded-xl border border-rose-500/40 bg-rose-950/40 p-3 text-xs text-rose-200">
            <AlertCircle className="h-4 w-4 text-rose-400 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        {/* Instant CNN/YOLO Verification Result */}
        {result && (
          <section
            className="rounded-2xl border border-slate-700 bg-slate-900 p-4 space-y-3"
            aria-label="CNN/YOLO Ön Doğrulama Sonucu"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-200">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                Ön Doğrulama Tamamlandı
              </span>
              <span className="text-[11px] font-mono text-slate-400">
                {result.verification.inference_ms.toFixed(1)} ms
              </span>
            </div>

            <div
              className={`rounded-xl border px-3 py-2 text-xs font-semibold ${
                STATUS_CONFIG[result.verification.status].badgeClass
              }`}
            >
              {STATUS_CONFIG[result.verification.status].label}
            </div>

            <p className="text-xs text-slate-300">
              {STATUS_CONFIG[result.verification.status].desc}
            </p>

            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="rounded-lg bg-slate-950/70 p-2.5 border border-slate-800">
                <div className="text-[11px] text-slate-400">Güven Skoru</div>
                <div className="text-base font-bold text-slate-100">
                  %{(result.verification.confidence_score * 100).toFixed(1)}
                </div>
              </div>
              <div className="rounded-lg bg-slate-950/70 p-2.5 border border-slate-800">
                <div className="text-[11px] text-slate-400">Tespit Sınıfı</div>
                <div className="text-sm font-bold text-amber-300">
                  {result.verification.detected_class}
                </div>
              </div>
            </div>

            <div className="flex items-center gap-1.5 text-[11px] text-emerald-300/90 pt-1">
              <ShieldCheck className="h-3.5 w-3.5 shrink-0" />
              <span>
                EXIF temizlendi ({result.image.width}×{result.image.height}px •{" "}
                {result.verification.model_mode})
              </span>
            </div>
          </section>
        )}

        {/* Thumb-accessible bottom sticky submit bar */}
        <div className="fixed bottom-0 left-0 right-0 z-30 border-t border-slate-800 bg-slate-950/95 p-3 backdrop-blur-md">
          <div className="mx-auto max-w-md">
            <button
              type="submit"
              disabled={submitting}
              className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-amber-600 hover:bg-amber-500 disabled:opacity-60 px-4 py-3 text-sm font-bold text-white shadow-lg min-h-[48px]"
            >
              <Send className="h-4 w-4" />
              {submitting ? "CNN/YOLO Doğruluyor..." : "İhbarı Gönder ve Doğrula"}
            </button>
          </div>
        </div>
      </form>
    </main>
  );
}
