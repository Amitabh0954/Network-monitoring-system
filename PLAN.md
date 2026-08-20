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

13. [x] **SNMP polling** — pysnmp integration: `ifOperStatus`,
    `ifHCInOctets`/`ifHCOutOctets` (64-bit), `ifInErrors`/`ifOutErrors`,
    `ifInDiscards`, plus best-effort CPU (`hrProcessorLoad`, nullable —
    memory left as a documented gap, see note below). Stored as new
    `metrics` rows with `check_type="snmp"`.
14. [x] **Counter math** — pure `compute_rate_bps()` (`detection/counters.py`,
    8 unit tests): rate derivation, 32/64-bit wraparound correction, treats a
    real counter reset (delta still negative after correction) as "no
    reading" rather than a bogus spike.
15. [x] **SNMP-driven rules** — `INTERFACE_FAILURE`, `CONGESTION`,
    `LINK_DEGRADATION` (error/discard deltas since last poll),
    `RESOURCE_EXHAUSTION` (CPU only — see note), each a pure function with
    unit tests. Device gained `snmp_community`/`snmp_port`/
    `link_capacity_bps`. Test target: an `snmpsim` container in
    `docker-compose.yml`, seeded as "SNMP Test Device" — verified live:
    real counters increasing, bandwidth rate computed correctly across
    samples, and a genuine `LINK_DEGRADATION` incident opened from its
    (deliberately noisy) simulated error counters.
16. [ ] **SNMP traps** — trap receiver for instant interface-down
    notification vs. waiting for the next poll cycle. *(Deferred — polling
    only for now.)*

    **Known gap:** memory usage (`hrStorage*` table walk) isn't
    implemented — `RESOURCE_EXHAUSTION` currently fires on CPU only.
    `cpu_pct` is also `None` on devices/simulators that don't expose
    `hrProcessorLoad` (confirmed on the `snmpsim` test target).

## Phase 6: Correlation engine

17. [x] **Topology model** — `devices.parent_id` (self-referential FK);
    `correlation/topology.py` builds the dependency graph with NetworkX
    (edges parent → child).
18. [x] **Root-cause walk** — `find_root_cause()` (pure, 10 unit tests):
    given the graph + the current set of failing devices, walks ancestors
    to find the topmost failing one; returns `None` when the device itself
    is the root cause. Covers cascades, siblings, unrelated failures, and
    multi-level chains.
19. [x] **Suppression + grace window** — `incidents.root_cause_incident_id`
    links a suppressed child incident to its root's incident row. A 30s
    grace window (`correlation_state_service.py`, Redis-backed
    `down_since`/`failing_devices`) holds a new DEVICE_DOWN decision so
    sibling failures have time to surface before root-cause is decided; if
    the ancestor's own incident hasn't opened yet, the child's linkage is
    deferred and self-corrects on the next poll once it has (observed live
    — see below).
20. [x] **Measure it** — demo topology seeded specifically to allow a real,
    inducible cascade without extra infrastructure: `SNMP Test Device`
    (the "switch") plus two leaf devices, all three ICMP-pinging the same
    `snmpsim` container via Docker network aliases
    (`sim-leaf-a`/`sim-leaf-b`). Stopping that one container fails all
    three devices at once.

    **Measured result:** `docker compose stop snmpsim` → 3 raw DEVICE_DOWN
    incidents opened, but `GET /incidents/correlation-stats` showed only 1
    counted as a top-level alert (`root_cause_alert_count`) with the other
    2 correctly suppressed as children of the switch's incident
    (`suppressed_count: 2` — a 3-alerts-to-1 reduction on the induced
    failure, out of 7 total active incidents including background noise
    from the public DNS targets). `docker compose start snmpsim` → all
    three auto-resolved within one flap-damping recovery window (~50s),
    still correctly linked to their root cause after resolving.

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
