import { useLiveState } from "../store/liveState";
import { DeviceStatusBadge, deriveStatus } from "./DeviceStatusBadge";

export function DeviceList({ onSelect, selectedId }: { onSelect: (deviceId: string) => void; selectedId: string | null }) {
  const { devices, incidents, metricsByDevice } = useLiveState();

  return (
    <table>
      <thead>
        <tr>
          <th>Device</th>
          <th>IP</th>
          <th>Type</th>
          <th>Status</th>
          <th style={{ textAlign: "right" }}>Latency</th>
        </tr>
      </thead>
      <tbody>
        {devices.map((device) => {
          const deviceMetrics = metricsByDevice[device.id] ?? [];
          const deviceIncidents = incidents.filter((i) => i.device_id === device.id);
          const status = deriveStatus(deviceMetrics, deviceIncidents);
          const latest = deviceMetrics[deviceMetrics.length - 1];

          return (
            <tr
              key={device.id}
              onClick={() => onSelect(device.id)}
              style={{
                background: selectedId === device.id ? "var(--gridline)" : undefined,
              }}
            >
              <td>{device.name}</td>
              <td className="mono" style={{ color: "var(--text-secondary)" }}>
                {device.ip_address}
              </td>
              <td style={{ color: "var(--text-muted)", fontSize: 12 }}>{device.device_type}</td>
              <td>
                <DeviceStatusBadge status={status} />
              </td>
              <td className="mono" style={{ textAlign: "right" }}>
                {latest?.latency_ms != null ? `${latest.latency_ms.toFixed(1)} ms` : "—"}
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
