# Network Fault Detection & Monitoring System

Self-hosted network monitoring and fault-detection platform. Devices are
probed over ICMP, TCP, and SNMP; faults are detected with flap-damped rules;
cascading failures are correlated to a single root-cause alert; and
incidents stream live to a React dashboard over WebSockets.

- [ARCHITECTURE.md](ARCHITECTURE.md) — high-level design, diagrams, key
  decisions
- [PLAN.md](PLAN.md) — the full multi-phase build plan and progress

## Quickstart

```bash
cp .env.example .env
# Optional: fill in GATEWAY_IP by running `ipconfig` and copying the Default
# Gateway, so it gets seeded as a monitored device too.
docker compose up --build
```

- Backend: http://localhost:8000 (interactive API docs at `/docs`)
- Frontend: http://localhost:5173

On first startup the backend runs migrations and seeds a handful of devices:
localhost, Cloudflare DNS (1.1.1.1), Google DNS (8.8.8.8), your gateway if
`GATEWAY_IP` is set, and a small demo topology (an SNMP test device plus two
"leaf" devices behind it) used to exercise the correlation engine.

## What's implemented (Phases 1-6)

- **Probing** — async ICMP (multi-probe latency/packet-loss), TCP port
  checks, and SNMP (interface status, bandwidth, errors, CPU) — `backend/app/probing/`.
- **Backend** — FastAPI + PostgreSQL (devices, metrics, incidents), full
  devices CRUD, Docker Compose for the whole stack.
- **Detection** — APScheduler polls every active device on its own
  interval; flap damping (Redis-backed, asymmetric thresholds: 3 consecutive
  failures to go down, 5 consecutive successes to recover) and rule-based
  fault detection (`DEVICE_DOWN`, `HIGH_LATENCY`, `PACKET_LOSS`,
  `INTERFACE_FAILURE`, `CONGESTION`, `LINK_DEGRADATION`,
  `RESOURCE_EXHAUSTION`) drive an incident lifecycle with auto-resolve.
- **Correlation** — cascading failures (e.g. an upstream device going down
  and taking others with it) are collapsed into one top-level alert, with
  the rest linked as suppressed children via `root_cause_incident_id`. See
  `GET /incidents/correlation-stats` and [ARCHITECTURE.md](ARCHITECTURE.md) §2.
- **Dashboard** — live device status, per-device latency/packet-loss/
  bandwidth charts with stat summaries, and an incident panel showing
  suppression, all kept in sync over a WebSocket (`frontend/src/`).

## Running tests

```bash
docker compose exec backend pytest tests/ -v
```

Detection logic (flap damping, rules, incident lifecycle, correlation) and
the probing module are covered by pure-function unit tests with no network
or DB dependency.

## What's next

Adaptive baselining, alert channels, an AI RCA assistant, SNMP traps, and
chaos-test tooling — see [PLAN.md](PLAN.md) phases 7-8.
