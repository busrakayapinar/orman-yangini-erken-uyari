import type {
  AccessAnalysisRequest,
  AccessAnalysisResponse,
  DispatchApproveResponse,
  DispatchOptimizeRequest,
  DispatchPlanResponse,
  ReportOverrideRequest,
  ReportResponse,
  RiskEvaluationRequest,
  RiskEvaluationResponse,
  RiskLevel,
  RiskRegionsFeatureCollection,
  SpreadPredictRequest,
  SpreadPredictResponse,
  XAIExplainRequest,
  XAIExplainResponse,
} from "../types/api";

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1"
).replace(/\/+$/, "");

const TOKEN_STORAGE_KEY = "wildfire_auth_token";

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

export function getAuthToken(): string | null {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setAuthToken(token: string | null): void {
  if (token && token.trim().length > 0) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token.trim());
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

async function requestJson<T>(
  path: string,
  init: RequestInit = {},
  requireAuth = false
): Promise<T> {
  const headers = new Headers(init.headers);
  const token = getAuthToken();

  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  } else if (requireAuth) {
    throw new ApiError(
      401,
      "Bu işlem için JWT erişim belirteci gerekli. Sağ üstten oturum belirteci girin."
    );
  }

  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers,
  });

  if (!response.ok) {
    let detail = `Sunucu hatası (${response.status})`;
    try {
      const payload = (await response.json()) as {
        detail?: string | { msg?: string }[];
      };
      if (Array.isArray(payload?.detail)) {
        // FastAPI alan doğrulama hataları dizi olarak döner
        const messages = payload.detail
          .map((item) => item.msg?.replace(/^Value error, /, ""))
          .filter(Boolean);
        if (messages.length > 0) detail = messages.join(" ");
      } else if (payload?.detail) {
        detail = payload.detail;
      }
    } catch {
      // ignore non-JSON error body
    }
    throw new ApiError(response.status, detail);
  }

  return (await response.json()) as T;
}

export const apiClient = {
  getBaseUrl(): string {
    return API_BASE_URL;
  },

  async checkHealth(): Promise<{ status: string; service?: string }> {
    return requestJson("/health");
  },

  async issueDemoToken(
    role: "OGM_OPERATOR" | "NGO_VOLUNTEER" | "ADMIN"
  ): Promise<{ access_token: string; role: string; subject: string }> {
    return requestJson("/auth/demo-token", {
      method: "POST",
      body: JSON.stringify({ role }),
    });
  },

  async registerUser(payload: {
    full_name: string;
    tc_no: string;
    phone: string;
    email: string;
    password: string;
    role: "OGM_OPERATOR" | "NGO_VOLUNTEER";
    invite_code?: string;
  }): Promise<
    | { access_token: string; full_name: string; role: string }
    | { message: string; registration_id: string; dev_code?: string | null }
  > {
    return requestJson("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async verifyRegistration(payload: {
    registration_id: string;
    code: string;
  }): Promise<{ access_token: string; full_name: string; role: string }> {
    return requestJson("/auth/register/verify", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async loginUser(payload: {
    identifier: string;
    password: string;
  }): Promise<{
    access_token: string;
    user_id: string;
    full_name: string;
    tc_masked: string;
    phone: string;
    email: string;
    role: string;
  }> {
    return requestJson("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async forgotPassword(identifier: string): Promise<{
    message: string;
    dev_code?: string | null;
  }> {
    return requestJson("/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ identifier }),
    });
  },

  async resetPassword(payload: {
    identifier: string;
    reset_code: string;
    new_password: string;
  }): Promise<{ message: string }> {
    return requestJson("/auth/reset-password", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async getRiskRegions(params?: {
    min_level?: RiskLevel;
    province?: string;
  }): Promise<RiskRegionsFeatureCollection> {
    const query = new URLSearchParams();
    if (params?.min_level) query.set("min_level", params.min_level);
    if (params?.province) query.set("province", params.province);
    const qs = query.toString();
    return requestJson(`/risk/regions${qs ? `?${qs}` : ""}`);
  },

  async evaluateRisk(payload: RiskEvaluationRequest): Promise<RiskEvaluationResponse> {
    return requestJson("/risk/evaluate", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async predictSpread(payload: SpreadPredictRequest): Promise<SpreadPredictResponse> {
    return requestJson("/spread/predict", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async analyzeAccess(payload: AccessAnalysisRequest): Promise<AccessAnalysisResponse> {
    return requestJson("/access/golden-minute", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async explainXai(payload: XAIExplainRequest): Promise<XAIExplainResponse> {
    return requestJson("/xai/explain", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async optimizeDispatch(payload: DispatchOptimizeRequest): Promise<DispatchPlanResponse> {
    return requestJson(
      "/dispatch/optimize",
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      true
    );
  },

  async approveDispatch(planId: string, note?: string): Promise<DispatchApproveResponse> {
    return requestJson(
      `/dispatch/${encodeURIComponent(planId)}/approve`,
      {
        method: "POST",
        body: JSON.stringify(note ? { note } : {}),
      },
      true
    );
  },

  async listReports(): Promise<ReportResponse[]> {
    return requestJson("/reports", {}, true);
  },

  async submitReport(params: {
    lat: number;
    lon: number;
    tc_no: string;
    description?: string;
    image: File;
  }): Promise<ReportResponse> {
    const formData = new FormData();
    formData.append("lat", String(params.lat));
    formData.append("lon", String(params.lon));
    formData.append("tc_no", params.tc_no.trim());
    if (params.description && params.description.trim().length > 0) {
      formData.append("description", params.description.trim());
    }
    formData.append("image", params.image);

    return requestJson(
      "/reports",
      {
        method: "POST",
        body: formData,
      },
      true
    );
  },

  async overrideReport(
    reportId: string,
    payload: ReportOverrideRequest
  ): Promise<ReportResponse> {
    return requestJson(
      `/reports/${encodeURIComponent(reportId)}/override`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      true
    );
  },
};
