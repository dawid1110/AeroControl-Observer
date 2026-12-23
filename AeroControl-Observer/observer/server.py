import os,json,time,math,threading,urllib.request,urllib.error,email.utils,base64,hmac,sqlite3
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from .core import Rules,Tracker,normalize,num,R
from .store import Store
from . import __version__
ROOT=Path(__file__).parent

def demo_rows(t,r):
    out=[]
    for i,(speed,offset,heading,height) in enumerate([(105,450,90,900),(95,-1300,90,1550),(120,3500,90,1000),(230,600,90,9000),(85,-700,0,1100)]):
        x=-18000+speed*((t+i*41)%360);y=offset
        if heading==0:x,y=offset,x
        out.append(dict(hex=f'~{i+1:06x}',flight=f'DEMO{i+1:02}',t=['B789','A320','B738','B77W','E190'][i],lat=r.lat+math.degrees(y/R),lon=r.lon+math.degrees(x/(R*math.cos(math.radians(r.lat)))),gs=speed/.514444,track=heading,alt_geom=(height+r.elevation_m)/.3048,geom_rate=0,seen_pos=0,observer_category=['widebody','passenger','passenger','cargo','passenger'][i]))
    return out

def request_json(url,timeout=5,headers=None,data=None):
    # No ambient proxy; no automatic redirects with credentials.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*a,**kw): return None
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    with opener.open(urllib.request.Request(url,headers=headers or {},data=data),timeout=timeout) as response:
        raw=response.read(5_000_001)
        if len(raw)>5_000_000: raise ValueError('response too large')
        return json.loads(raw)

def retry_after(value):
    try: delay=float(value)
    except (ValueError,TypeError):
        try: delay=email.utils.parsedate_to_datetime(value).timestamp()-time.time()
        except Exception: delay=60
    return min(86400,max(2,delay)) if math.isfinite(delay) else 60

class Service:
    def __init__(self,r,path,mode='demo',ha_url='',ha_token='',ha_service='',catalog=None):
        self.r=r;self.path=path;self.mode=mode;self.ha_url=ha_url;self.ha_token=ha_token;self.ha_service=ha_service;self.catalog=catalog or {};self.tracker=Tracker(r);self.start=time.time();self.lock=threading.Lock();self.stop=threading.Event();self.state={'version':__version__,'mode':mode,'source':'waiting','last_success':None,'predictions':[],'history':[],'tracked':0,'archive':'waiting','delivery':'waiting','rules':{'radius_m':r.radius_m,'max_agl_m':r.max_agl_m,'lead_s':r.lead_s}}; self.store=Store(path);self.delivery_store=Store(path)
    def publish(self,**kwargs):
        with self.lock:self.state.update(kwargs)
    def snapshot(self):
        with self.lock:return dict(self.state)
    def collect(self):
        delay=0;failures=0
        while not self.stop.is_set():
            now=time.time();raw=[];clock=None
            try:
                if self.mode=='demo':raw=demo_rows(now-self.start+80,self.r)
                else:
                    body=request_json(f'https://opendata.adsb.fi/api/v3/lat/{self.r.lat}/lon/{self.r.lon}/dist/30',headers={'User-Agent':'AeroControl-Observer/0.1 personal'})
                    raw=body.get('aircraft',body.get('ac'));clock=num(body.get('now'),1,1e15)
                    if clock and clock>1e11:clock/=1000
                    if clock is not None and abs(clock-time.time())>60:raise ValueError('source clock stale')
                    if not isinstance(raw,list):raise ValueError('invalid payload')
                now=time.time();failures=0;delay=2
                rows=[]
                for row in raw:
                    if isinstance(row,dict) and self.mode=='live':
                        entry=self.catalog.get(str(row.get('hex','')).lower(),{});row=dict(row,observer_category=entry.get('category','unknown'),t=entry.get('type',row.get('t','—')))
                    a=normalize(row,now,clock)
                    if a:rows.append(a)
                p=self.tracker.update(rows,now);self.publish(source='ok',last_success=now,predictions=p,tracked=len(self.tracker.tracks))
                try:
                    ready={x['hex']:x for x in p if x['ready']}
                    # Cancel unsent predictions invalidated by fresher observation or missing source.
                    for ident,old in self.store.pending():
                        if old['hex'] in self.tracker.tracks and not any(x['hex']==old['hex'] and x['qualifies'] for x in p):self.store.cancel(ident)
                    for x in ready.values():self.store.enqueue(x,now,self.r.cooldown_s,self.mode)
                    self.store.prune(now);self.publish(archive='ok',history=self.store.history())
                except (sqlite3.Error,OSError):self.publish(archive='error')
            except Exception as exc:
                failures+=1;delay=min(300,2**min(failures+1,8));status='error'
                if isinstance(exc,urllib.error.HTTPError) and exc.code==429:delay=retry_after(exc.headers.get('Retry-After'));status='rate_limited'
                self.tracker.update([],time.time());self.publish(source=status,predictions=[],tracked=0)
            self.stop.wait(delay)
    def send(self,p):
        # Home Assistant notification tag makes retries replace the same visible notification.
        msg=f"{p['callsign']} · {p['type']} | za ok. {max(0,round(p['forecast_at']-time.time()))} s · {round(p['cpa_m'])} m poziomo · ok. {round(p['height_m'])} m nad poziomem domu"
        data=json.dumps({'title':'AeroControl Observer — przewidywany przelot','message':msg,'data':{'tag':p['alert_id']}}).encode()
        request_json(self.ha_url.rstrip('/')+'/api/services/notify/'+self.ha_service,timeout=4,headers={'Authorization':'Bearer '+self.ha_token,'Content-Type':'application/json'},data=data)
    def deliver(self):
        while not self.stop.is_set():
            if self.mode=='live':
                try:
                    state=self.snapshot();ready={p['hex']:p for p in state['predictions'] if p['ready']}
                    if state['source']=='ok' and time.time()-(state['last_success'] or 0)<=self.r.max_age_s:
                        def safe_send(p):
                            if p['hex'] not in ready:raise ValueError('stale forecast')
                            self.send(dict(ready[p['hex']],alert_id=p['alert_id']))
                        self.delivery_store.deliver(time.time(),safe_send);self.publish(delivery='active')
                    else:self.publish(delivery='paused: stale feed')
                except (sqlite3.Error,OSError):self.publish(delivery='error')
            else:self.publish(delivery='demo: no outbound calls')
            self.stop.wait(1)
    def run(self):
        for f in (self.collect,self.deliver):threading.Thread(target=f,daemon=True).start()

