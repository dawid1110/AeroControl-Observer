"""Local-only DEMO API scaffold, not the production collector."""
import asyncio
from datetime import datetime, timezone
from uuid import uuid4
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from .models import Aircraft, Snapshot, Delta

def now():
    return datetime.now(timezone.utc)

def fixture(offset=0):
    return Aircraft(id='demo-001', callsign='DEMO01', type_code='B789',
                    lat=52.0 + offset * 0.001, lon=21.0, altitude_m=1500,
                    alt_ref='msl', speed_mps=80, track_deg=0,
                    observed_at=now(), source='synthetic')

def create_app():
    app = FastAPI(title='Observer architecture DEMO', version='1.0-contract')
    stream_id = str(uuid4())
    # REST and WebSocket initial snapshots represent the same immutable DEMO fixture.
    initial = Snapshot(stream_id=stream_id, sequence=0, generated_at=now(), aircraft=[fixture()])

    @app.get('/api/v1/health')
    def health():
        return {'mode':'demo', 'live_enabled':False, 'outbound_enabled':False, 'status':'ok'}

    @app.get('/api/v1/snapshot', response_model=Snapshot)
    def snapshot():
        return initial

    @app.websocket('/api/v1/stream')
    async def stream(ws: WebSocket):
        await ws.accept()
        # This synthetic stream is scoped to the connection; reconnect resets it.
        # Distinct id avoids sequence reuse across connections.
        sid = str(uuid4())
        snap = initial.model_copy(update={'stream_id':sid})
        try:
            await ws.send_json({'type':'snapshot','data':snap.model_dump(mode='json')})
            delta = Delta(stream_id=sid, base_sequence=0, sequence=1, upsert=[fixture(1)])
            await ws.send_json({'type':'delta','data':delta.model_dump(mode='json')})
            while True:
                await ws.receive_text()
        except WebSocketDisconnect:
            pass
    return app

app = create_app()
