import math, tempfile, time, unittest
from pathlib import Path
from observer.core import Rules, normalize, prediction, Tracker, R
from observer.server import demo_rows, retry_after, Service
from observer.store import Store

class TestCore(unittest.TestCase):
    def setUp(self):self.r=Rules();self.now=1000
    def row(self,x=-10000,y=500,track=90,height=1000,age=0,vr=0):
        return dict(hex='abc123',lat=self.r.lat+math.degrees(y/R),lon=self.r.lon+math.degrees(x/(R*math.cos(math.radians(self.r.lat)))),gs=100/.514444,track=track,alt_geom=(height+self.r.elevation_m)/.3048,geom_rate=vr,seen_pos=age,observer_category='passenger')
    def norm(self,**kw):return normalize(self.row(**kw),self.now)
    def test_cpa(self):
        p=prediction(self.norm(),self.r,self.now);self.assertAlmostEqual(p['eta_s'],100,places=1);self.assertAlmostEqual(p['cpa_m'],500,places=1);self.assertTrue(p['ready'])
    def test_miss(self):self.assertFalse(prediction(self.norm(y=2500),self.r,self.now)['qualifies'])
    def test_high(self):self.assertFalse(prediction(self.norm(height=9000),self.r,self.now)['qualifies'])
    def test_receding(self):self.assertIsNone(prediction(self.norm(track=270),self.r,self.now))
    def test_stale(self):self.assertIsNone(prediction(self.norm(age=16),self.r,self.now))
    def test_age(self):self.assertEqual(prediction(self.norm(age=5),self.r,self.now)['eta_s'],95)
    def test_long_eta(self):self.assertFalse(prediction(self.norm(x=-20000),self.r,self.now)['ready'])
    def test_descending(self):self.assertTrue(prediction(self.norm(height=2400,vr=-1000),self.r,self.now)['qualifies'])
    def test_invalid(self):
        for bad in [float('nan'),float('inf'),10**400,True,'52']:
            self.assertIsNone(normalize(dict(self.row(),lat=bad),self.now))
    def test_ground(self):self.assertIsNone(normalize(dict(self.row(),alt_baro='ground'),self.now))
    def test_unknown(self):self.assertEqual(normalize(dict(self.row(),observer_category='random'),self.now)['category'],'unknown')
    def test_confirm_duplicate_and_old(self):
        t=Tracker(self.r);a=self.norm();self.assertFalse(t.update([a],self.now)[0]['ready']);self.assertFalse(t.update([a],self.now+1)[0]['ready']);b=normalize(self.row(x=-9800),self.now+2);self.assertTrue(t.update([b],self.now+2)[0]['ready']);self.assertTrue(t.update([a],self.now+3)[0]['ready'])
    def test_turn_resets(self):
        t=Tracker(self.r);t.update([self.norm()],self.now);self.assertFalse(any(x['ready'] for x in t.update([normalize(self.row(track=270),self.now+2)],self.now+2)))
    def test_expiry(self):
        t=Tracker(self.r);t.update([self.norm()],self.now);self.assertEqual(t.update([],self.now+16),[])
    def test_rules(self):
        with self.assertRaises(ValueError):Rules(radius_m=float('nan')).validate()
    def test_retry_after(self):self.assertEqual(retry_after('inf'),60);self.assertEqual(retry_after('999999999'),86400);self.assertEqual(retry_after('-1'),2)

class TestStore(unittest.TestCase):
    def setUp(self):self.temp=tempfile.TemporaryDirectory();self.path=str(Path(self.temp.name)/'db');self.s=Store(self.path);self.p={'hex':'abc123','forecast_at':1100}
    def tearDown(self):self.s.db.close();self.temp.cleanup()
    def test_dedup_restart(self):
        self.assertIsNotNone(self.s.enqueue(self.p,1000,180,'demo'));self.s.db.close();self.s=Store(self.path);self.assertIsNone(self.s.enqueue(self.p,1002,180,'demo'));self.assertEqual(len(self.s.history()),1)
    def test_delivery_retry(self):
        self.s.enqueue(self.p,1000,180,'live');calls=[]
        def fail(p):calls.append(p['alert_id']);raise OSError()
        self.s.deliver(1000,fail);self.assertEqual(self.s.history()[0]['status'],'pending');self.s.deliver(1001,lambda p:calls.append(p['alert_id']));self.assertEqual(len(calls),1);self.s.deliver(1002,lambda p:calls.append(p['alert_id']));self.assertEqual(calls[0],calls[1]);self.assertEqual(self.s.history()[0]['status'],'sent')
    def test_expire(self):
        self.s.enqueue(self.p,1000,180,'live');self.s.deliver(1101,lambda p:self.fail('expired sent'));self.assertEqual(self.s.history()[0]['status'],'expired')
    def test_demo_never_sent(self):
        self.s.enqueue(self.p,1000,180,'demo');self.s.deliver(1001,lambda p:self.fail('demo sent'));self.assertEqual(self.s.history()[0]['status'],'demo')
    def test_cancel(self):
        i=self.s.enqueue(self.p,1000,180,'live');self.s.cancel(i);self.s.deliver(1001,lambda p:self.fail('cancelled sent'));self.assertEqual(self.s.history()[0]['status'],'cancelled')
if __name__=='__main__':unittest.main()
