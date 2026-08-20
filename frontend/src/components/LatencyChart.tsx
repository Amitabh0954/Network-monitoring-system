import { Area, AreaChart, CartesianGrid, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Device, Metric } from "../api/types";
import { StatRow } from "./StatRow";

function formatTime(ts: string): string {
  return new Date(ts).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

export function LatencyChart({ device, metrics }: { device: Device; metrics: Metric[] }) {
  const icmpMetrics = metrics.filter((m) => m.check_type === "icmp" && m.latency_ms != null);
  const data = icmpMetrics.map((m) => ({ timestamp: m.timestamp, latency_ms: m.latency_ms }));

  if (data.length === 0) {
    return <p style={{ color: "var(--text-muted)", fontSize: 12 }}>No latency data yet.</p>;
  }

  return (
    <div>
      <StatRow values={icmpMetrics.map((m) => m.latency_ms as number)} format={(v) => `${v.toFixed(1)} ms`} />
      <ResponsiveContainer width="100%" height={200}>
        <AreaChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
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
            width={48}
            label={{ value: "ms", angle: -90, position: "insideLeft", fill: "var(--text-muted)", fontSize: 11 }}
          />
          <Tooltip
            formatter={(value: number) => [`${value?.toFixed(2)} ms`, "Latency"]}
            labelFormatter={(label: string) => formatTime(label)}
            contentStyle={{
              background: "var(--surface-1)",
              border: "1px solid var(--border)",
              color: "var(--text-primary)",
              fontSize: 12,
            }}
            cursor={{ stroke: "var(--baseline)", strokeWidth: 1 }}
          />
          <ReferenceLine
            y={device.latency_threshold_ms}
            stroke="var(--status-warning)"
            strokeDasharray="4 4"
            label={{ value: "threshold", fill: "var(--status-warning)", fontSize: 11, position: "insideTopRight" }}
          />
          <Area
            type="monotone"
            dataKey="latency_ms"
            stroke="var(--series-1)"
            strokeWidth={1.5}
            fill="var(--series-1)"
            fillOpacity={0.08}
            dot={false}
            isAnimationActive={false}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
