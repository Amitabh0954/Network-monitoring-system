import { useState } from "react";
import { api } from "../api/client";
import { Incident } from "../api/types";

const STATUS_COLORS: Record<string, string> = {
  OPEN: "var(--status-critical)",
  ACKNOWLEDGED: "var(--status-warning)",
  RESOLVED: "var(--status-good)",
};

function formatTime(ts: string): string {
  return new Date(ts).toLocaleString();
}

export function IncidentPanel({ incidents, deviceNameById }: { incidents: Incident[]; deviceNameById: Record<string, string> }) {
  const [busyId, setBusyId] = useState<string | null>(null);
  const sorted = [...incidents].sort((a, b) => (a.opened_at < b.opened_at ? 1 : -1)).slice(0, 25);

  async function handle(action: "acknowledge" | "resolve", incidentId: string) {
    setBusyId(incidentId);
    try {
      if (action === "acknowledge") await api.acknowledgeIncident(incidentId);
      else await api.resolveIncident(incidentId);
    } finally {
      setBusyId(null);
    }
  }

  if (sorted.length === 0) {
    return <p style={{ color: "var(--text-muted)" }}>No incidents yet.</p>;
  }

  return (
    <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
      {sorted.map((incident) => (
        <li
          key={incident.id}
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            padding: "8px 4px",
            borderBottom: "1px solid var(--gridline)",
          }}
        >
          <div>
            <span
              style={{
                display: "inline-block",
                width: 8,
                height: 8,
                borderRadius: "50%",
                backgroundColor: STATUS_COLORS[incident.status],
                marginRight: 8,
              }}
            />
            <strong>{incident.incident_type}</strong>
            <span style={{ color: "var(--text-secondary)" }}> — {deviceNameById[incident.device_id] ?? incident.device_id}</span>
            <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
              {incident.status} · opened {formatTime(incident.opened_at)}
            </div>
          </div>
          {incident.status !== "RESOLVED" && (
            <div style={{ display: "flex", gap: 6 }}>
              {incident.status === "OPEN" && (
                <button disabled={busyId === incident.id} onClick={() => handle("acknowledge", incident.id)}>
                  Acknowledge
                </button>
              )}
              <button disabled={busyId === incident.id} onClick={() => handle("resolve", incident.id)}>
                Resolve
              </button>
            </div>
          )}
        </li>
      ))}
    </ul>
  );
}
