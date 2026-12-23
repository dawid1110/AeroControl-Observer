// Subset of contracts/v1 schemas consumed by this architecture shell.
export type Aircraft = {id:string;callsign?:string|null;type_code?:string|null;registration?:string|null;operator?:string|null;lat:number;lon:number;altitude_m?:number|null;alt_ref:string;speed_mps?:number|null;track_deg?:number|null;observed_at:string;source:string};
export type Sector={id:string;start_deg:number;end_deg:number;full_circle:boolean;max_distance_m:number};
export type Location={id:string;name:string;kind:string;fix:{lat:number;lon:number;source:string;observed_at:string;accuracy_m:number};sectors:Sector[]};
export type Prediction={aircraft_id:string;location_id:string;sector_id:string;state:string;entry_at?:string|null;exit_at?:string|null;bearing_deg?:number|null;elevation_deg?:number|null;cpa_m?:number|null;slant_m?:number|null;source_age_s:number};
export type Snapshot={schema_version:1;mode:'demo';stream_id:string;sequence:number;generated_at:string;aircraft:Aircraft[];locations:Location[];predictions:Prediction[]};
type Obj=Record<string,unknown>;
const obj=(x:unknown):x is Obj=>typeof x==='object'&&x!==null&&!Array.isArray(x);
const str=(x:unknown):x is string=>typeof x==='string'&&x.length>0;
const num=(x:unknown):x is number=>typeof x==='number'&&Number.isFinite(x);
const seq=(x:unknown):x is number=>num(x)&&Number.isSafeInteger(x)&&x>=0;
const date=(x:unknown):x is string=>str(x)&&/(Z|[+-]\d\d:\d\d)$/.test(x)&&Number.isFinite(Date.parse(x));
const optNum=(x:unknown)=>x==null||num(x);
const optStr=(x:unknown)=>x==null||typeof x==='string';
const coords=(x:Obj)=>num(x.lat)&&Math.abs(x.lat)<=90&&num(x.lon)&&Math.abs(x.lon)<=180;
const deg=(x:unknown)=>num(x)&&x>=0&&x<360;
function aircraft(x:unknown):x is Aircraft{return obj(x)&&str(x.id)&&coords(x)&&date(x.observed_at)&&str(x.source)&&str(x.alt_ref)&&optNum(x.altitude_m)&&optNum(x.speed_mps)&&(x.track_deg==null||deg(x.track_deg))&&optStr(x.callsign)&&optStr(x.type_code)&&optStr(x.registration)&&optStr(x.operator);}
function location(x:unknown):x is Location{return obj(x)&&str(x.id)&&str(x.name)&&str(x.kind)&&obj(x.fix)&&coords(x.fix)&&str(x.fix.source)&&date(x.fix.observed_at)&&num(x.fix.accuracy_m)&&Array.isArray(x.sectors)&&x.sectors.every(s=>obj(s)&&str(s.id)&&deg(s.start_deg)&&deg(s.end_deg)&&typeof s.full_circle==='boolean'&&num(s.max_distance_m)&&s.max_distance_m>0);}
function prediction(x:unknown):x is Prediction{return obj(x)&&str(x.aircraft_id)&&str(x.location_id)&&str(x.sector_id)&&['forecast','in_sector','invalid','unknown'].includes(String(x.state))&&num(x.source_age_s)&&(x.entry_at==null||date(x.entry_at))&&(x.exit_at==null||date(x.exit_at))&&optNum(x.bearing_deg)&&optNum(x.elevation_deg)&&optNum(x.cpa_m)&&optNum(x.slant_m);}
function header(x:Obj){return x.schema_version===1&&x.mode==='demo'&&str(x.stream_id)&&seq(x.sequence);}
function unique(items:{id:string}[]){return new Set(items.map(a=>a.id)).size===items.length;}
export function applyMessage(previous:Snapshot|null, message:unknown):Snapshot {
  if(!obj(message)||!obj(message.data)||!header(message.data))throw Error('Nieobsługiwany kontrakt DEMO');
  const d=message.data;
  if(message.type==='snapshot'){
    if(!date(d.generated_at)||!Array.isArray(d.aircraft)||!d.aircraft.every(aircraft)||!unique(d.aircraft)||!Array.isArray(d.locations)||!d.locations.every(location)||!unique(d.locations)||!Array.isArray(d.predictions)||!d.predictions.every(prediction))throw Error('Niepoprawny snapshot');
    return d as Snapshot;
  }
  if(message.type!=='delta'||!previous||d.stream_id!==previous.stream_id||d.base_sequence!==previous.sequence||d.sequence!==previous.sequence+1||!Array.isArray(d.upsert)||!d.upsert.every(aircraft)||!unique(d.upsert)||!Array.isArray(d.remove)||!d.remove.every(str)||d.upsert.some(a=>d.remove instanceof Array&&d.remove.includes(a.id)))throw Error('Utrata synchronizacji');
  const byId=new Map(previous.aircraft.map(a=>[a.id,a]));
  for(const id of d.remove)byId.delete(id);
  for(const a of d.upsert){const old=byId.get(a.id);if(old&&Date.parse(a.observed_at)<Date.parse(old.observed_at))throw Error('Nieaktualna pozycja');byId.set(a.id,a);}
  // Delta v1 carries aircraft only. Never preserve predictions after a position change.
  return {...previous,sequence:d.sequence as number,aircraft:[...byId.values()],predictions:[]};
}
export function project(lat:number,lon:number,center:{lat:number;lon:number}){const R=6371000, rad=Math.PI/180;const dlat=(lat-center.lat)*rad,dlon=((lon-center.lon+540)%360-180)*rad;return {x:R*dlon*Math.cos(center.lat*rad),y:R*dlat};}
export function ageSeconds(t:string,now:number){return Math.max(0,(now-Date.parse(t))/1000);}
