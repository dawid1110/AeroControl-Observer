# Observer frontend — architecture DEMO

Node 22.12+ (recommended: current Node 22 LTS), local Python backend. Initial package-lock.json must be generated in an environment that can access npm and committed before CI. The direct dependency ranges intentionally allow patch upgrades; the committed lockfile determines installed versions. No package install or React build was possible in the authoring environment (DNS EAI_AGAIN). CI rejects a missing lockfile and high/critical npm audit findings; review any findings, do not disable the gate.

From the repository root:

```sh
python -m pip install -r requirements-architecture.txt
python -m uvicorn observer.v1.app:app --host 127.0.0.1 --port 8092
```

In another terminal:

```sh
cd frontend
npm install --package-lock-only
npm ci
npm test
npm run build
npm run dev
```

Local browser: http://127.0.0.1:5173. Vite proxies `/api` HTTP/WS to loopback backend. No public port or remote access is authorized. In Codespaces, keep any forwarded ports private; do not expose this dev server. The backend sends a finite synthetic snapshot/delta sequence. UI freshness uses observed_at, not a connection indicator. WebSocket reconnect uses bounded backoff and discards invalid deltas, and never treats LIVE as supported. Radar is a local equirectangular approximation, not aviation navigation. It does not show real aircraft, maps, notifications or real GPS yet. The UI is a foundation, not a complete dashboard or PWA.
