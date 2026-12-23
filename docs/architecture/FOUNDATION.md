# OBS-ARCH-001 – foundation, partial implementation
Status: DEMO only; architecture candidate, not approved for parallel merge or release.

## Ownership proposal
| Owner | Exclusive paths |
|---|---|
| Architect | observer/v1/models.py, observer/v1/app.py, docs/architecture, contracts |
| Flight Data | observer/v1/flight_data/ |
| Prediction | observer/v1/prediction/ |
| Location | observer/v1/location/ |
| UX/UI | frontend/src/ui/, frontend/src/radar/ |
| PWA | frontend/src/pwa/, frontend/public/, observer/v1/notifications/ |
| Weather | observer/v1/weather/ |
| Spotting | observer/v1/spotting/ |
| DevOps | deploy/, .github/workflows/ (coordinate with Architect) |
| QA | independent branch/report; no production edits |
Shared files require Architect review; per-module tests live in distinct test files.

## ADR-001: separate versioned API
Keep the standard-library legacy DEMO operational; new FastAPI scaffold is additive.
Local start: `python -m uvicorn observer.v1.app:app --host 127.0.0.1 --port 8092`.
No configuration can activate LIVE in this scaffold; no outbound traffic is implemented.
REST GET /api/v1/health, GET /api/v1/snapshot, GET /openapi.json.
WS /api/v1/stream: initial snapshot, then delta, with a connection-local stream_id;
reject mismatched stream_id or base_sequence in clients and reconnect for full snapshot.
This is a fixed synthetic two-message fixture, not a continuous live stream.
All wire times are offset-aware; normalize to UTC in production adapters. SI units.
JSON schema generated from Pydantic; OpenAPI includes HTTP routes, not WS messages.

## ADR-002: SQLite transactional outbox
DEMO tables v1_alerts and v1_outbox; single writer, foreign keys, WAL, FULL sync.
Event + outbox commit atomically. Duplicate encounter/stage/recipient/revision suppressed.
TTL expiry durable. A forced insert failure is tested. Claim leases, retries, migration
version tracking, overlapping encounter dedup and delivery ACK remain OPEN. No exactly-once claim.
Keep separate database paths for DEMO and future LIVE; never point this at user data.

## ADR-003: PWA frontend boundary
React/TypeScript/Vite, MapLibre 2D and Web Push are target technology, not implemented here.
Client consumes generated contracts; initial snapshot then sequential deltas, reconnect
on gap. Three layouts (phone/tablet/desktop), keyboard/touch, dark/light, reduced motion.
UI design reference: design/observer-concept.html. No network imagery without license review.
Follow Me requires fresh timestamp + accuracy and background feed beyond PWA where needed.

## Open gates
Real frontend build and lockfile, Python 3.11/3.12 matrix, dependency audit, contract review,
migration/retry/ACK, shared rate limiter, actual feature modules, device tests, Proxmox,
independent Desmond QA. No production rollout or LIVE. All OBS-01..15 remain not accepted.

## ADR-003 addendum: frontend architecture candidate 2
React shell source, local-only Vite proxy, core TypeScript snapshot/delta validator, immutable aircraft merge, reconnect hook, radar SVG, responsive design tokens and theme switch implemented. The client validates the subset of wire fields it uses; full schema parity/code generation remains open. On deltas prediction data is cleared rather than showing potentially obsolete predictions because Delta v1 does not carry updated predictions. Stale source timestamps are labeled. No new LIVE or outbound path, no map provider, no PWA/Push, no GPS. Ownership: frontend/src/stream.ts and useStream.ts shared Architect; frontend/src/ui and radar UX/UI; frontend/src/main.tsx shared shell. No full build or browser validation until dependencies install. See frontend/README.md.

## ADR-004: persistence and provider budget (candidate 3)
Isolated DEMO schema v3 adds transactional migrations, expiring claim leases, fenced ACK and retry, and a shared persisted rolling-window provider reservation budget. See `docs/reports/OBS-ARCH-001-candidate3.md` for exact semantics and limitations. The prior open gates for these primitives are partially addressed; real sender/collector integration, overlap handling and production crash/restore tests remain open. One SQLite database per environment; no network calls. Architect owns migrations, outbox and provider_budget; notification and flight-data workstreams use their public methods rather than editing their tables. No frontend or dependency changes in this patch.
