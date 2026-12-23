"""Shared persistent reservation budget. No actual provider requests."""
from dataclasses import dataclass
from math import isfinite
from .migrations import connect, transaction

DAY = 86400

@dataclass(frozen=True)
class Decision:
    granted: bool
    retry_at: float
    reason: str


class ProviderBudget:
    def __init__(self,path):
        self.db = connect(path)

    def configure(self, provider, min_interval, daily_limit=None):
        if not provider or not isfinite(min_interval) or min_interval <= 0:
            raise ValueError('provider and positive interval required')
        if daily_limit is not None and (type(daily_limit) is not int or daily_limit <= 0):
            raise ValueError('daily_limit must be positive integer')
        with transaction(self.db):
            # Do not reset historic reservations or backoff when reconfigured.
            self.db.execute('''INSERT INTO v1_provider_state(provider,min_interval,daily_limit) VALUES(?,?,?)
                ON CONFLICT(provider) DO UPDATE SET min_interval=excluded.min_interval,daily_limit=excluded.daily_limit''',
                (provider,min_interval,daily_limit))

    def reserve(self, provider, now):
        if not isfinite(now) or now < 0:
            raise ValueError('invalid timestamp')
        with transaction(self.db):
            row = self.db.execute('SELECT min_interval,daily_limit,blocked_until,last_seen,last_granted FROM v1_provider_state WHERE provider=?',(provider,)).fetchone()
            if row is None:
                raise KeyError(provider)
            interval, limit, blocked, seen, last = row
            if now < seen:
                return Decision(False,seen,'clock_regression')
            self.db.execute('UPDATE v1_provider_state SET last_seen=? WHERE provider=?',(now,provider))
            self.db.execute('DELETE FROM v1_provider_requests WHERE provider=? AND granted_at<=?',(provider,now-DAY))
            earliest = blocked
            reason = 'backoff'
            if last is not None and last+interval > earliest:
                earliest, reason = last+interval, 'interval'
            if limit is not None:
                count = self.db.execute('SELECT count(*) FROM v1_provider_requests WHERE provider=?',(provider,)).fetchone()[0]
                if count >= limit:
                    oldest = self.db.execute('SELECT granted_at FROM v1_provider_requests WHERE provider=? ORDER BY granted_at,id LIMIT 1 OFFSET ?',(provider,count-limit)).fetchone()[0]
                    if oldest+DAY > earliest:
                        earliest, reason = oldest+DAY, 'quota'
            if now < earliest:
                return Decision(False,earliest,reason)
            self.db.execute('INSERT INTO v1_provider_requests(provider,granted_at) VALUES(?,?)',(provider,now))
            self.db.execute('UPDATE v1_provider_state SET last_granted=? WHERE provider=?',(now,provider))
            return Decision(True,now,'granted')

    def backoff(self, provider, now, retry_after_s):
        if not isfinite(now) or now < 0 or not isfinite(retry_after_s) or retry_after_s <= 0 or not isfinite(now+retry_after_s):
            raise ValueError('invalid backoff')
        with transaction(self.db):
            cur = self.db.execute('''UPDATE v1_provider_state SET
                blocked_until=max(blocked_until,max(last_seen,?)+?),last_seen=max(last_seen,?) WHERE provider=?''',
                (now,retry_after_s,now,provider))
            if cur.rowcount != 1:
                raise KeyError(provider)

    def close(self):
        self.db.close()
