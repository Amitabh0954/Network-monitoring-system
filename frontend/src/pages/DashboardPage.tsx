import { useEffect, useMemo, useState } from "react";
import { DeviceList } from "../components/DeviceList";
import { deriveStatus } from "../components/DeviceStatusBadge";
import { IncidentPanel } from "../components/IncidentPanel";
import { LatencyChart } from "../components/LatencyChart";
import { useLiveState } from "../store/liveState";

function StatCount({ label, value, color }: { label: string; value: number; color?: string }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 2 }}>
      <span style={{ fontSize: 11, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.04em" }}>
        {label}
      </span>
      <span className="mono" style={{ fontSize: 22, fontWeight: 600, color: color ?? "var(--text-primary)" }}>
        {value}
      </span>
    </div>
  );
}

export function DashboardPage() {
  const { loading, error, devices, incidents, metricsByDevice, ensureDeviceMetrics } = useLiveState();
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const deviceNameById = useMemo(() => Object.fromEntries(devices.map((d) => [d.id, d.name])), [devices]);

  const statusCounts = useMemo(() => {
    const counts = { up: 0, down: 0, warning: 0, unknown: 0 };
    for (const device of devices) {
      const status = deriveStatus(
        metricsByDevice[device.id] ?? [],
        incidents.filter((i) => i.device_id === device.id),
      );
      counts[status]++;
    }
    return counts;
  }, [devices, incidents, metricsByDevice]);

  const openIncidentCount = incidents.filter((i) => i.status !== "RESOLVED").length;
  const selectedDevice = devices.find((d) => d.id === selectedId) ?? null;

  useEffect(() => {
    if (selectedId) ensureDeviceMetrics(selectedId);
  }, [selectedId, ensureDeviceMetrics]);

  if (loading) {
    return <p style={{ padding: 20 }}>Loading devices…</p>;
  }

  if (error) {
    return <p style={{ padding: 20, color: "var(--status-critical)" }}>{error}</p>;
  }

  return (
    <div>
      <header
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: "14px 20px",
          borderBottom: "1px solid var(--border)",
        }}
      >
        <div style={{ display: "flex", alignItems: "baseline", gap: 10 }}>
          <h1 style={{ fontSize: 16, fontWeight: 700, margin: 0 }}>NETWORK MONITOR</h1>
          <span style={{ fontSize: 12, color: "var(--text-muted)" }}>{devices.length} devices</span>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12, color: "var(--status-good)" }}>
          <span style={{ width: 6, height: 6, background: "var(--status-good)" }} />
          live
        </div>
      </header>

      <div style={{ display: "flex", gap: 32, padding: "16px 20px", borderBottom: "1px solid var(--border)" }}>
        <StatCount label="Up" value={statusCounts.up} color="var(--status-good)" />
        <StatCount label="Down" value={statusCounts.down} color="var(--status-critical)" />
        <StatCount label="Warning" value={statusCounts.warning} color="var(--status-warning)" />
        <StatCount label="Open incidents" value={openIncidentCount} />
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 320px" }}>
        <div style={{ borderRight: "1px solid var(--border)", padding: "16px 20px" }}>
          <DeviceList onSelect={setSelectedId} selectedId={selectedId} />

          {selectedDevice && (
            <div style={{ marginTop: 24 }}>
              <h2 style={{ fontSize: 12, textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--text-muted)", margin: "0 0 10px" }}>
                {selectedDevice.name} — latency
              </h2>
              <LatencyChart device={selectedDevice} metrics={metricsByDevice[selectedDevice.id] ?? []} />
            </div>
          )}
        </div>

        <div style={{ padding: "16px 20px" }}>
          <h2 style={{ fontSize: 12, textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--text-muted)", margin: "0 0 10px" }}>
            Incidents
          </h2>
          <IncidentPanel incidents={incidents} deviceNameById={deviceNameById} />
        </div>
      </div>
    </div>
  );
}
