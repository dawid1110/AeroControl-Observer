# OBS-UI-MAP-001 — map-first DEMO workspace

Base: Observer UI Location Editor patch. Changes only to the DEMO HTML, no API or dependency changes. Full viewport radar with a horizontally scrollable aircraft strip above it; contextual floating detail panel closed by default, selectable via list or map marker, dismissible by close or Escape. Explicit automatic observation mode remains supported. Fullscreen, range, search, observation recording, alert drawer, settings and navigation remain available. On narrow viewports the inspector overlays the bottom of the map and scrolls independently.

Optional OSM raster layer: visible area only, no prefetch, browser caching, attribution and report link. Explicit consent before enabling; enabling Follow Me disables the external layer until explicitly enabled again. Coordinates of viewed area are shared with tile service. Geodesic sectors/rings and aircraft use a common Web Mercator projection; zoom recalculates both tiles and overlay. Raster tiles are a DEMO solution, not final MapLibre integration or satellite layer. Dense aircraft may overlap at large ranges; use the list or zoom in. No map panning in this version (observer centered). 

## Evidence
- Python unittest discovery: 65/65 PASS.
- Chromium via ASGI bridge: 1366x768, 768x1024, 390x844 PASS. No whole-page scrolling, traffic strip above map, opening/closing detail, marker click, layer toggle, zoom, projection sanity and settings navigation.
- Tile network mocked (single pixel PNG); actual OSM availability, rendering of real map imagery, actual Codespaces proxy, physical touch input and LIVE not tested. No claim of production readiness.
- Backend unchanged; prior address search and sector editor retained. No actual user address used.
