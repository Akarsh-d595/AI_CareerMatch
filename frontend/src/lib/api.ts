import axios from "axios";

function resolveApiBase(): string {
  const raw = (import.meta.env.VITE_API_URL || "").trim().replace(/\/+$/, "");
  if (!raw) return "/api";
  if (raw.startsWith("http") && !raw.endsWith("/api")) {
    return `${raw}/api`;
  }
  return raw;
}

const API_BASE = resolveApiBase();

export const api = axios.create({
  baseURL: API_BASE,
  timeout: 60000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("careermatch_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (resp) => resp,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem("careermatch_token");
      localStorage.removeItem("careermatch_user");
    }
    return Promise.reject(err);
  }
);

export function extractApiError(err: any, fallback = "An unexpected error occurred"): string {
  if (err?.response?.data?.detail) {
    const detail = err.response.data.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail.map((d) => d.msg || JSON.stringify(d)).join("; ");
    }
  }
  return err?.message || fallback;
}

export async function downloadBlob(url: string, filename: string): Promise<void> {
  const resp = await api.get(url, { responseType: "blob" });
  const blobUrl = window.URL.createObjectURL(new Blob([resp.data]));
  const link = document.createElement("a");
  link.href = blobUrl;
  link.setAttribute("download", filename);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(blobUrl);
}
