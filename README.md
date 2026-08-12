# Network Fault Detection & Monitoring System

Self-hosted network monitoring and fault-detection platform. Devices are
probed over ICMP and TCP, faults are detected with flap-damped rules, and
incidents stream live to a React dashboard over WebSockets.

See [PLAN.md](PLAN.md) for the full multi-phase build plan and progress.

## Quickstart

```bash
cp .env.example .env
# Optional: fill in GATEWAY_IP by running `ipconfig` and copying the Default
# Gateway, so it gets seeded as a monitored device too.
docker compose up --build
```

- Backend: http://localhost:8000 (interactive API docs at `/docs`)
- Frontend: http://localhost:5173

On first startup the backend runs migrations and seeds a few devices:
localhost, Cloudflare DNS (1.1.1.1), Google DNS (8.8.8.8), and your gateway
if `GATEWAY_IP` is set.

## What's implemented (Phases 1-4)

- **Probing** — async ICMP (multi-probe latency/packet-loss) and TCP port
  checks (`backend/app/probing/`).
- **Backend** — FastAPI + PostgreSQL (devices, metrics, incidents), full
  devices CRUD, Docker Compose for the whole stack.
- **Detection** — APScheduler polls every active device on its own
  interval; flap damping (Redis-backed, asymmetric thresholds: 3 consecutive
  failures to go down, 5 consecutive successes to recover) and rule-based
  fault detection (`DEVICE_DOWN`, `HIGH_LATENCY`, `PACKET_LOSS`) drive an
  incident lifecycle with auto-resolve (`backend/app/detection/`,
  `backend/app/scheduler/`).
- **Dashboard** — live device status, a per-device latency chart with a
  threshold reference line, and an incident panel with acknowledge/resolve
  actions, all kept in sync over a WebSocket (`frontend/src/`).

## Running tests

```bash
docker compose exec backend pytest tests/ -v
```

Detection logic (flap damping, rules, incident lifecycle) and the probing
module are covered by pure-function unit tests with no network or DB
dependency.

## What's next

SNMP polling, the correlation engine (root-cause suppression), adaptive
baselining, alert channels, an AI RCA assistant, and chaos-test tooling —
see [PLAN.md](PLAN.md) phases 5-8.
