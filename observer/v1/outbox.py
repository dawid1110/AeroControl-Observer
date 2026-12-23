"""Separate DEMO schema; no outbound delivery and no legacy DB migration yet."""
import sqlite3
from .models import Alert

class Outbox:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=5)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.execute('PRAGMA foreign_keys=ON')
        with self.db:
            self.db.execute('''CREATE TABLE IF NOT EXISTS v1_alerts(
                event_id TEXT PRIMARY KEY, encounter_id TEXT NOT NULL,
                stage TEXT NOT NULL, recipient_id TEXT NOT NULL,
                revision INTEGER NOT NULL, payload TEXT NOT NULL,
                UNIQUE(encounter_id,stage,recipient_id,revision))''')
            self.db.execute('''CREATE TABLE IF NOT EXISTS v1_outbox(
                event_id TEXT PRIMARY KEY REFERENCES v1_alerts(event_id),
                expires_at REAL NOT NULL, next_retry REAL NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL CHECK(status IN ('pending','expired','done')))''')

    def enqueue(self, alert: Alert):
        if alert.expires_at <= alert.created_at:
            raise ValueError('expiry must follow creation')
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            cur = self.db.execute('''INSERT INTO v1_alerts VALUES(?,?,?,?,?,?)
                ON CONFLICT(encounter_id,stage,recipient_id,revision) DO NOTHING''',
                (alert.event_id,alert.encounter_id,alert.stage,alert.recipient_id,
                 alert.revision,alert.model_dump_json()))
            if cur.rowcount == 0:
                return False
            self.db.execute('INSERT INTO v1_outbox(event_id,expires_at,next_retry,status) VALUES(?,?,?,?)',
                (alert.event_id,alert.expires_at.timestamp(),alert.created_at.timestamp(),'pending'))
            return True

    def due(self, now):
        with self.db:
            self.db.execute("UPDATE v1_outbox SET status='expired' WHERE status='pending' AND expires_at<=?",(now,))
            return self.db.execute("SELECT event_id FROM v1_outbox WHERE status='pending' AND next_retry<=? ORDER BY next_retry,event_id",(now,)).fetchall()

    def close(self):
        self.db.close()
