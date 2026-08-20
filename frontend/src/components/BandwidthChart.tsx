import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Metric } from "../api/types";

function formatTime(ts: string): string {
  return new Date(ts).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function formatBps(v: number): string {
  if (v >= 1_000_000) return `${(v / 1_000_000).toFixed(1)} Mbps`;
  if (v >= 1_000) return `${(v / 1_000).toFixed(1)} Kbps`;
  return `${v.toFixed(0)} bps`;
}

export function BandwidthChart({ metrics }: { metrics: Metric[] }) {
  const snmpMetrics = metrics.filter((m) => m.check_type === "snmp" && m.bandwidth_in_bps != null);
  const data = snmpMetrics.map((m) => ({
    timestamp: m.timestamp,
    in: m.bandwidth_in_bps,
    out: m.bandwidth_out_bps,
  }));

  if (data.length === 0) {
    return <p style={{ color: "var(--text-muted)", fontSize: 12 }}>No bandwidth data yet.</p>;
  }

  return (
    <ResponsiveContainer width="100%" height={180}>
      <LineChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
        <CartesianGrid vertical={false} stroke="var(--gridline)" />
        <XAxis
          dataKey="timestamp"
          tickFormatter={formatTime}
          stroke="var(--baseline)"
          tick={{ fill: "var(--text-muted)", fontSize: 11 }}
          minTickGap={40}
        />
        <YAxis
          stroke="var(--baseline)"
          tick={{ fill: "var(--text-muted)", fontSize: 11 }}
          width={56}
          tickFormatter={formatBps}
        />
        <Tooltip
          formatter={(value: number, name: string) => [formatBps(value), name === "in" ? "In" : "Out"]}
          labelFormatter={(label: string) => formatTime(label)}
          contentStyle={{
            background: "var(--surface-1)",
            border: "1px solid var(--border)",
            color: "var(--text-primary)",
            fontSize: 12,
          }}
          cursor={{ stroke: "var(--baseline)", strokeWidth: 1 }}
        />
        <Legend
          verticalAlign="top"
          height={24}
          formatter={(value) => <span style={{ color: "var(--text-secondary)", fontSize: 12 }}>{value === "in" ? "In" : "Out"}</span>}
        />
        <Line type="monotone" dataKey="in" name="in" stroke="var(--series-1)" strokeWidth={1.5} dot={false} isAnimationActive={false} />
        <Line type="monotone" dataKey="out" name="out" stroke="var(--series-2)" strokeWidth={1.5} dot={false} isAnimationActive={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}
