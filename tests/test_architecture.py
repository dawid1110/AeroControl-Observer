import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from fastapi.testclient import TestClient
from pydantic import ValidationError
from observer.v1.app import create_app
from observer.v1.models import Fix, Alert, Prediction
from observer.v1.outbox import Outbox

class ArchitectureTests(unittest.TestCase):
    def test_health(self):
        with TestClient(create_app()) as c:
            self.assertEqual(c.get('/api/v1/health').json()['live_enabled'],False)
            self.assertEqual(c.get('/api/v1/snapshot').json()['mode'],'demo')
            self.assertIn('Snapshot',c.get('/openapi.json').json()['components']['schemas'])

    def test_stream_and_reconnect(self):
        with TestClient(create_app()) as c:
            with c.websocket_connect('/api/v1/stream') as ws:
                s=ws.receive_json(); d=ws.receive_json()
                self.assertEqual(s['type'],'snapshot')
                self.assertEqual(d['data']['base_sequence'],s['data']['sequence'])
                self.assertEqual(d['data']['stream_id'],s['data']['stream_id'])
            with c.websocket_connect('/api/v1/stream') as ws:
                s2=ws.receive_json()
                self.assertNotEqual(s2['data']['stream_id'],s['data']['stream_id'])
                self.assertEqual(s2['data']['sequence'],0)

    def test_fix_validation(self):
        with self.assertRaises(ValidationError):
            Fix(lat=91,lon=0,accuracy_m=10,observed_at=datetime.now(timezone.utc),source='gps')
        with self.assertRaises(ValidationError):
            Fix(lat=0,lon=0,accuracy_m=10,observed_at=datetime.now(),source='gps')

    def test_outbox_atomic_dedup_restart_expiry(self):
        now=datetime.now(timezone.utc)
        alert=Alert(event_id='a',encounter_id='e',aircraft_id='p',location_id='l',sector_id='s',recipient_id='r',stage='early',revision=0,created_at=now,expires_at=now+timedelta(seconds=30),prediction=Prediction(aircraft_id='p',location_id='l',sector_id='s',state='forecast',source_age_s=1))
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'db'; o=Outbox(path)
            self.assertTrue(o.enqueue(alert))
            self.assertFalse(o.enqueue(alert.model_copy(update={'event_id':'b'})))
            o.close(); o=Outbox(path)
            self.assertEqual(o.due(now.timestamp()),[('a',)])
            self.assertEqual(o.due(now.timestamp()+31),[])
            # Force a failure in the second insert; first insert must roll back.
            o.db.execute("CREATE TRIGGER fail_outbox BEFORE INSERT ON v1_outbox BEGIN SELECT RAISE(ABORT,'forced'); END")
            with self.assertRaises(Exception):
                o.enqueue(alert.model_copy(update={'event_id':'c','encounter_id':'e2'}))
            self.assertEqual(o.db.execute("SELECT COUNT(*) FROM v1_alerts WHERE event_id='c'").fetchone()[0],0)
            o.close()
