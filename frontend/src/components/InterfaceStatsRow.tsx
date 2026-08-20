import { Metric } from "../api/types";

export function InterfaceStatsRow({ metrics }: { metrics: Metric[] }) {
  const snmpMetrics = metrics.filter((m) => m.check_type === "snmp");
  const latest = snmpMetrics[snmpMetrics.length - 1];
  if (!latest) return null;

  const entries: [string, string][] = [
    ["if status", latest.if_oper_status ?? "—"],
    ["cpu", latest.cpu_pct != null ? `${latest.cpu_pct.toFixed(0)}%` : "—"],
    ["in errors", latest.if_in_errors != null ? String(latest.if_in_errors) : "—"],
    ["out errors", latest.if_out_errors != null ? String(latest.if_out_errors) : "—"],
    ["discards", latest.if_in_discards != null ? String(latest.if_in_discards) : "—"],
  ];

  return (
    <div style={{ display: "flex", gap: 18, fontSize: 11, color: "var(--text-muted)", marginBottom: 10 }}>
      {entries.map(([label, value]) => (
        <span key={label}>
          {label}{" "}
          <span className="mono" style={{ color: "var(--text-secondary)", fontWeight: 600 }}>
            {value}
          </span>
        </span>
      ))}
    </div>
  );
}
