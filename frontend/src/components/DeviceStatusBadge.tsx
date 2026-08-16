import { Incident, Metric } from "../api/types";

type Status = "up" | "down" | "warning" | "unknown";

const COLORS: Record<Status, string> = {
  up: "var(--status-good)",
  down: "var(--status-critical)",
  warning: "var(--status-warning)",
  unknown: "var(--text-muted)",
};

const LABELS: Record<Status, string> = {
  up: "UP",
  down: "DOWN",
  warning: "WARN",
  unknown: "UNKNOWN",
};

export function deriveStatus(deviceMetrics: Metric[], deviceIncidents: Incident[]): Status {
  const openIncidents = deviceIncidents.filter((i) => i.status !== "RESOLVED");
  if (openIncidents.some((i) => i.incident_type === "DEVICE_DOWN")) return "down";
  if (openIncidents.length > 0) return "warning";

  if (deviceMetrics.length === 0) return "unknown";
  const latest = deviceMetrics[deviceMetrics.length - 1];
  return latest.is_reachable ? "up" : "down";
}

export function DeviceStatusBadge({ status }: { status: Status }) {
  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
      <span
        style={{
          width: 7,
          height: 7,
          background: COLORS[status],
          flexShrink: 0,
        }}
      />
      <span className="mono" style={{ fontSize: 12, fontWeight: 600, color: "var(--text-primary)" }}>
        {LABELS[status]}
      </span>
    </span>
  );
}
