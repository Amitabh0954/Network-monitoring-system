import { Device, Incident, Metric } from "./types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    throw new Error(`${options?.method ?? "GET"} ${path} failed: ${res.status}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export interface CorrelationStats {
  raw_alert_count: number;
  root_cause_alert_count: number;
  suppressed_count: number;
}

export const api = {
  getDevices: () => request<Device[]>("/devices"),
  getIncidents: () => request<Incident[]>("/incidents"),
  getDeviceMetrics: (deviceId: string, limit = 100) =>
    request<Metric[]>(`/devices/${deviceId}/metrics?limit=${limit}`),
  acknowledgeIncident: (incidentId: string) =>
    request<Incident>(`/incidents/${incidentId}/acknowledge`, { method: "POST" }),
  resolveIncident: (incidentId: string) =>
    request<Incident>(`/incidents/${incidentId}/resolve`, { method: "POST" }),
  getCorrelationStats: () => request<CorrelationStats>("/incidents/correlation-stats"),
};
