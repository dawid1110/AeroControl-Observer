import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from pathlib import Path
from observer.v1.models import Alert, Prediction
from observer.v1.outbox import Outbox
from observer.v1.provider_budget import ProviderBudget
from observer.v1.migrations import VERSION

T=1800000000

def alert(event='a', ttl=60):
    now=datetime.fromtimestamp(T, timezone.utc)
    return Alert(event_id=event,encounter_id=event,aircraft_id='p',location_id='l',sector_id='s',recipient_id='r',stage='early',revision=0,created_at=now,expires_at=now+timedelta(seconds=ttl),prediction=Prediction(aircraft_id='p',location_id='l',sector_id='s',state='forecast',source_age_s=1))

class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'demo.db'
    def outbox(self):
        o=Outbox(self.path); self.addCleanup(o.close); return o
    def budget(self):
        b=ProviderBudget(self.path); self.addCleanup(b.close); return b
    def test_migrate_unversioned(self):
        with sqlite3.connect(self.path) as db:
            db.execute('CREATE TABLE v1_alerts(event_id TEXT PRIMARY KEY,encounter_id TEXT NOT NULL,stage TEXT NOT NULL,recipient_id TEXT NOT NULL,revision INTEGER NOT NULL,payload TEXT NOT NULL, UNIQUE(encounter_id,stage,recipient_id,revision))')
            db.execute("CREATE TABLE v1_outbox(event_id TEXT PRIMARY KEY REFERENCES v1_alerts(event_id),expires_at REAL NOT NULL,next_retry REAL NOT NULL,attempts INTEGER NOT NULL DEFAULT 0,status TEXT NOT NULL CHECK(status IN ('pending','expired','done')))")
            a=alert(); db.execute('INSERT INTO v1_alerts VALUES(?,?,?,?,?,?)',(a.event_id,a.encounter_id,a.stage,a.recipient_id,a.revision,a.model_dump_json()))
            db.execute("INSERT INTO v1_outbox VALUES(?,?,?,2,'pending')",('a',T+60,T))
        o=self.outbox(); self.assertEqual(o.db.execute('SELECT version FROM v1_schema_version').fetchone()[0],VERSION)
        self.assertEqual(o.claim(T).attempts,3)
    def test_claim_restart_fence(self):
        o=self.outbox(); o.enqueue(alert()); c=o.claim(T,5)
        other=self.outbox(); self.assertIsNone(other.claim(T+4)); self.assertEqual(other.due(T+4),[])
        c2=other.claim(T+5); self.assertNotEqual(c.token,c2.token); self.assertEqual(c2.attempts,2)
        self.assertFalse(o.ack('a',c.token,T+5)); self.assertTrue(other.ack('a',c2.token,T+6)); self.assertFalse(other.ack('a',c2.token,T+6)); self.assertIsNone(o.claim(T+7))
    def test_restart_after_claim(self):
        o=Outbox(self.path); o.enqueue(alert()); c=o.claim(T,5); o.close()
        other=self.outbox(); self.assertIsNone(other.claim(T+4)); c2=other.claim(T+5)
        self.assertEqual(c2.attempts,2); self.assertFalse(other.retry('a',c.token,T+5,1))
        self.assertTrue(other.ack('a',c2.token,T+6))
    def test_retry_expiry(self):
        o=self.outbox(); o.enqueue(alert(ttl=10)); c=o.claim(T,5)
        self.assertTrue(o.retry('a',c.token,T+1,3)); self.assertIsNone(o.claim(T+3)); c2=o.claim(T+4,30)
        self.assertEqual(c2.lease_until,T+10); self.assertFalse(o.ack('a',c2.token,T+10)); self.assertEqual(o.db.execute('SELECT status FROM v1_outbox').fetchone()[0],'expired')
    def test_concurrent_claim(self):
        o=self.outbox(); o.enqueue(alert())
        def claim(_):
            q=Outbox(self.path)
            try:return q.claim(T)
            finally:q.close()
        with ThreadPoolExecutor(max_workers=8) as pool: results=list(pool.map(claim,range(8)))
        self.assertEqual(sum(r is not None for r in results),1)
    def test_migration_rollback(self):
        from observer.v1.migrations import migrate
        o=self.outbox()
        o.db.execute('UPDATE v1_schema_version SET version=2')
        o.db.execute('DROP TABLE v1_provider_requests')
        # Force failure on create provider_state; version must remain 2.
        with self.assertRaises(sqlite3.OperationalError): migrate(o.db)
        self.assertEqual(o.db.execute('SELECT version FROM v1_schema_version').fetchone()[0],2)
        self.assertFalse(o.db.in_transaction)
    def test_future_version_rejected(self):
        o=self.outbox(); o.db.execute('UPDATE v1_schema_version SET version=99')
        with self.assertRaises(RuntimeError): Outbox(self.path)
    def test_budget_global_and_restart(self):
        b=self.budget(); b.configure('p',1,2)
        self.assertTrue(b.reserve('p',T).granted)
        other=self.budget(); self.assertEqual(other.reserve('p',T).reason,'interval'); self.assertTrue(other.reserve('p',T+1).granted)
        self.assertEqual(b.reserve('p',T+2).reason,'quota'); self.assertTrue(other.reserve('p',T+86400).granted)
    def test_backoff_and_clock(self):
        b=self.budget(); b.configure('p',1); b.backoff('p',T,20); b.backoff('p',T+1,1)
        self.assertEqual(b.reserve('p',T-1).reason,'clock_regression'); self.assertEqual(b.reserve('p',T+2).retry_at,T+20)
        b.configure('p',1,1); self.assertTrue(b.reserve('p',T+20).granted)
    def test_budget_concurrent(self):
        b=self.budget(); b.configure('p',1,10)
        def reserve(_):
            q=ProviderBudget(self.path)
            try:return q.reserve('p',T).granted
            finally:q.close()
        with ThreadPoolExecutor(max_workers=8) as pool: results=list(pool.map(reserve,range(8)))
        self.assertEqual(sum(results),1)
    def test_quota_reconfigure(self):
        b=self.budget(); b.configure('p',1,4)
        for i in range(4):self.assertTrue(b.reserve('p',T+i).granted)
        b.configure('p',1,2); self.assertEqual(b.reserve('p',T+4).retry_at,T+2+86400)