def main():
    import argparse,re,ipaddress
    p=argparse.ArgumentParser();p.add_argument('--config',default='config.json');p.add_argument('--port',type=int,default=8091);p.add_argument('--host',default='127.0.0.1');p.add_argument('--db',default='data/observer.db');args=p.parse_args()
    config=json.loads(Path(args.config).read_text()) if Path(args.config).exists() else {};mode=config.get('mode','demo')
    if mode not in ('demo','live'):raise SystemExit('invalid mode')
    if not ipaddress.ip_address(args.host).is_loopback:raise SystemExit('Loopback only; use SSH tunnel or private VPN gateway after QA')
    r=Rules(**config.get('rules',{})).validate();password=os.getenv('OBSERVER_PASSWORD','');token=os.getenv('HA_TOKEN','');ha_url=os.getenv('HA_URL','');ha_service=os.getenv('HA_NOTIFY_SERVICE','')
    if mode=='live':
        if os.getenv('OBSERVER_LIVE_APPROVED')!='YES' or not all(k in config.get('rules',{}) for k in ('lat','lon','elevation_m')) or len(password)<16 or not token or not ha_url.startswith(('http://','https://')) or not re.fullmatch(r'[a-z0-9_]+',ha_service):raise SystemExit('LIVE HOLD: explicit approval, own coordinates/elevation, password and HA settings required')
    catalog=config.get('catalog',{});Path(args.db).parent.mkdir(parents=True,exist_ok=True);svc=Service(r,args.db,mode,ha_url,token,ha_service,catalog);svc.run()
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if password:
                expect='Basic '+base64.b64encode(('observer:'+password).encode()).decode();actual=self.headers.get('Authorization','')
                if not hmac.compare_digest(actual.encode(),expect.encode()):self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="Observer"');self.end_headers();return
            if self.path=='/api/status':body=json.dumps(svc.snapshot(),allow_nan=False).encode();mime='application/json'
            elif self.path=='/':body=(ROOT/'dashboard.html').read_bytes();mime='text/html; charset=utf-8'
            else:self.send_error(404);return
            self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY');self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src data:");self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        def log_message(self,*a):pass
    print(f'Observer {__version__} {mode} http://{args.host}:{args.port}',flush=True)
    try:ThreadingHTTPServer((args.host,args.port),Handler).serve_forever()
    finally:svc.stop.set()
if __name__=='__main__':main()
