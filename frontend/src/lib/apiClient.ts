import type {
  ApplicationCreate,
  ApplicationListParams,
  ApplicationMatchOut,
  ApplicationMatchRequest,
  ApplicationOut,
  ApplicationStatsOut,
  ApplicationUpdate,
  DigestOut,
  DigestRequest,
  DigestRunOut,
  ErrorResponse,
  HealthOut,
  MatchRequest,
  MatchResultOut,
  Paginated,
  ProcessDueOut,
  ReminderCreate,
  ReminderListParams,
  ReminderOut,
  ReminderUpdate,
  ResumeOut,
  ResumeSummary,
  ResumeUpdate,
} from "../types/api";

const RAW_BASE = (import.meta.env.VITE_API_BASE_URL || "/api/v1").replace(/\/+$/, "");
const API_BASE = RAW_BASE.endsWith("/api/v1") ? RAW_BASE : `${RAW_BASE}/api/v1`;
const HEALTH_URL = API_BASE.replace(/\/api\/v1$/, "") + "/health";

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details?: unknown;

  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

function buildQuery(params: Record<string, unknown>): string {
  const sp = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === "") continue;
    if (Array.isArray(value)) {
      if (value.length > 0) sp.set(key, value.join(","));
    } else {
      sp.set(key, String(value));
    }
  }
  const qs = sp.toString();
  return qs ? `?${qs}` : "";
}

async function request<T>(url: string, init: RequestInit = {}): Promise<T> {
  const isFormData = init.body instanceof FormData;
  const headers = new Headers(init.headers);
  if (!isFormData && init.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;
  try {
    response = await fetch(url, { ...init, headers });
  } catch (err) {
    const msg = err instanceof Error ? err.message : "Network request failed.";
    throw new ApiError(0, "network_error", `Unable to reach backend API: ${msg}`);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const contentType = response.headers.get("content-type") || "";
  const isJson = contentType.includes("application/json");
  const body = isJson ? await response.json() : await response.text();

  if (!response.ok) {
    if (isJson && body && typeof body === "object" && "error" in body) {
      const errBody = body as ErrorResponse;
      throw new ApiError(
        response.status,
        errBody.error.code || `http_${response.status}`,
        errBody.error.message || response.statusText,
        errBody.error.details
      );
    }
    const fallbackMessage =
      typeof body === "string" && body.trim()
        ? body
        : response.statusText || `HTTP ${response.status}`;
    throw new ApiError(response.status, `http_${response.status}`, fallbackMessage);
  }

  return body as T;
}

export const apiClient = {
  // Health
  getHealth(): Promise<HealthOut> {
    return request<HealthOut>(HEALTH_URL);
  },

  // Resumes
  listResumes(limit = 50, offset = 0): Promise<Paginated<ResumeSummary>> {
    return request<Paginated<ResumeSummary>>(
      `${API_BASE}/resumes${buildQuery({ limit, offset })}`
    );
  },

  getResume(resumeId: string): Promise<ResumeOut> {
    return request<ResumeOut>(`${API_BASE}/resumes/${resumeId}`);
  },

  uploadResume(file: File, title?: string): Promise<ResumeOut> {
    const formData = new FormData();
    formData.append("file", file);
    if (title && title.trim()) {
      formData.append("title", title.trim());
    }
    return request<ResumeOut>(`${API_BASE}/resumes/upload`, {
      method: "POST",
      body: formData,
    });
  },

  updateResume(resumeId: string, payload: ResumeUpdate): Promise<ResumeOut> {
    return request<ResumeOut>(`${API_BASE}/resumes/${resumeId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  deleteResume(resumeId: string): Promise<void> {
    return request<void>(`${API_BASE}/resumes/${resumeId}`, { method: "DELETE" });
  },

  // Applications
  listApplications(params: ApplicationListParams = {}): Promise<Paginated<ApplicationOut>> {
    return request<Paginated<ApplicationOut>>(
      `${API_BASE}/applications${buildQuery(params as Record<string, unknown>)}`
    );
  },

  getApplicationStats(dueWithinDays = 7): Promise<ApplicationStatsOut> {
    return request<ApplicationStatsOut>(
      `${API_BASE}/applications/stats${buildQuery({ due_within_days: dueWithinDays })}`
    );
  },

  getApplication(applicationId: string): Promise<ApplicationOut> {
    return request<ApplicationOut>(`${API_BASE}/applications/${applicationId}`);
  },

  createApplication(payload: ApplicationCreate): Promise<ApplicationOut> {
    return request<ApplicationOut>(`${API_BASE}/applications`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  updateApplication(applicationId: string, payload: ApplicationUpdate): Promise<ApplicationOut> {
    return request<ApplicationOut>(`${API_BASE}/applications/${applicationId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  deleteApplication(applicationId: string): Promise<void> {
    return request<void>(`${API_BASE}/applications/${applicationId}`, { method: "DELETE" });
  },

  // Matching
  previewMatch(payload: MatchRequest): Promise<MatchResultOut> {
    return request<MatchResultOut>(`${API_BASE}/match/preview`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  matchApplication(
    applicationId: string,
    payload: ApplicationMatchRequest
  ): Promise<ApplicationMatchOut> {
    return request<ApplicationMatchOut>(`${API_BASE}/applications/${applicationId}/match`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  // Reminders & Digests
  listReminders(params: ReminderListParams = {}): Promise<Paginated<ReminderOut>> {
    return request<Paginated<ReminderOut>>(
      `${API_BASE}/reminders${buildQuery(params as Record<string, unknown>)}`
    );
  },

  createReminder(payload: ReminderCreate): Promise<ReminderOut> {
    return request<ReminderOut>(`${API_BASE}/reminders`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  updateReminder(reminderId: string, payload: ReminderUpdate): Promise<ReminderOut> {
    return request<ReminderOut>(`${API_BASE}/reminders/${reminderId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  deleteReminder(reminderId: string): Promise<void> {
    return request<void>(`${API_BASE}/reminders/${reminderId}`, { method: "DELETE" });
  },

  processDueReminders(dryRun = false, limit = 100): Promise<ProcessDueOut> {
    return request<ProcessDueOut>(`${API_BASE}/reminders/process-due`, {
      method: "POST",
      body: JSON.stringify({ dry_run: dryRun, limit }),
    });
  },

  previewDigest(windowDays = 7): Promise<DigestOut> {
    return request<DigestOut>(
      `${API_BASE}/digests/preview${buildQuery({ window_days: windowDays })}`
    );
  },

  runDigest(payload: DigestRequest = {}): Promise<DigestRunOut> {
    return request<DigestRunOut>(`${API_BASE}/digests/run`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
};
