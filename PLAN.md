# Build Plan — All Phases

Full scope per the original spec: device registry, ICMP/TCP/SNMP monitoring,
flap-damped fault detection, correlation (root-cause suppression), adaptive
baselining, a live React dashboard, alerting, an AI RCA assistant, and chaos
testing / real-network validation.

Stack: FastAPI, PostgreSQL (+ TimescaleDB later), Redis, APScheduler (→
Celery only if needed past a few hundred devices), React + Vite, Recharts,
WebSockets, Docker Compose, NetworkX (topology), pysnmp, snmpsim/tc netem
(test lab).

We're building this step by step — one slice at a time, verified before
moving to the next. Phases 1-4 give a working, demoable system; 5-8 are what
make the project stand out.

## Phase 1-4: Core system (device registry → dashboard)

1. [x] **Skeleton** — repo scaffolding, `docker-compose.yml` (postgres, redis,
   backend, frontend), backend `/health`, frontend hello page that pings it.
2. [x] **Schema + CRUD** — SQLAlchemy models (devices, metrics, incidents,
   baselines stub), Alembic initial migration, `devices` router (full CRUD).
3. [x] **Probing module** — `probing/icmp.py` (icmplib), `probing/tcp.py`
   (asyncio connect), `ProbeResult` dataclass, unit tests (mocked
   icmplib, local TCP server), a debug `probe-now` endpoint to manually
   trigger a check and see the result.
4. [x] **Metrics persistence** — wire probe results into the `metrics` table
   via a manual trigger endpoint (no scheduler yet).
5. [x] **Seeding** — idempotent seed script: localhost, gateway (from
   `.env`), 1.1.1.1 / 8.8.8.8 (with TCP:443), run as part of backend startup.
6. [x] **Scheduler loop** — APScheduler polls all active devices on their
   `poll_interval_seconds`, writing metrics automatically.
7. [x] **Flap damping + rules** — pure functions (`flap_damping.py`,
   `rules.py`): asymmetric thresholds (3 fails → down, 5 successes → up),
   fully unit-tested in isolation before wiring in.
8. [x] **Incident lifecycle** — wire detection into the scheduler job,
   `incidents` router (list/ack/resolve), auto-resolve on recovery.
   Demo: disable a monitored path, watch an incident open then clear.
9. [x] **WebSocket push** — `ConnectionManager`, broadcast new metrics +
   incident events; verify with a manual WS client.
10. [x] **Frontend live dashboard** — REST hydration + `useWebSocket` hook +
    `DeviceList` / `DeviceStatusBadge` showing live up/down status.
11. [x] **Latency chart + incident panel** — Recharts latency trend,
    incident panel with ack/resolve actions wired to REST.
12. [x] **Polish pass 1** — CORS tightening, error/loading states, README
    with setup instructions.

## Phase 5: SNMP

13. [ ] **SNMP polling** — pysnmp integration: CPU/memory, `ifOperStatus`,
    `ifHCInOctets`/`ifHCOutOctets`, `ifInErrors`/`ifOutErrors`,
    `ifInDiscards`. Store as new `metrics` rows (extend `check_type`).
14. [ ] **Counter math** — rate derivation (`(now - prev) * 8 / dt`), 32-bit
    counter wraparound detection/correction, prefer 64-bit `ifHC*` counters.
15. [ ] **SNMP-driven rules** — rules 4-8 (`INTERFACE_FAILURE`,
    `CONGESTION`, `LINK_DEGRADATION`, `RESOURCE_EXHAUSTION`), plus a device
    `snmp_community`/credentials field and SNMP-enabled seed devices
    (e.g. local router if it exposes SNMP, or an `snmpsim`-simulated one).
16. [ ] **SNMP traps** — trap receiver for instant interface-down
    notification vs. waiting for the next poll cycle.

## Phase 6: Correlation engine

17. [ ] **Topology model** — `parent_id` on `devices` (or LLDP/CDP
    discovery later); build the dependency graph with NetworkX.
18. [ ] **Root-cause walk** — on failure, walk up toward the monitoring
    station; if an ancestor is also failing, mark this device's incident as
    a symptom, not a cause.
19. [ ] **Suppression + grace window** — one incident on the topmost failing
    node, children linked via `root_cause_incident_id`; hold new failures in
    a ~30s grace window before deciding, so simultaneous cascades resolve
    as a whole.
20. [ ] **Measure it** — induce a real failure (kill an upstream
    device/container), report alert count before vs. after correlation.

## Phase 7: Adaptive baselining

21. [ ] **Baseline computation** — populate the `baselines` table: per
    device, per hour-of-day/day-of-week, rolling window (~14 days) with
    exponential weighting; exclude periods covered by an open incident.
22. [ ] **Deviation alerting** — replace the static `latency_threshold_ms`
    rule with baseline comparison (e.g. beyond 3 stddev or above p95,
    sustained across several samples so a single spike doesn't fire).
23. [ ] **Measure it** — false-positive rate with static thresholds vs.
    baselines, same week of real data.

## Phase 8: Polish & validation

24. [ ] **Incident lifecycle extras** — MTTR / per-device availability
    reports, maintenance windows that suppress alerts.
25. [ ] **Alert channels** — severity-based escalation (dashboard only /
    dashboard+toast / dashboard+Telegram-Slack-email), deduplicated per
    incident not per poll cycle.
26. [ ] **AI RCA assistant** — feed an incident + correlated context +
    recent metric deltas to an LLM for a plain-language hypothesis and
    next steps; explanation layer only, never detection; label outputs as
    hypotheses.
27. [ ] **Test lab + chaos testing** — Docker/netns simulated devices,
    `snmpsim`, `tc netem` fault injection (delay/loss/down/service-kill/
    upstream-kill/flap), a chaos-test script that induces a failure live.
28. [ ] **Real deployment** — run on an actual network for 4+ weeks; report
    time-to-detect (median/p95), alerts before/after correlation, false
    positives static vs. adaptive, devices/sec + CPU cost, measured
    availability.
29. [ ] **Final polish pass** — topology graph view with failure overlay,
    availability report UI, `docker compose up` clean-machine check, seeded
    demo data, tests for damping/correlation/baselining pure functions,
    short results writeup in the README.

## Notes / decisions locked in

- Docker Compose for all services; plain Postgres now, TimescaleDB
  hypertables + retention policy added in phase 8 polish (or earlier if
  metrics volume demands it sooner).
- ICMP privilege: `cap_add: NET_RAW` on the backend container.
- Gateway IP not auto-detectable in-container — set `GATEWAY_IP` in `.env`
  (find via `ipconfig` on Windows).
- Rules before ML: correlation and baselining are rule/stats-based, not
  machine-learned. AI is confined to the RCA explanation layer.
- Full design rationale lives in the original spec; this file tracks
  step-by-step build progress and gets checked off as we go.
