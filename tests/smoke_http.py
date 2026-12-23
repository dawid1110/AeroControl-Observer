"""Actual loopback HTTP smoke, no external traffic."""
import json,os,subprocess,tempfile,time,urllib.request,urllib.error,sys,socket
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    env=dict(os.environ);env.pop('OBSERVER_PASSWORD',None);env.pop('OBSERVER_LIVE_APPROVED',None)
    p=subprocess.Popen([sys.executable,'-m','observer.server','--port',str(port),'--config',str(Path(d)/'missing.json'),'--db',str(Path(d)/'obs.db')],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    try:
        base=f'http://127.0.0.1:{port}';deadline=time.monotonic()+12
        while time.monotonic()<deadline:
            try:
                with urllib.request.urlopen(base+'/api/status',timeout=1) as r:s=json.load(r)
                if s['history'] and s['source']=='ok':break
            except OSError:pass
            time.sleep(.2)
        else:raise AssertionError('demo did not reach alert state')
        assert s['mode']=='demo' and s['tracked']==5 and s['delivery']=='demo: no outbound calls' and all(a['status']=='demo' for a in s['history']),s
        with urllib.request.urlopen(base,timeout=2) as r:assert 'AeroControl' in r.read().decode() and r.headers['X-Content-Type-Options']=='nosniff'
        print('PASS: HTTP dashboard, status, five synthetic tracks, durable demo alerts, no outbound delivery')
    finally:p.terminate();p.wait(timeout=5)
    cfg=Path(d)/'live.json';cfg.write_text('{"mode":"live"}')
    r=subprocess.run([sys.executable,'-m','observer.server','--config',str(cfg),'--db',str(Path(d)/'live.db')],env=env,capture_output=True,text=True,timeout=5)
    assert r.returncode!=0 and 'LIVE HOLD' in r.stderr
    print('PASS: LIVE blocked without explicit configuration and approval')
