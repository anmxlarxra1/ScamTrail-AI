// Central API client. Backend URL is configurable via VITE_API_URL (frontend/.env).
// Empty = same origin (`/api` is proxied by the dev/preview server). start.sh may still set an absolute URL in frontend/.env.
export const API_URL = (import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(message, status, errors) {
    super(message);
    this.status = status;
    this.errors = errors || [];
  }
}

async function request(path, { method = "GET", body, form, signal } = {}) {
  let res;
  try {
    res = await fetch(`${API_URL}${path}`, {
      method,
      signal,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: form || (body ? JSON.stringify(body) : undefined),
    });
  } catch (err) {
    if (err.name === "AbortError") throw err;
    throw new ApiError(
      `Cannot reach the API at ${API_URL || window.location.origin}/api. Start the app with ./start_demo.sh (see .demo-logs/api.log).`,
      0,
    );
  }
  if (res.status === 204) return null;
  let data = null;
  const text = await res.text();
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }
  if (!res.ok) {
    const msg = typeof data?.detail === "string" ? data.detail : `Request failed (${res.status})`;
    throw new ApiError(msg, res.status, data?.errors);
  }
  return data;
}

const qs = (params) => {
  const p = new URLSearchParams();
  Object.entries(params || {}).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "") p.set(k, v);
  });
  const s = p.toString();
  return s ? `?${s}` : "";
};

export const api = {
  health: (o) => request("/api/health", o),
  analyze: (payload) => request("/api/analyze", { method: "POST", body: payload }),
  bulk: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/api/analyze/bulk", { method: "POST", form });
  },
  history: (params, o) => request(`/api/history${qs(params)}`, o),
  historyItem: (id, o) => request(`/api/history/${id}`, o),
  deleteHistory: (id) => request(`/api/history/${id}`, { method: "DELETE" }),
  dashboard: (o) => request("/api/dashboard/stats", o),
  analytics: (days = 30, o) => request(`/api/analytics?days=${days}`, o),
  modelMetrics: (o) => request("/api/model/metrics", o),
  rules: (o) => request("/api/rules", o),
  feedback: (payload) => request("/api/feedback", { method: "POST", body: payload }),
  demoExamples: (o) => request("/api/demo/examples", o),
  demoLoad: () => request("/api/demo/load", { method: "POST" }),
  assistantStatus: (o) => request("/api/assistant/status", o),
  chat: (message, history) => request("/api/assistant/chat", { method: "POST", body: { message, history } }),
  scamtrailStatus: (o) => request("/api/scamtrail/status", o),
  scamtrailResults: (o) => request("/api/scamtrail/results", o),
  scamtrail: (payload) => request("/api/scamtrail/analyze", { method: "POST", body: payload }),
  csvUrl: (params) => `${API_URL}/api/history/export/csv${qs(params)}`,
  pdfUrl: (id) => `${API_URL}/api/history/${id}/pdf`,
};
