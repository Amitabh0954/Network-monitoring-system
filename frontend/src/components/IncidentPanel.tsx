import { useMemo, useState } from "react";
import { api } from "../api/client";
import { Incident } from "../api/types";

const STATUS_COLORS: Record<string, string> = {
  OPEN: "var(--status-critical)",
  ACKNOWLEDGED: "var(--status-warning)",
  RESOLVED: "var(--status-good)",
};

function formatTime(ts: string): string {
  return new Date(ts).toLocaleString([], {
    month: "numeric",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export function IncidentPanel({ incidents, deviceNameById }: { incidents: Incident[]; deviceNameById: Record<string, string> }) {
  const [busyId, setBusyId] = useState<string | null>(null);
  const sorted = [...incidents].sort((a, b) => (a.opened_at < b.opened_at ? 1 : -1)).slice(0, 30);

  const incidentsById = useMemo(() => Object.fromEntries(incidents.map((i) => [i.id, i])), [incidents]);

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
    return <p style={{ color: "var(--text-muted)", fontSize: 13 }}>No incidents.</p>;
  }

  return (
    <div>
      {sorted.map((incident) => {
        const rootIncident = incident.root_cause_incident_id ? incidentsById[incident.root_cause_incident_id] : null;
        const suppressed = incident.root_cause_incident_id != null;

        return (
          <div
            key={incident.id}
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "flex-start",
              gap: 8,
              padding: "7px 0",
              paddingLeft: suppressed ? 12 : 0,
              borderLeft: suppressed ? "2px solid var(--border)" : "2px solid transparent",
              borderBottom: "1px solid var(--gridline)",
              fontSize: 12,
              opacity: suppressed ? 0.7 : 1,
            }}
          >
            <div style={{ minWidth: 0 }}>
              <div>
                <span className="mono" style={{ color: STATUS_COLORS[incident.status], fontWeight: 600 }}>
                  {incident.status}
                </span>{" "}
                <span style={{ fontWeight: 600 }}>{incident.incident_type}</span>
              </div>
              <div style={{ color: "var(--text-secondary)" }}>{deviceNameById[incident.device_id] ?? incident.device_id}</div>
              {suppressed && (
                <div style={{ color: "var(--text-muted)" }}>
                  ↳ caused by {rootIncident ? deviceNameById[rootIncident.device_id] ?? rootIncident.device_id : "…"}
                </div>
              )}
              <div className="mono" style={{ color: "var(--text-muted)" }}>
                {formatTime(incident.opened_at)}
              </div>
            </div>
            {incident.status !== "RESOLVED" && (
              <div style={{ display: "flex", gap: 4, flexShrink: 0 }}>
                {incident.status === "OPEN" && (
                  <button disabled={busyId === incident.id} onClick={() => handle("acknowledge", incident.id)}>
                    ack
                  </button>
                )}
                <button disabled={busyId === incident.id} onClick={() => handle("resolve", incident.id)}>
                  resolve
                </button>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
