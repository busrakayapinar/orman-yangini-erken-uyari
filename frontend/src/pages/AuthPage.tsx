import { FormEvent, useState } from "react";
import { Flame, KeyRound, Lock, Mail, Phone, ShieldCheck, User, UserPlus, X } from "lucide-react";
import { apiClient, ApiError, setAuthToken } from "../services/apiClient";

type AuthTab = "login" | "register" | "forgot";

interface AuthPageProps {
  onAuthenticated: (user: { fullName: string; role: string }) => void;
  onClose?: () => void;
}

export function AuthPage({ onAuthenticated, onClose }: AuthPageProps) {
  const [tab, setTab] = useState<AuthTab>("login");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);

  // Login state
  const [loginIdentifier, setLoginIdentifier] = useState("");
  const [loginPassword, setLoginPassword] = useState("");

  // Register state
  const [fullName, setFullName] = useState("");
  const [tcNo, setTcNo] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [regPassword, setRegPassword] = useState("");
  const [regRole, setRegRole] = useState<"NGO_VOLUNTEER" | "OGM_OPERATOR">("NGO_VOLUNTEER");
  const [inviteCode, setInviteCode] = useState("");
  const [registrationId, setRegistrationId] = useState<string | null>(null);
  const [regCode, setRegCode] = useState("");

  // Forgot password state
  const [forgotIdentifier, setForgotIdentifier] = useState("");
  const [resetCode, setResetCode] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [codeSent, setCodeSent] = useState(false);
  const [demoResetCode, setDemoResetCode] = useState<string | null>(null);

  const handleLogin = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);
    setLoading(true);
    try {
      const res = await apiClient.loginUser({
        identifier: loginIdentifier.trim(),
        password: loginPassword,
      });
      setAuthToken(res.access_token);
      onAuthenticated({ fullName: res.full_name, role: res.role });
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Giriş başarısız.");
    } finally {
      setLoading(false);
    }
  };

  const requestRegistrationCode = async () => {
    setError(null);
    setInfo(null);
    setLoading(true);
    try {
      const res = await apiClient.registerUser({
        full_name: fullName.trim(),
        tc_no: tcNo.trim(),
        phone: phone.trim(),
        email: email.trim(),
        password: regPassword,
        role: regRole,
        ...(regRole === "OGM_OPERATOR" ? { invite_code: inviteCode.trim() } : {}),
      });
      if ("access_token" in res) {
        // Sunucuda e-posta ayarı yoksa kayıt kodsuz tamamlanır
        setAuthToken(res.access_token);
        onAuthenticated({ fullName: res.full_name, role: res.role });
        return;
      }
      setRegistrationId(res.registration_id);
      setRegCode("");
      setInfo(res.dev_code ? `${res.message} Kod: ${res.dev_code}` : res.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Kayıt başarısız.");
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e: FormEvent) => {
    e.preventDefault();
    await requestRegistrationCode();
  };

  const handleVerifyRegistration = async (e: FormEvent) => {
    e.preventDefault();
    if (!registrationId) return;
    setError(null);
    setInfo(null);
    setLoading(true);
    try {
      const res = await apiClient.verifyRegistration({
        registration_id: registrationId,
        code: regCode,
      });
      setAuthToken(res.access_token);
      onAuthenticated({ fullName: res.full_name, role: res.role });
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Kod doğrulanamadı.");
    } finally {
      setLoading(false);
    }
  };

  const handleRequestResetCode = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);
    setLoading(true);
    try {
      const res = await apiClient.forgotPassword(forgotIdentifier.trim());
      setCodeSent(true);
      setDemoResetCode(res.dev_code ?? null);
      setInfo(res.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Sıfırlama kodu oluşturulamadı.");
    } finally {
      setLoading(false);
    }
  };

  const handleResetPassword = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);
    setLoading(true);
    try {
      const res = await apiClient.resetPassword({
        identifier: forgotIdentifier.trim(),
        reset_code: resetCode.trim(),
        new_password: newPassword,
      });
      setInfo(res.message);
      setCodeSent(false);
      setDemoResetCode(null);
      setResetCode("");
      setNewPassword("");
      setTab("login");
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Şifre sıfırlanamadı.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className={onClose ? "w-full max-w-md" : "min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center p-4"}>
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900/95 p-6 shadow-2xl space-y-5 relative">
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            aria-label="Kapat"
            className="absolute right-4 top-4 rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-slate-100"
          >
            <X className="h-4 w-4" />
          </button>
        )}
        {/* Header */}
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-amber-500 to-red-600 text-white shrink-0">
            <Flame className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-base font-bold text-slate-100">
              OGM & STK Orman Yangını Erken Uyarı
            </h1>
            <p className="text-xs text-slate-400">
              Devam etmek için giriş yapın veya üye olun
            </p>
          </div>
        </div>

        {/* Tabs */}
        <div className="grid grid-cols-3 gap-1.5 rounded-xl bg-slate-950 p-1 border border-slate-800">
          <button
            type="button"
            onClick={() => {
              setTab("login");
              setError(null);
              setInfo(null);
            }}
            className={`rounded-lg py-2 text-xs font-semibold transition-colors ${
              tab === "login"
                ? "bg-emerald-600 text-white"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            Giriş Yap
          </button>
          <button
            type="button"
            onClick={() => {
              setTab("register");
              setError(null);
              setInfo(null);
            }}
            className={`rounded-lg py-2 text-xs font-semibold transition-colors ${
              tab === "register"
                ? "bg-amber-600 text-white"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            Üye Ol
          </button>
          <button
            type="button"
            onClick={() => {
              setTab("forgot");
              setError(null);
              setInfo(null);
            }}
            className={`rounded-lg py-2 text-xs font-semibold transition-colors ${
              tab === "forgot"
                ? "bg-sky-600 text-white"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            Şifremi Unuttum
          </button>
        </div>

        {error && (
          <div className="rounded-lg border border-red-500/40 bg-red-950/50 px-3 py-2 text-xs text-red-200">
            {error}
          </div>
        )}
        {info && (
          <div className="rounded-lg border border-emerald-500/40 bg-emerald-950/50 px-3 py-2 text-xs text-emerald-200">
            {info}
          </div>
        )}

        {/* LOGIN FORM */}
        {tab === "login" && (
          <form onSubmit={handleLogin} className="space-y-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                TC Kimlik No veya Telefon No
              </label>
              <div className="relative">
                <User className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
                <input
                  type="text"
                  required
                  value={loginIdentifier}
                  onChange={(e) => setLoginIdentifier(e.target.value)}
                  placeholder="12345678901 veya 05XXXXXXXXX"
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 pl-9 pr-3 py-2 text-xs text-slate-100 focus:border-emerald-500 focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Şifre
              </label>
              <div className="relative">
                <Lock className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
                <input
                  type="password"
                  required
                  value={loginPassword}
                  onChange={(e) => setLoginPassword(e.target.value)}
                  placeholder="••••••"
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 pl-9 pr-3 py-2 text-xs text-slate-100 focus:border-emerald-500 focus:outline-none"
                />
              </div>
            </div>

            <div className="flex justify-end">
              <button
                type="button"
                onClick={() => {
                  setTab("forgot");
                  setError(null);
                }}
                className="text-[11px] text-sky-400 hover:underline"
              >
                Şifremi unuttum?
              </button>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 py-2.5 text-xs font-semibold text-white transition-colors"
            >
              {loading ? "Giriş yapılıyor..." : "Giriş Yap"}
            </button>
          </form>
        )}

        {/* REGISTER FORM */}
        {tab === "register" && !registrationId && (
          <form onSubmit={handleRegister} className="space-y-2.5">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Ad Soyad
              </label>
              <div className="relative">
                <UserPlus className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Ahmet Yılmaz"
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 pl-9 pr-3 py-2 text-xs text-slate-100 focus:border-amber-500 focus:outline-none"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  TC Kimlik No
                </label>
                <div className="relative">
                  <ShieldCheck className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
                  <input
                    type="text"
                    required
                    maxLength={11}
                    value={tcNo}
                    onChange={(e) => setTcNo(e.target.value.replace(/\D/g, ""))}
                    placeholder="11 haneli TC"
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 pl-9 pr-2 py-2 text-xs text-slate-100 focus:border-amber-500 focus:outline-none"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Telefon No
                </label>
                <div className="relative">
                  <Phone className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
                  <input
                    type="tel"
                    required
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    placeholder="05XXXXXXXXX"
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 pl-9 pr-2 py-2 text-xs text-slate-100 focus:border-amber-500 focus:outline-none"
                  />
                </div>
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                E-posta
              </label>
              <div className="relative">
                <Mail className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="ornek@eposta.com"
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 pl-9 pr-3 py-2 text-xs text-slate-100 focus:border-amber-500 focus:outline-none"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Şifre (en az 6 karakter)
                </label>
                <div className="relative">
                  <Lock className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={regPassword}
                    onChange={(e) => setRegPassword(e.target.value)}
                    placeholder="••••••"
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 pl-9 pr-2 py-2 text-xs text-slate-100 focus:border-amber-500 focus:outline-none"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Görev Rolü
                </label>
                <select
                  value={regRole}
                  onChange={(e) =>
                    setRegRole(e.target.value as "NGO_VOLUNTEER" | "OGM_OPERATOR")
                  }
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-slate-100 focus:border-amber-500 focus:outline-none"
                >
                  <option value="NGO_VOLUNTEER">STK Gönüllüsü</option>
                  <option value="OGM_OPERATOR">OGM Operatörü</option>
                </select>
              </div>
            </div>

            {regRole === "OGM_OPERATOR" && (
              <div>
                <label
                  htmlFor="invite-code"
                  className="block text-xs font-medium text-slate-300 mb-1"
                >
                  Operatör Davet Kodu
                </label>
                <div className="relative">
                  <KeyRound className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
                  <input
                    id="invite-code"
                    type="password"
                    autoComplete="off"
                    required
                    value={inviteCode}
                    onChange={(e) => setInviteCode(e.target.value)}
                    placeholder="Yöneticiden aldığınız kod"
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 pl-9 pr-3 py-2 text-xs text-slate-100 focus:border-amber-500 focus:outline-none"
                  />
                </div>
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-lg bg-amber-600 hover:bg-amber-500 disabled:opacity-50 py-2.5 text-xs font-semibold text-white transition-colors"
            >
              {loading ? "Kaydediliyor..." : "Üye Ol"}
            </button>
          </form>
        )}

        {/* REGISTER CODE FORM */}
        {tab === "register" && registrationId && (
          <form onSubmit={handleVerifyRegistration} className="space-y-3">
            <p className="text-xs text-slate-300">
              <span className="font-semibold text-slate-100">{email.trim()}</span> adresine gelen
              kodu girin. Kod doğrulanmadan hesabınız oluşmaz. Gelmediyse spam klasörüne bakın.
            </p>
            <div>
              <label
                htmlFor="register-code"
                className="block text-xs font-medium text-slate-300 mb-1"
              >
                6 Haneli Doğrulama Kodu
              </label>
              <input
                id="register-code"
                type="text"
                inputMode="numeric"
                autoComplete="one-time-code"
                pattern="[0-9]{6}"
                title="6 haneli kod"
                required
                maxLength={6}
                value={regCode}
                onChange={(e) => setRegCode(e.target.value.replace(/\D/g, ""))}
                placeholder="123456"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm font-mono text-slate-100 focus:border-amber-500 focus:outline-none"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-lg bg-amber-600 hover:bg-amber-500 disabled:opacity-50 py-2.5 text-xs font-semibold text-white transition-colors"
            >
              {loading ? "Doğrulanıyor..." : "Doğrula ve Üyeliği Tamamla"}
            </button>
            <div className="flex justify-between">
              <button
                type="button"
                onClick={() => {
                  setRegistrationId(null);
                  setError(null);
                  setInfo(null);
                }}
                className="py-1 text-xs text-slate-400 hover:text-slate-200"
              >
                Bilgileri düzelt
              </button>
              <button
                type="button"
                disabled={loading}
                onClick={requestRegistrationCode}
                className="py-1 text-xs text-slate-400 hover:text-slate-200 disabled:opacity-50"
              >
                Kodu yeniden gönder
              </button>
            </div>
          </form>
        )}

        {/* FORGOT PASSWORD FORM */}
        {tab === "forgot" && (
          <div className="space-y-3">
            {!codeSent ? (
              <form onSubmit={handleRequestResetCode} className="space-y-3">
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">
                    TC Kimlik No, Telefon No veya E-posta
                  </label>
                  <div className="relative">
                    <KeyRound className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
                    <input
                      type="text"
                      required
                      value={forgotIdentifier}
                      onChange={(e) => setForgotIdentifier(e.target.value)}
                      placeholder="Kayıtlı TC, Telefon veya E-posta"
                      className="w-full rounded-lg border border-slate-700 bg-slate-950 pl-9 pr-3 py-2 text-xs text-slate-100 focus:border-sky-500 focus:outline-none"
                    />
                  </div>
                </div>
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 py-2.5 text-xs font-semibold text-white transition-colors"
                >
                  {loading ? "Kod gönderiliyor..." : "Sıfırlama Kodu Gönder"}
                </button>
              </form>
            ) : (
              <form onSubmit={handleResetPassword} className="space-y-3">
                {demoResetCode && (
                  <div className="rounded-lg border border-sky-500/40 bg-sky-950/40 px-3 py-2 text-xs text-sky-200">
                    Demo Doğrulama Kodu: <span className="font-mono font-bold">{demoResetCode}</span>
                  </div>
                )}
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">
                    6 Haneli Doğrulama Kodu
                  </label>
                  <input
                    type="text"
                    required
                    maxLength={6}
                    value={resetCode}
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    pattern="[0-9]{6}"
                    title="6 haneli kod"
                    onChange={(e) => setResetCode(e.target.value.replace(/\D/g, ""))}
                    placeholder="123456"
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs font-mono text-slate-100 focus:border-sky-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">
                    Yeni Şifre (en az 6 karakter)
                  </label>
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    placeholder="••••••"
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100 focus:border-sky-500 focus:outline-none"
                  />
                </div>
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 py-2.5 text-xs font-semibold text-white transition-colors"
                >
                  {loading ? "Güncelleniyor..." : "Şifreyi Güncelle"}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setCodeSent(false);
                    setResetCode("");
                    setError(null);
                    setInfo(null);
                  }}
                  className="w-full py-1 text-xs text-slate-400 hover:text-slate-200"
                >
                  Kod gelmedi mi? Geri dönüp yeniden isteyin
                </button>
              </form>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
