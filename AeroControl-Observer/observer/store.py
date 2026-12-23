import sqlite3,json,uuid
class Store:
    def __init__(self,path):
        self.db=sqlite3.connect(path,timeout=5,check_same_thread=False)
        self.db.execute('PRAGMA journal_mode=WAL');self.db.execute('PRAGMA synchronous=FULL')
        self.db.executescript('''CREATE TABLE IF NOT EXISTS alerts(id TEXT PRIMARY KEY, hex TEXT NOT NULL, created REAL NOT NULL, expires REAL NOT NULL, payload TEXT NOT NULL, status TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, next_retry REAL NOT NULL); CREATE INDEX IF NOT EXISTS alert_hex ON alerts(hex,created); CREATE INDEX IF NOT EXISTS alert_pending ON alerts(status,next_retry);''')
        self.db.commit()
    def enqueue(self,p,now,cooldown,mode):
        # Single worker; durable suppression across restart. In one SQLite transaction.
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            if self.db.execute('SELECT 1 FROM alerts WHERE hex=? AND created>? LIMIT 1',(p['hex'],now-cooldown)).fetchone(): return None
            ident=str(uuid.uuid4()); payload=dict(p,alert_id=ident,mode=mode)
            self.db.execute('INSERT INTO alerts VALUES(?,?,?,?,?,?,0,?)',(ident,p['hex'],now,p['forecast_at'],json.dumps(payload),'pending' if mode=='live' else 'demo',now))
            return ident
    def deliver(self,now,send):
        with self.db: self.db.execute("UPDATE alerts SET status='expired' WHERE status='pending' AND expires<=?",(now,))
        for ident,payload,attempts,expires in self.db.execute("SELECT id,payload,attempts,expires FROM alerts WHERE status='pending' AND next_retry<=? ORDER BY created LIMIT 10",(now,)).fetchall():
            try: send(json.loads(payload)); status='sent'; nxt=now
            except Exception: status='pending'; nxt=now+min(30,2**min(attempts+1,5))
            with self.db: self.db.execute('UPDATE alerts SET status=?,attempts=?,next_retry=? WHERE id=?',(status,attempts+1,nxt,ident))
    def cancel(self,ident):
        with self.db: self.db.execute("UPDATE alerts SET status='cancelled' WHERE id=? AND status='pending'",(ident,))
    def pending(self): return [(i,json.loads(p)) for i,p in self.db.execute("SELECT id,payload FROM alerts WHERE status='pending'")]
    def history(self,limit=50):
        return [dict(json.loads(p),status=s,created=t,attempts=a) for p,s,t,a in self.db.execute('SELECT payload,status,created,attempts FROM alerts ORDER BY created DESC LIMIT ?',(limit,))]
    def prune(self,now):
        with self.db: self.db.execute("DELETE FROM alerts WHERE created<? AND status!='pending'",(now-90*86400,))
