import { useEffect, useMemo, useState } from "react";
import { DeviceList } from "../components/DeviceList";
import { IncidentPanel } from "../components/IncidentPanel";
import { LatencyChart } from "../components/LatencyChart";
import { useLiveState } from "../store/liveState";

export function DashboardPage() {
  const { loading, error, devices, incidents, metricsByDevice, ensureDeviceMetrics } = useLiveState();
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const deviceNameById = useMemo(
    () => Object.fromEntries(devices.map((d) => [d.id, d.name])),
    [devices],
  );

  const selectedDevice = devices.find((d) => d.id === selectedId) ?? null;

  useEffect(() => {
    if (selectedId) ensureDeviceMetrics(selectedId);
  }, [selectedId, ensureDeviceMetrics]);

  if (loading) {
    return <p>Loading devices…</p>;
  }

  if (error) {
    return <p style={{ color: "var(--status-critical)" }}>{error}</p>;
  }

  return (
    <div>
      <h1>Network Monitor</h1>
      <p style={{ color: "var(--text-secondary)" }}>{devices.length} devices monitored</p>

      <div style={{ display: "grid", gridTemplateColumns: "2fr 1fr", gap: 24, alignItems: "start" }}>
        <div>
          <DeviceList onSelect={setSelectedId} selectedId={selectedId} />

          {selectedDevice && (
            <div style={{ marginTop: 24 }}>
              <h3>{selectedDevice.name} — latency</h3>
              <LatencyChart device={selectedDevice} metrics={metricsByDevice[selectedDevice.id] ?? []} />
            </div>
          )}
        </div>

        <div>
          <h3>Incidents</h3>
          <IncidentPanel incidents={incidents} deviceNameById={deviceNameById} />
        </div>
      </div>
    </div>
  );
}
