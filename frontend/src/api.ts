import type {
  EmailFinderReport,
  GeneratedEmail,
  HealthInfo,
  MatchedFounder,
  OutreachItem,
  ParsedCVResponse,
  UserProfile,
} from "./types";

const SESSION_KEY = "foundrping_session_id";

function generateStrongSessionId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.getRandomValues === "function") {
    const bytes = new Uint8Array(16);
    crypto.getRandomValues(bytes);
    const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
    return `fp_${hex}`;
  }
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return `fp_${crypto.randomUUID().replace(/-/g, "")}`;
  }
  return `fp_${Date.now().toString(36)}`;
}

export function getSessionId(): string {
  let id = localStorage.getItem(SESSION_KEY);
  if (!id || !/^[A-Za-z0-9_.-]{6,64}$/.test(id)) {
    id = generateStrongSessionId();
    localStorage.setItem(SESSION_KEY, id);
  }
  return id;
}

export function rotateSessionId(): string {
  const next = generateStrongSessionId();
  localStorage.setItem(SESSION_KEY, next);
  return next;
}

async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers || {});
  headers.set("X-Session-Id", getSessionId());
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const resp = await fetch(path, { ...init, headers });
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({ detail: resp.statusText }));
    throw new Error(err.detail || `Request failed (${resp.status})`);
  }
  return resp.json();
}

export const api = {
  health: () => apiFetch<HealthInfo>("/api/health"),
  getSampleProfile: () => apiFetch<UserProfile>("/api/profile/sample"),
  getProfile: () => apiFetch<UserProfile>("/api/profile"),
  confirmProfile: (payload: UserProfile) =>
    apiFetch<UserProfile>("/api/profile/confirm", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  clearSession: () => apiFetch<{ cleared: boolean }>("/api/profile", { method: "DELETE" }),
  parseCVFile: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return apiFetch<ParsedCVResponse>("/api/profile/parse", {
      method: "POST",
      body: fd,
    });
  },
  parseCVText: (rawText: string) =>
    apiFetch<ParsedCVResponse>("/api/profile/parse-text", {
      method: "POST",
      body: JSON.stringify({ raw_text: rawText }),
    }),
  getFilters: () =>
    apiFetch<{ sectors: string[]; cities: string[]; stages: string[]; stacks: string[] }>("/api/filters"),
  listFounders: (params: Record<string, string | boolean | number | undefined>) => {
    const sp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "" && v !== false) {
        sp.set(k, String(v));
      }
    });
    const qs = sp.toString();
    return apiFetch<{ total: number; has_profile: boolean; items: MatchedFounder[] }>(
      `/api/founders${qs ? `?${qs}` : ""}`
    );
  },
  getFounderDetail: (id: string) => apiFetch<MatchedFounder>(`/api/founders/${id}`),
  generateEmails: (founderIds: string[], tone: "friendly" | "formal" | "concise", useOllama: boolean) =>
    apiFetch<GeneratedEmail[]>("/api/emails/generate", {
      method: "POST",
      body: JSON.stringify({ founder_ids: founderIds, tone, use_ollama: useOllama }),
    }),
  listEmails: () => apiFetch<GeneratedEmail[]>("/api/emails"),
  updateEmail: (id: string, subject: string, body: string, status?: GeneratedEmail["status"]) =>
    apiFetch<GeneratedEmail>(`/api/emails/${id}`, {
      method: "PUT",
      body: JSON.stringify({ subject, body, status }),
    }),
  regenerateEmail: (id: string, tone: "friendly" | "formal" | "concise", useOllama: boolean) =>
    apiFetch<GeneratedEmail>(`/api/emails/${id}/regenerate`, {
      method: "POST",
      body: JSON.stringify({ tone, use_ollama: useOllama }),
    }),
  testSendEmail: (id: string) =>
    apiFetch<{ sent: boolean; configured: boolean; real_founder_send_blocked: boolean; message: string; status: string }>(
      `/api/emails/${id}/test-send`,
      { method: "POST" }
    ),
  listOutreach: (status?: string) =>
    apiFetch<OutreachItem[]>(`/api/outreach${status ? `?status=${encodeURIComponent(status)}` : ""}`),
  upsertOutreach: (payload: {
    founder_id: string;
    email_subject?: string;
    email_body?: string;
    status: OutreachItem["status"];
    notes?: string;
    match_score?: number;
  }) =>
    apiFetch<OutreachItem>("/api/outreach", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateOutreach: (
    id: string,
    payload: Partial<Pick<OutreachItem, "status" | "notes" | "last_contacted_date" | "next_followup_date">>
  ) =>
    apiFetch<OutreachItem>(`/api/outreach/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  deleteOutreach: (id: string) => apiFetch<{ deleted: boolean }>(`/api/outreach/${id}`, { method: "DELETE" }),
  checkEmailFinder: (founderId: string, founderName: string, website: string) =>
    apiFetch<EmailFinderReport>("/api/email-finder/check", {
      method: "POST",
      body: JSON.stringify({ founder_id: founderId, founder_name: founderName, website, check_public_page: true }),
    }),
  downloadOutreachCSV: async () => {
    const resp = await fetch("/api/outreach/export.csv", {
      headers: { "X-Session-Id": getSessionId() },
    });
    if (!resp.ok) throw new Error("Failed to export CSV");
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "foundrping_outreach.csv";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
};
