import { computeStats } from "../lib/stats";

export function StatRow({ values, format }: { values: number[]; format: (v: number) => string }) {
  const stats = computeStats(values);
  if (!stats) return null;

  const entries: [string, number][] = [
    ["current", stats.current],
    ["avg", stats.avg],
    ["p95", stats.p95],
    ["min", stats.min],
    ["max", stats.max],
  ];

  return (
    <div style={{ display: "flex", gap: 18, fontSize: 11, color: "var(--text-muted)", marginBottom: 6 }}>
      {entries.map(([label, value]) => (
        <span key={label}>
          {label}{" "}
          <span className="mono" style={{ color: "var(--text-secondary)", fontWeight: 600 }}>
            {format(value)}
          </span>
        </span>
      ))}
    </div>
  );
}
