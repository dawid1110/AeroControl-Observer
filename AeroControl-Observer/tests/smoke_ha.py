"""Real loopback HTTP transport, simulated HA endpoint, no real notification."""
import tempfile,threading,time,json
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
from observer.server import Service
from observer.core import Rules
calls=[]
class FakeHA(BaseHTTPRequestHandler):
    def do_POST(self):
        calls.append((self.path,self.headers.get('Authorization'),json.loads(self.rfile.read(int(self.headers['Content-Length'])))))
        self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(b'[]')
    def log_message(self,*a):pass
with tempfile.TemporaryDirectory() as d:
    server=HTTPServer(('127.0.0.1',0),FakeHA);threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        s=Service(Rules(),str(Path(d)/'obs.db'),ha_url=f'http://127.0.0.1:{server.server_port}',ha_token='fake-test-token',ha_service='mobile_app_test')
        s.send(dict(callsign='DEMO01',type='B789',forecast_at=time.time()+90,cpa_m=450,height_m=900,alert_id='unique-test-tag'))
        assert calls[0][0]=='/api/services/notify/mobile_app_test' and calls[0][1]=='Bearer fake-test-token' and calls[0][2]['data']['tag']=='unique-test-tag'
        print('PASS: HA HTTP POST to simulated endpoint; stable notification tag and authorization header')
    finally:server.shutdown();server.server_close();s.store.db.close();s.delivery_store.db.close()
