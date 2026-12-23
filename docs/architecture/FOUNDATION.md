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
