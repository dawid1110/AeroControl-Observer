# OBS-ARCH-001 — candidate 2 (frontend foundation)

Base: Observer-OBS-ARCH-001-partial.zip, original SHA256SUMS verified. Remote GitHub branch not inspected. No agents invoked. Package includes whole source tree to overlay on feature/architecture. Existing backend and tests unchanged.

Implemented: React/TypeScript/Vite source, CSS responsive tokens, light/dark toggle, accessible selectable SVG radar, range selection, aircraft detail/list, stale and DEMO banners, client-side stream validation and sequential delta merge, reconnect with bounded backoff; CI Node 22 build/test/audit job. No GPS, maps, real prediction, notifications or PWA implemented. No external traffic or LIVE enabled by the code. No user location included.

Local evidence: 32 Python tests passed on Python 3.13.5, existing HTTP and simulated HA smoke tests passed. 5 dependency-free Node tests passed on Node 22.16.0 and strict tsc typecheck of stream.ts passed. See adjacent logs. npm registry DNS EAI_AGAIN prevented dependency installation, creation of a verified lockfile and full React/Vite build. Full TSX typecheck, browser rendering, actual WS transport, device tests, GitHub matrix, and npm/Python CVE audit NOT RUN. Direct npm ranges are provisional until lockfile and audit pass. CI intentionally requires committed lockfile. No security assurance given. See frontend/README.md.

Decision: architecture still partial; NO-GO for merge, parallel integration, LIVE and release. Remaining: full build and UI smoke, contract completeness (including updated predictions and stale state semantics), migrations and outbox claim/retry/ACK, provider rate limiter, dependency locks and audit. All OBS-01..15 remain not accepted.
