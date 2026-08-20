import { Bar, BarChart, CartesianGrid, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Metric } from "../api/types";
import { StatRow } from "./StatRow";

const PACKET_LOSS_THRESHOLD_PCT = 10;

function formatTime(ts: string): string {
  return new Date(ts).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

export function PacketLossChart({ metrics }: { metrics: Metric[] }) {
  const icmpMetrics = metrics.filter((m) => m.check_type === "icmp" && m.packet_loss_pct != null);
  const data = icmpMetrics.map((m) => ({ timestamp: m.timestamp, packet_loss_pct: m.packet_loss_pct }));

  if (data.length === 0) return null;

  return (
    <div>
      <StatRow values={icmpMetrics.map((m) => m.packet_loss_pct as number)} format={(v) => `${v.toFixed(0)}%`} />
      <ResponsiveContainer width="100%" height={100}>
        <BarChart data={data} margin={{ top: 4, right: 16, bottom: 0, left: 0 }}>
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
            domain={[0, 100]}
            label={{ value: "% loss", angle: -90, position: "insideLeft", fill: "var(--text-muted)", fontSize: 11 }}
          />
          <Tooltip
            formatter={(value: number) => [`${value?.toFixed(0)}%`, "Packet loss"]}
            labelFormatter={(label: string) => formatTime(label)}
            contentStyle={{
              background: "var(--surface-1)",
              border: "1px solid var(--border)",
              color: "var(--text-primary)",
              fontSize: 12,
            }}
            cursor={{ fill: "var(--gridline)" }}
          />
          <ReferenceLine y={PACKET_LOSS_THRESHOLD_PCT} stroke="var(--status-warning)" strokeDasharray="4 4" />
          <Bar dataKey="packet_loss_pct" fill="var(--series-1)" isAnimationActive={false} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
