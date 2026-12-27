import { useState } from "react";
import { Flame, Info, KeyRound, LogIn, LogOut, Map, Smartphone, X } from "lucide-react";
import { AuthPage } from "./pages/AuthPage";
import { DashboardPage } from "./pages/DashboardPage";
import { FieldReportPage } from "./pages/FieldReportPage";
import { apiClient, getAuthToken, setAuthToken } from "./services/apiClient";

type ActiveView = "dashboard" | "field";

export function App() {
  const [view, setView] = useState<ActiveView>("dashboard");
  const [tokenModalOpen, setTokenModalOpen] = useState(false);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [infoModalOpen, setInfoModalOpen] = useState(false);
  const [tokenInput, setTokenInput] = useState(() => getAuthToken() ?? "");
  const [hasToken, setHasToken] = useState(() => Boolean(getAuthToken()));
  const [userName, setUserName] = useState<string | null>(null);

  const handleLogout = () => {
    setAuthToken(null);
    setTokenInput("");
    setHasToken(false);
    setUserName(null);
  };

  const handleSaveToken = () => {
    setAuthToken(tokenInput);
    setHasToken(Boolean(getAuthToken()));
    setTokenModalOpen(false);
  };

  const handleDemoLogin = async (
    role: "OGM_OPERATOR" | "NGO_VOLUNTEER" | "ADMIN"
  ) => {
    try {
      const res = await apiClient.issueDemoToken(role);
      setTokenInput(res.access_token);
      setAuthToken(res.access_token);
      setHasToken(true);
      setTokenModalOpen(false);
    } catch {
      // Backend erisilemiyorsa kullanici manuel token yapistirabilir
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col max-w-full overflow-x-hidden">
      {/* Top Navigation */}
      <nav className="sticky top-0 z-40 flex items-center justify-between gap-2 border-b border-slate-800 bg-slate-950/95 px-3 py-2 backdrop-blur-md">
        <div className="flex items-center gap-2 min-w-0">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-amber-500 to-red-600 text-white shrink-0">
            <Flame className="h-4 w-4" />
          </div>
          <div className="min-w-0">
            <div className="truncate text-xs sm:text-sm font-bold text-slate-100">
              OGM & STK Erken Uyarı
            </div>
            <div className="hidden sm:block text-[10px] text-slate-400">
              Orman Yangını Risk, Yayılım ve Müdahale Komuta Merkezi
            </div>
          </div>
        </div>

        <div className="flex items-center gap-1.5 shrink-0">
          <button
            type="button"
            onClick={() => setView("dashboard")}
            className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-semibold transition-colors min-h-[36px] ${
              view === "dashboard"
                ? "bg-emerald-600 text-white"
                : "bg-slate-800 text-slate-300 hover:bg-slate-700"
            }`}
          >
            <Map className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Komuta Merkezi</span>
            <span className="sm:hidden">Harita</span>
          </button>

          <button
            type="button"
            onClick={() => setView("field")}
            className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-semibold transition-colors min-h-[36px] ${
              view === "field"
                ? "bg-amber-600 text-white"
                : "bg-slate-800 text-slate-300 hover:bg-slate-700"
            }`}
          >
            <Smartphone className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Saha İhbar (Mobil)</span>
            <span className="sm:hidden">İhbar</span>
          </button>

          <button
            type="button"
            onClick={() => setTokenModalOpen(true)}
            title="JWT Oturum Belirteci"
            className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1.5 text-xs font-medium min-h-[36px] ${
              hasToken
                ? "border-emerald-500/40 bg-emerald-950/40 text-emerald-300"
                : "border-slate-700 bg-slate-800 text-slate-300 hover:bg-slate-700"
            }`}
          >
            <KeyRound className="h-3.5 w-3.5" />
            <span className="hidden md:inline">
              {hasToken ? "JWT Aktif" : "JWT Gir"}
            </span>
          </button>

          <button
            type="button"
            onClick={() => setInfoModalOpen(true)}
            title="Uygulama Hakkında Bilgi"
            aria-label="Uygulama Hakkında Bilgi"
            className="inline-flex items-center justify-center rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-xs font-semibold text-sky-300 hover:bg-slate-700 min-h-[36px]"
          >
            <Info className="h-4 w-4" />
          </button>

          {hasToken ? (
            <button
              type="button"
              onClick={handleLogout}
              title="Çıkış Yap"
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-xs font-medium text-slate-300 hover:bg-red-950/60 hover:text-red-200 min-h-[36px]"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span className="hidden md:inline">
                {userName ? `${userName} · Çıkış` : "Çıkış"}
              </span>
            </button>
          ) : (
            <button
              type="button"
              onClick={() => setAuthModalOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-sky-600 hover:bg-sky-500 px-3 py-1.5 text-xs font-semibold text-white min-h-[36px]"
            >
              <LogIn className="h-3.5 w-3.5" />
              <span>Giriş Yap / Kayıt Ol</span>
            </button>
          )}
        </div>
      </nav>

      {/* Active Page */}
      <div className="flex-1 min-h-0">
        {view === "dashboard" ? <DashboardPage /> : <FieldReportPage />}
      </div>

      {/* Auth Modal (Giriş Yap / Kayıt Ol / Şifremi Unuttum) */}
      {authModalOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm overflow-y-auto"
          role="dialog"
          aria-modal="true"
          aria-label="Giriş Yap ve Kayıt Ol"
        >
          <AuthPage
            onClose={() => setAuthModalOpen(false)}
            onAuthenticated={({ fullName }) => {
              setUserName(fullName);
              setTokenInput(getAuthToken() ?? "");
              setHasToken(true);
              setAuthModalOpen(false);
            }}
          />
        </div>
      )}

      {/* Info Modal (i butonu) */}
      {infoModalOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm"
          role="dialog"
          aria-modal="true"
          aria-label="Uygulama Hakkında"
        >
          <div className="w-full max-w-lg rounded-2xl border border-slate-700 bg-slate-900 p-5 space-y-4 relative">
            <button
              type="button"
              onClick={() => setInfoModalOpen(false)}
              aria-label="Kapat"
              className="absolute right-4 top-4 rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-slate-100"
            >
              <X className="h-4 w-4" />
            </button>

            <div className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-600/20 text-sky-400">
                <Info className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-sm font-bold text-slate-100">
                  OGM & STK Orman Yangını Erken Uyarı Sistemi
                </h2>
                <p className="text-[11px] text-slate-400">
                  Yapay Zeka Destekli Risk, Yayılım ve Müdahale Platformu
                </p>
              </div>
            </div>

            <div className="space-y-3 text-xs text-slate-300 leading-relaxed">
              <div>
                <h3 className="font-semibold text-amber-400 mb-0.5">Uygulama Nedir ve Amacı Nedir?</h3>
                <p>
                  Orman Genel Müdürlüğü (OGM) operatörleri ile STK gönüllülerini tek bir komuta
                  ekranında buluşturan; meteoroloji, NDVI kuruluk ve uydu verileriyle yangın
                  riskini hesaplayan, rüzgar/eğim bazlı yayılım yönünü öngören ve müdahale
                  ekiplerinin su kaynaklarına <strong>Altın Dakika (&le; 15 dk)</strong> erişimini
                  optimize eden erken uyarı sistemidir.
                </p>
              </div>

              <div>
                <h3 className="font-semibold text-emerald-400 mb-1">Nasıl Kullanılır?</h3>
                <ol className="list-decimal list-inside space-y-1 text-slate-300">
                  <li>
                    <strong>Harita &amp; Risk İnceleme:</strong> Komuta Merkezi haritasından bir orman
                    bölgesine tıklayarak anlık Risk Skoru, Yayılım Vektörü, Su/Yol Erişimi ve
                    <strong> XAI (SHAP)</strong> gerekçe çubuklarını görüntüleyin.
                  </li>
                  <li>
                    <strong>Giriş / Kayıt:</strong> Sağ üstteki <strong>Giriş Yap / Kayıt Ol</strong>
                    butonundan Ad Soyad, TC, Telefon ve E-posta ile üye olun veya giriş yapın.
                  </li>
                  <li>
                    <strong>Saha İhbarı (Mobil):</strong> <em>Saha İhbar</em> sekmesinden GPS konumu
                    ve fotoğraf yükleyerek CNN/YOLO tabanlı ön doğrulama başlatın.
                  </li>
                  <li>
                    <strong>Ekip Konuşlanma Onayı:</strong> OGM Operatörü rolüyle önerilen ekip
                    atama planını inceleyip onaylayın.
                  </li>
                </ol>
              </div>
            </div>

            <div className="flex justify-end">
              <button
                type="button"
                onClick={() => setInfoModalOpen(false)}
                className="rounded-lg bg-sky-600 hover:bg-sky-500 px-4 py-1.5 text-xs font-semibold text-white"
              >
                Anladım
              </button>
            </div>
          </div>
        </div>
      )}

      {/* JWT Token Modal */}
      {tokenModalOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm"
          role="dialog"
          aria-modal="true"
          aria-label="JWT Oturum Belirteci"
        >
          <div className="w-full max-w-md rounded-2xl border border-slate-700 bg-slate-900 p-4 space-y-3">
            <h2 className="text-sm font-bold text-slate-100">
              RBAC JWT Erişim Belirteci
            </h2>
            <p className="text-xs text-slate-400">
              Ekip konuşlanma onayı (`OGM_OPERATOR`) ve saha ihbarı (`NGO_VOLUNTEER`)
              uç noktaları için JWT token yapıştırın veya demo rolü seçin.
            </p>
            <div className="flex flex-wrap gap-1.5">
              <button
                type="button"
                onClick={() => handleDemoLogin("OGM_OPERATOR")}
                className="rounded-lg bg-emerald-700/80 hover:bg-emerald-600 px-2.5 py-1 text-[11px] font-semibold text-white"
              >
                Demo: OGM Operatörü
              </button>
              <button
                type="button"
                onClick={() => handleDemoLogin("NGO_VOLUNTEER")}
                className="rounded-lg bg-amber-700/80 hover:bg-amber-600 px-2.5 py-1 text-[11px] font-semibold text-white"
              >
                Demo: STK Gönüllüsü
              </button>
              <button
                type="button"
                onClick={() => handleDemoLogin("ADMIN")}
                className="rounded-lg bg-slate-700 hover:bg-slate-600 px-2.5 py-1 text-[11px] font-semibold text-white"
              >
                Demo: Admin
              </button>
            </div>
            <textarea
              rows={3}
              value={tokenInput}
              onChange={(e) => setTokenInput(e.target.value)}
              placeholder="eyJhbGciOiJIUzI1NiIs..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 p-2.5 text-xs font-mono text-slate-100"
            />
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setTokenModalOpen(false)}
                className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-300"
              >
                İptal
              </button>
              <button
                type="button"
                onClick={handleSaveToken}
                className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500"
              >
                Kaydet
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
