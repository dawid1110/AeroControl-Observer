"""Durable DEMO outbox. No network sender; leases fence stale workers."""
from dataclasses import dataclass
from math import isfinite
from uuid import uuid4
from .models import Alert
from .migrations import connect, transaction


def positive(value, name, allow_zero=False):
    if not isfinite(value) or value < 0 or (value == 0 and not allow_zero):
        raise ValueError(f'invalid {name}')


@dataclass(frozen=True)
class Claim:
    event_id: str
    token: str
    alert: Alert
    attempts: int
    lease_until: float


class Outbox:
    def __init__(self, path):
        self.db = connect(path)

    def enqueue(self, alert: Alert):
        if alert.expires_at <= alert.created_at:
            raise ValueError('expiry must follow creation')
        with transaction(self.db):
            cur = self.db.execute('''INSERT INTO v1_alerts VALUES(?,?,?,?,?,?)
                ON CONFLICT(encounter_id,stage,recipient_id,revision) DO NOTHING''',
                (alert.event_id,alert.encounter_id,alert.stage,alert.recipient_id,
                 alert.revision,alert.model_dump_json()))
            if cur.rowcount == 0:
                return False
            self.db.execute('INSERT INTO v1_outbox(event_id,expires_at,next_retry,status) VALUES(?,?,?,?)',
                (alert.event_id,alert.expires_at.timestamp(),alert.created_at.timestamp(),'pending'))
            return True

    def _expire(self, now):
        self.db.execute("UPDATE v1_outbox SET status='expired',lease_token=NULL,lease_until=NULL WHERE status='pending' AND expires_at<=?",(now,))

    def due(self, now):
        positive(now, 'now', True)
        with transaction(self.db):
            self._expire(now)
            return self.db.execute("SELECT event_id FROM v1_outbox WHERE status='pending' AND next_retry<=? AND (lease_until IS NULL OR lease_until<=?) ORDER BY next_retry,event_id",(now,now)).fetchall()

    def claim(self, now, lease_s=15):
        positive(now, 'now', True); positive(lease_s, 'lease')
        with transaction(self.db):
            self._expire(now)
            row = self.db.execute('''SELECT o.event_id,o.expires_at,o.attempts,a.payload
                FROM v1_outbox o JOIN v1_alerts a USING(event_id)
                WHERE o.status='pending' AND o.next_retry<=? AND (o.lease_until IS NULL OR o.lease_until<=?)
                ORDER BY o.next_retry,o.event_id LIMIT 1''',(now,now)).fetchone()
            if row is None:
                return None
            event_id, expiry, attempts, payload = row
            token = uuid4().hex
            until = min(expiry, now+lease_s)
            self.db.execute('UPDATE v1_outbox SET lease_token=?,lease_until=?,attempts=attempts+1 WHERE event_id=?',(token,until,event_id))
            return Claim(event_id,token,Alert.model_validate_json(payload),attempts+1,until)

    def ack(self, event_id, token, now):
        positive(now, 'now', True)
        with transaction(self.db):
            self._expire(now)
            return self.db.execute("UPDATE v1_outbox SET status='done',lease_token=NULL,lease_until=NULL WHERE event_id=? AND status='pending' AND lease_token=? AND lease_until>?",(event_id,token,now)).rowcount == 1

    def retry(self, event_id, token, now, delay_s):
        positive(now, 'now', True); positive(delay_s,'delay')
        with transaction(self.db):
            self._expire(now)
            return self.db.execute('''UPDATE v1_outbox SET next_retry=?,lease_token=NULL,lease_until=NULL
                WHERE event_id=? AND status='pending' AND lease_token=? AND lease_until>?''',
                (now+delay_s,event_id,token,now)).rowcount == 1

    def close(self):
        self.db.close()
