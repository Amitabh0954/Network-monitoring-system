import { ReactNode } from "react";
import { Device, Metric } from "../api/types";
import { BandwidthChart } from "./BandwidthChart";
import { InterfaceStatsRow } from "./InterfaceStatsRow";
import { LatencyChart } from "./LatencyChart";
import { PacketLossChart } from "./PacketLossChart";

function SectionHeading({ children }: { children: ReactNode }) {
  return (
    <h2 style={{ fontSize: 11, textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--text-muted)", margin: "0 0 6px" }}>
      {children}
    </h2>
  );
}

export function DeviceDetail({ device, metrics }: { device: Device; metrics: Metric[] }) {
  const hasSnmp = device.check_types.includes("snmp");

  return (
    <div style={{ marginTop: 24 }}>
      <h2 style={{ fontSize: 13, fontWeight: 700, margin: "0 0 4px" }}>{device.name}</h2>
      <p className="mono" style={{ fontSize: 11, color: "var(--text-muted)", margin: "0 0 16px" }}>
        {device.ip_address} · {device.check_types.join(", ")}
      </p>

      <div style={{ marginBottom: 20 }}>
        <SectionHeading>Latency</SectionHeading>
        <LatencyChart device={device} metrics={metrics} />
      </div>

      <div style={{ marginBottom: hasSnmp ? 20 : 0 }}>
        <SectionHeading>Packet loss</SectionHeading>
        <PacketLossChart metrics={metrics} />
      </div>

      {hasSnmp && (
        <div>
          <SectionHeading>Interface</SectionHeading>
          <InterfaceStatsRow metrics={metrics} />
          <BandwidthChart metrics={metrics} />
        </div>
      )}
    </div>
  );
}
