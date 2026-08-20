# Architecture

High-level design of the Network Fault Detection & Monitoring System, as
currently implemented (Phases 1-6 of [PLAN.md](PLAN.md)). This is the
technical companion to [EXPLAINED.md](EXPLAINED.md) — that document explains
the system in plain language; this one documents the actual design.

## 1. System overview

```mermaid
flowchart TB
    subgraph targets["Monitored Targets"]
        direction LR
        localhost["localhost"]
        dns["Public DNS servers<br/>(1.1.1.1, 8.8.8.8)"]
        snmpsim["snmpsim container<br/>(switch + 2 leaves,<br/>shared IP aliases)"]
    end

    subgraph backend["Backend (FastAPI, single container)"]
        direction TB
        scheduler["APScheduler<br/>one interval job per device"]
        probing["Probing<br/>ICMP · TCP · SNMP"]
        detection["Detection<br/>flap damping · rules"]
        correlation["Correlation<br/>topology graph · root-cause walk"]
        incidents["Incident lifecycle<br/>open / ack / resolve"]
        api["REST API<br/>+ WebSocket broadcast"]

        scheduler --> probing
        probing --> detection
        detection --> correlation
        correlation --> incidents
        incidents --> api
    end

    redis[("Redis<br/>flap state, down-since,<br/>failing-device set")]
    postgres[("PostgreSQL<br/>devices, metrics,<br/>incidents, baselines")]
    frontend["React dashboard<br/>device table · charts · incidents"]

    targets -->|probe requests| probing
    detection <-->|read/write state| redis
    correlation <-->|read/write state| redis
    probing -->|write metrics| postgres
    incidents -->|read/write| postgres
    api <-->|REST + WebSocket| frontend
```

**Four containers** (`docker-compose.yml`): `postgres`, `redis`, `backend`
(FastAPI + the scheduler running in the same process), `frontend` (Vite dev
server). A fifth, `snmpsim`, exists only to give SNMP polling and the
correlation engine something real to talk to in a dev environment where a
real router usually isn't reachable.

## 2. Poll cycle — what happens every N seconds, per device

Each device has its own APScheduler interval job (`poll_interval_seconds`,
default 10s), so devices are polled independently and a slow/hung probe on
one device never blocks another.

```mermaid
sequenceDiagram
    participant Sched as Scheduler job
    participant Probe as Probing (ICMP/TCP/SNMP)
    participant DB as PostgreSQL
    participant Redis as Redis
    participant Rules as Detection rules
    participant Corr as Correlation
    participant WS as WebSocket
    participant Frontend as React dashboard

    Sched->>Probe: run_all_checks(device)
    Probe-->>Sched: ProbeResult(s)
    Sched->>DB: INSERT metric row
    Sched->>WS: broadcast {type: "metric"}

    Sched->>Redis: get flap state (device, check_type)
    Sched->>Sched: evaluate(flap_state, probe_success)
    Sched->>Redis: save new flap state

    Sched->>Rules: rule_high_latency / rule_packet_loss / ...
    Rules-->>Sched: RuleOutcome(condition_met, details)

    alt icmp check
        Sched->>Corr: DEVICE_DOWN — correlation-aware path
        Corr->>Redis: mark_down_since / grace_period_elapsed?
        opt grace window elapsed
            Corr->>DB: load all devices, build topology graph
            Corr->>Redis: get_failing_device_ids()
            Corr->>Corr: find_root_cause(graph, device, failing)
            Corr->>DB: get root's open incident (if any)
        end
        Corr->>DB: open/resolve/relink incident
    else other rules
        Sched->>DB: open/resolve incident (apply_rule_outcome)
    end

    Sched->>WS: broadcast {type: "incident"} (if changed)
    WS-->>Frontend: live update, no polling
```

## 3. Data model

