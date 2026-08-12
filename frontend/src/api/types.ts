export interface Device {
  id: string;
  name: string;
  ip_address: string;
  device_type: string;
  check_types: string[];
  tcp_ports: number[];
  is_active: boolean;
  poll_interval_seconds: number;
  latency_threshold_ms: number;
  created_at: string;
  updated_at: string | null;
}

export interface Metric {
  id: number;
  device_id: string;
  timestamp: string;
  check_type: "icmp" | "tcp";
  is_reachable: boolean;
  latency_ms: number | null;
  packet_loss_pct: number | null;
  tcp_port: number | null;
  error_message: string | null;
}

export type IncidentType = "DEVICE_DOWN" | "HIGH_LATENCY" | "PACKET_LOSS";
export type IncidentStatus = "OPEN" | "ACKNOWLEDGED" | "RESOLVED";

export interface Incident {
  id: string;
  device_id: string;
  incident_type: IncidentType;
  status: IncidentStatus;
  opened_at: string;
  acknowledged_at: string | null;
  resolved_at: string | null;
  details: Record<string, unknown>;
}

export type WSMessage =
  | { type: "metric"; payload: Metric }
  | { type: "incident"; payload: Incident };
