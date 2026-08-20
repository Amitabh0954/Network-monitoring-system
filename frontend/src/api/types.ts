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
  snmp_community: string;
  snmp_port: number;
  link_capacity_bps: number | null;
  parent_id: string | null;
  created_at: string;
  updated_at: string | null;
}

export interface Metric {
  id: number;
  device_id: string;
  timestamp: string;
  check_type: "icmp" | "tcp" | "snmp";
  is_reachable: boolean;
  latency_ms: number | null;
  packet_loss_pct: number | null;
  tcp_port: number | null;
  error_message: string | null;
  if_oper_status: string | null;
  if_in_octets: number | null;
  if_out_octets: number | null;
  bandwidth_in_bps: number | null;
  bandwidth_out_bps: number | null;
  if_in_errors: number | null;
  if_out_errors: number | null;
  if_in_discards: number | null;
  cpu_pct: number | null;
}

export type IncidentType =
  | "DEVICE_DOWN"
  | "HIGH_LATENCY"
  | "PACKET_LOSS"
  | "INTERFACE_FAILURE"
  | "CONGESTION"
  | "LINK_DEGRADATION"
  | "RESOURCE_EXHAUSTION";
export type IncidentStatus = "OPEN" | "ACKNOWLEDGED" | "RESOLVED";

export interface Incident {
  id: string;
  device_id: string;
  root_cause_incident_id: string | null;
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
