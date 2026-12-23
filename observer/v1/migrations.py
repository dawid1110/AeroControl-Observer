"""Versioned, transactional migrations for the isolated v1 DEMO database."""
from contextlib import contextmanager
import sqlite3

VERSION = 3

@contextmanager
def transaction(db):
    db.execute('BEGIN IMMEDIATE')
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise


def connect(path):
    db = sqlite3.connect(path, timeout=5, isolation_level=None)
    try:
        db.execute('PRAGMA busy_timeout=5000')
        db.execute('PRAGMA journal_mode=WAL')
        db.execute('PRAGMA synchronous=FULL')
        db.execute('PRAGMA foreign_keys=ON')
        migrate(db)
        return db
    except BaseException:
        db.close()
        raise


def migrate(db):
    with transaction(db):
        db.execute('CREATE TABLE IF NOT EXISTS v1_schema_version(id INTEGER PRIMARY KEY CHECK(id=1), version INTEGER NOT NULL)')
        row = db.execute('SELECT version FROM v1_schema_version WHERE id=1').fetchone()
        version = row[0] if row else 0
        if not 0 <= version <= VERSION:
            raise RuntimeError(f'Unsupported v1 schema version: {version}')
        if version < 1:
            # Compatible with the unversioned schema in candidate 2.
            db.execute('''CREATE TABLE IF NOT EXISTS v1_alerts(
                event_id TEXT PRIMARY KEY, encounter_id TEXT NOT NULL,
                stage TEXT NOT NULL, recipient_id TEXT NOT NULL,
                revision INTEGER NOT NULL, payload TEXT NOT NULL,
                UNIQUE(encounter_id,stage,recipient_id,revision))''')
            db.execute('''CREATE TABLE IF NOT EXISTS v1_outbox(
                event_id TEXT PRIMARY KEY REFERENCES v1_alerts(event_id),
                expires_at REAL NOT NULL, next_retry REAL NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL CHECK(status IN ('pending','expired','done')))''')
        if version < 2:
            db.execute('ALTER TABLE v1_outbox ADD COLUMN lease_token TEXT')
            db.execute('ALTER TABLE v1_outbox ADD COLUMN lease_until REAL')
            db.execute('CREATE INDEX v1_outbox_due ON v1_outbox(status,next_retry,expires_at)')
        if version < 3:
            db.execute('''CREATE TABLE v1_provider_state(
                provider TEXT PRIMARY KEY, min_interval REAL NOT NULL,
                daily_limit INTEGER, blocked_until REAL NOT NULL DEFAULT 0,
                last_seen REAL NOT NULL DEFAULT 0, last_granted REAL)''')
            db.execute('''CREATE TABLE v1_provider_requests(
                id INTEGER PRIMARY KEY, provider TEXT NOT NULL REFERENCES v1_provider_state(provider),
                granted_at REAL NOT NULL)''')
            db.execute('CREATE INDEX v1_provider_window ON v1_provider_requests(provider,granted_at)')
        db.execute('INSERT INTO v1_schema_version VALUES(1,?) ON CONFLICT(id) DO UPDATE SET version=excluded.version',(VERSION,))
