import { useLiveState } from "../store/liveState";
import { DeviceStatusBadge, deriveStatus } from "./DeviceStatusBadge";

export function DeviceList({ onSelect, selectedId }: { onSelect: (deviceId: string) => void; selectedId: string | null }) {
  const { devices, incidents, metricsByDevice } = useLiveState();

  return (
    <table style={{ width: "100%", borderCollapse: "collapse" }}>
      <thead>
        <tr style={{ textAlign: "left", borderBottom: "1px solid #333" }}>
          <th style={{ padding: "8px 4px" }}>Device</th>
          <th style={{ padding: "8px 4px" }}>IP</th>
          <th style={{ padding: "8px 4px" }}>Status</th>
          <th style={{ padding: "8px 4px" }}>Last Latency</th>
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
                cursor: "pointer",
                backgroundColor: selectedId === device.id ? "rgba(127,127,127,0.15)" : undefined,
                borderBottom: "1px solid #222",
              }}
            >
              <td style={{ padding: "8px 4px" }}>{device.name}</td>
              <td style={{ padding: "8px 4px" }}>{device.ip_address}</td>
              <td style={{ padding: "8px 4px" }}>
                <DeviceStatusBadge status={status} />
              </td>
              <td style={{ padding: "8px 4px" }}>
                {latest?.latency_ms != null ? `${latest.latency_ms.toFixed(1)} ms` : "—"}
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
