# OBS-ARCH-001 – partial architecture candidate
Base: original development-bootstrap ZIP, manifest verified locally. No access to remote repository, no commit or PR created. No agent delegated.

Implemented: additive Pydantic contracts and JSON Schema, FastAPI local DEMO health/snapshot and synthetic two-message WebSocket stream, isolated transactional outbox enqueue/expiry, ownership proposal and ADRs. Existing legacy server unchanged. CI updated to install direct dependencies.

Local Python 3.13.5: 32/32 unit/contract tests PASS (28 baseline + 4 new); FastAPI test client uses ASGI in-process, not real WebSocket network; existing loopback HTTP DEMO, LIVE guard and simulated HA HTTP passed. See adjacent test log.

NOT RUN: GitHub CI 3.11/3.12, frontend build (not implemented), CVE and transitive lockfile verification, real WS transport, device tests, real ADS-B, actual HA, Proxmox, Desmond QA. Remaining architecture work: full contracts and validation, versioned migrations, retry/claim/ACK, central rate limiter, frontend and design system, real stream integration. All OBS-01–15 remain open; no acceptance implied. See FOUNDATION.md.

Decision: NO-GO for parallel integration, LIVE and release. Continue architecture work on feature/architecture. No main/develop merge yet.
