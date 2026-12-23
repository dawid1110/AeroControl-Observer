import {useEffect,useState} from 'react';
import {applyMessage} from './stream.ts';
import type {Snapshot} from './stream.ts';
export function useStream(){const [data,setData]=useState<Snapshot|null>(null);const [status,setStatus]=useState<'connecting'|'connected'|'offline'>('connecting');const [reason,setReason]=useState('');
useEffect(()=>{let stopped=false,socket:WebSocket|undefined,timer:ReturnType<typeof setTimeout>|undefined,watch:ReturnType<typeof setTimeout>|undefined,delay=1000;
function connect(){if(stopped)return;setStatus('connecting');let state:Snapshot|null=null;const url=new URL('/api/v1/stream',window.location.href);url.protocol=url.protocol==='https:'?'wss:':'ws:';socket=new WebSocket(url);const current=socket;watch=setTimeout(()=>{if(!state)current.close(4000,'snapshot timeout');},10000);
current.onmessage=e=>{if(stopped||socket!==current)return;try{state=applyMessage(state,JSON.parse(e.data));setData(state);setStatus('connected');setReason('');delay=1000;if(watch)clearTimeout(watch);}catch(err){state=null;setReason(err instanceof Error?err.message:'Błąd danych');current.close(4001,'resync');}};
current.onerror=()=>{if(!stopped)current.close();};current.onclose=()=>{if(stopped||socket!==current)return;if(watch)clearTimeout(watch);setStatus('offline');timer=setTimeout(connect,delay);delay=Math.min(30000,delay*2);};}
connect();return()=>{stopped=true;if(timer)clearTimeout(timer);if(watch)clearTimeout(watch);socket?.close();};},[]);return {data,status,reason};}
