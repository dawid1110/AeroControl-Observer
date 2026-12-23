"""Pure prediction and ADS-B normalisation, independent of transport/storage."""
from dataclasses import dataclass, asdict
import math, re
R=6371008.8

def num(v, lo, hi):
    if isinstance(v,bool) or not isinstance(v,(int,float)): return None
    try: v=float(v)
    except (OverflowError,ValueError): return None
    return v if math.isfinite(v) and lo<=v<=hi else None

def enu(lat,lon,home_lat,home_lon):
    # Local tangent approximation: intended for <=50 km around observer.
    return (math.radians((lon-home_lon+180)%360-180)*R*math.cos(math.radians(home_lat)), math.radians(lat-home_lat)*R)

@dataclass(frozen=True)
class Rules:
    lat: float=52.0
    lon: float=21.0
    elevation_m: float=100
    radius_m: float=2000
    max_agl_m: float=2000
    lead_s: float=120
    max_age_s: float=15
    min_samples: int=2
    cooldown_s: float=180
    horizon_s: float=300
    include_unknown: bool=True
    categories: tuple=('passenger','cargo','widebody','rare','unknown')
    def validate(self):
        for k,lo,hi in [('lat',-85,85),('lon',-180,180),('elevation_m',-500,5000),('radius_m',100,10000),('max_agl_m',100,15000),('lead_s',15,300),('max_age_s',2,60),('cooldown_s',30,3600),('horizon_s',30,600),('min_samples',2,5)]:
            if num(getattr(self,k),lo,hi) is None: raise ValueError(f'invalid {k}')
        if not isinstance(self.min_samples,int) or self.horizon_s<self.lead_s: raise ValueError('invalid prediction rules')
        if not isinstance(self.include_unknown,bool) or not isinstance(self.categories,(list,tuple)) or any(x not in ('passenger','cargo','widebody','rare','general','unknown') for x in self.categories): raise ValueError('invalid categories')
        return self

def normalize(row, received, source_clock=None):
    if not isinstance(row,dict): return None
    ident=row.get('hex'); age=num(row.get('seen_pos'),0,120)
    if not isinstance(ident,str) or not re.fullmatch(r'~?[a-fA-F0-9]{6}',ident) or age is None: return None
    lat=num(row.get('lat'),-90,90); lon=num(row.get('lon'),-180,180)
    speed=num(row.get('gs'),0,1200); track=num(row.get('track'),0,360)
    if None in (lat,lon,speed,track) or row.get('alt_baro')=='ground': return None
    geo=num(row.get('alt_geom'),-2000,65000); baro=num(row.get('alt_baro'),-2000,65000)
    alt=geo if geo is not None else baro
    if alt is None: return None
    clock=source_clock if source_clock is not None else received
    vr=num(row.get('geom_rate' if geo is not None else 'baro_rate'),-12000,12000)
    kind=row.get('observer_category','unknown')
    if kind not in ('passenger','cargo','widebody','rare','general'): kind='unknown'
    # No guessing category from callsign or ICAO hex. Optional local catalog supplies it.
    return dict(hex=ident.lower(),callsign=str(row.get('flight') or ident).strip()[:16],type=str(row.get('t') or '—')[:12],lat=lat,lon=lon,speed_mps=speed*0.514444,track=track%360,alt_m=alt*0.3048,alt_ref='geometric' if geo is not None else 'barometric',vertical_mps=vr*0.00508 if vr is not None else None,observed_at=clock-age,category=kind)

def prediction(a,r,now):
    age=now-a['observed_at']
    if age< -2 or age>r.max_age_s or a['speed_mps']<12: return None
    age=max(age,0); x,y=enu(a['lat'],a['lon'],r.lat,r.lon)
    if math.hypot(x,y)>50000: return None
    rad=math.radians(a['track']); vx=a['speed_mps']*math.sin(rad); vy=a['speed_mps']*math.cos(rad)
    x+=vx*age; y+=vy*age
    t=-(x*vx+y*vy)/(vx*vx+vy*vy)
    # Already inside the zone: permit a late alert only while moving toward CPA.
    if t<0 or t>r.horizon_s: return None
    d=math.hypot(x+vx*t,y+vy*t)
    # Estimated height above configured HOME ground, not terrain under the aircraft.
    agl=a['alt_m']+(a['vertical_mps'] or 0)*(age+t)-r.elevation_m
    if agl<0: return None
    qualifies=d<=r.radius_m and agl<=r.max_agl_m and (a['category'] in r.categories and (a['category']!='unknown' or r.include_unknown))
    return dict(hex=a['hex'],callsign=a['callsign'],type=a['type'],category=a['category'],eta_s=round(t,1),cpa_m=round(d,1),height_m=round(agl,1),alt_ref=a['alt_ref'],vertical_known=a['vertical_mps'] is not None,age_s=round(age,1),x=round(x,1),y=round(y,1),cpa_x=round(x+vx*t,1),cpa_y=round(y+vy*t,1),track=a['track'],qualifies=qualifies,ready=qualifies and t<=r.lead_s,forecast_at=now+t)

class Tracker:
    def __init__(self,r): self.r=r;self.tracks={}
    def update(self,rows,now):
        for a in rows:
            if a is None: continue
            old=self.tracks.get(a['hex']); p=prediction(a,self.r,now)
            if old and a['observed_at']<=old['a']['observed_at']+0.001: continue
            good=bool(p and p['qualifies']); count=1 if good else 0
            if good and old and old['count'] and a['observed_at']-old['a']['observed_at']<=self.r.max_age_s:
                delta=abs((a['track']-old['a']['track']+180)%360-180)
                prior=old['p']
                if prior and delta<=20 and abs(p['forecast_at']-prior['forecast_at'])<=30 and abs(p['cpa_m']-prior['cpa_m'])<=max(500,self.r.radius_m/2): count=old['count']+1
            self.tracks[a['hex']]={'a':a,'p':p,'count':count}
        self.tracks={k:v for k,v in self.tracks.items() if now-v['a']['observed_at']<=self.r.max_age_s}
        out=[]
        for v in self.tracks.values():
            p=prediction(v['a'],self.r,now)
            if p:
                p['samples']=v['count'];p['ready']=p['ready'] and v['count']>=self.r.min_samples
                out.append(p)
        return sorted(out,key=lambda p:p['eta_s'])