```mermaid
erDiagram
    DEVICES ||--o{ METRICS : "has many"
    DEVICES ||--o{ INCIDENTS : "has many"
    DEVICES ||--o{ DEVICES : "parent_id (topology)"
    INCIDENTS ||--o{ INCIDENTS : "root_cause_incident_id"

    DEVICES {
        uuid id PK
        string name
        string ip_address UK
        string device_type
        string[] check_types "icmp, tcp, snmp"
        int[] tcp_ports
        uuid parent_id FK "topology: what's upstream"
        float latency_threshold_ms
        string snmp_community
        float link_capacity_bps
        bool is_active
    }
    METRICS {
        bigint id PK
        uuid device_id FK
        timestamptz timestamp
        string check_type
        bool is_reachable
        float latency_ms
        float packet_loss_pct
        string if_oper_status "snmp"
        bigint if_in_octets "snmp"
        float bandwidth_in_bps "snmp, derived"
        bigint if_in_errors "snmp"
        float cpu_pct "snmp"
    }
    INCIDENTS {
        uuid id PK
        uuid device_id FK
        uuid root_cause_incident_id FK "null = top-level alert"
        string incident_type
        string status "OPEN/ACKNOWLEDGED/RESOLVED"
        timestamptz opened_at
        timestamptz resolved_at
        json details
    }
    BASELINES {
        bigint id PK
        uuid device_id FK
        string metric_name
        float baseline_value
    }
```

`baselines` is a schema stub only — unpopulated until Phase 7 (adaptive
baselining).

## 4. Component responsibilities

| Component | File(s) | Responsibility |
|---|---|---|
| Probing | `app/probing/{icmp,tcp,snmp}.py` | Pure async functions, one per check type. Never touch the DB — return a result dataclass. |
| Flap damping | `app/detection/flap_damping.py` | Pure state machine. Asymmetric thresholds: **3 consecutive failures → down**, **5 consecutive successes → up**. State kept in Redis (`flap:{device_id}:{check_type}`), not the DB — it's disposable, resets on restart. |
| Rules | `app/detection/rules.py` | One pure function per fault type, each takes primitives (not ORM objects) and returns a `RuleOutcome`. Fully unit-testable without a DB. |
| Correlation | `app/correlation/topology.py`, `app/services/correlation_state_service.py` | `find_root_cause()` is pure (graph + failing-set in, ancestor id out). The impure half (grace-window timing, querying "who's currently failing") lives in the state service and the scheduler job. |
| Incident lifecycle | `app/detection/incident_lifecycle.py`, `app/services/incident_service.py` | Pure transition functions (`open_incident`/`resolve_incident`/`acknowledge_incident`) return an *intent*; the service applies it to the DB. Auto-resolves when a condition clears. |
| Scheduler | `app/scheduler/{runner,jobs}.py` | Wires the above together per poll cycle; the only place that's "impure by design." |
| Live push | `app/services/broadcast.py`, `app/routers/ws.py` | In-memory `ConnectionManager`; every metric write and incident state change gets broadcast to all connected dashboards. |
| Frontend state | `frontend/src/store/liveState.ts` | REST hydration on load, then WebSocket deltas only — no polling from the browser. |

## 5. Key design decisions (and why)

- **Rules before ML.** Every detection rule, the flap-damping thresholds,
  and the correlation logic are deterministic and inspectable — no
  black-box model decides whether a device is down.
- **Pure functions for anything decision-shaped.** Flap damping, the fault
  rules, incident lifecycle transitions, and root-cause resolution are all
  pure — `(state, inputs) -> outcome`, no I/O. This is what makes 90+ of
  the test suite's assertions possible without spinning up a database.
- **Redis holds only disposable state.** Flap counters, down-since
  timestamps, and the currently-failing-device set all live in Redis with
  TTLs. Losing them on a restart just means detection "warms back up" over
  a few poll cycles — never data loss, because nothing authoritative lives
  there.
- **Grace window before blaming.** Correlation doesn't decide a root cause
  the instant a device fails — it waits 30s so a genuinely simultaneous
  cascade has time to fully reveal itself, and self-corrects a child
  incident's `root_cause_incident_id` if the ancestor's own incident opens
  a poll cycle later.
- **Everything numeric-OID for SNMP.** No MIB compilation — avoids a whole
  class of environment-dependent failures for a feature that's already
  hard enough to test realistically.

## 6. What's out of scope (see PLAN.md)

SNMP traps (push instead of poll), adaptive baselining (Phase 7 — the
`baselines` table exists but is unpopulated), the AI RCA assistant, alert
channels, and chaos-test tooling are not implemented yet.
