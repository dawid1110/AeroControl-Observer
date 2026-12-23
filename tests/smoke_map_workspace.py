"""Chromium with ASGI bridge; tile network is deliberately mocked, not a live-provider test."""
from pathlib import Path
import tempfile, json, base64
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
from observer.v1.app import create_app
ROOT=Path(__file__).resolve().parents[1]
# Valid single pixel PNG as deterministic response, not real map imagery.
TILE=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=')
with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d))) as client, sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 for w,h in [(1366,768),(768,1024),(390,844)]:
  page=b.new_page(viewport={'width':w,'height':h});errors=[];tile_urls=[];page.set_default_timeout(5000)
  page.on('pageerror',lambda e: errors.append(str(e)));page.on('dialog',lambda d:d.accept())
  def tile(route):
   tile_urls.append(route.request.url);route.fulfill(status=200,content_type='image/png',body=TILE)
  page.route('https://tile.openstreetmap.org/**',tile)
  def bridge(path,method,body):
   resp=client.request(method,path,content=body,headers={'content-type':'application/json'});return {'status':resp.status_code,'body':resp.text}
  page.expose_function('bridge',bridge)
  html=(ROOT/'observer/v1/observer_demo.html').read_text().replace('<link rel="stylesheet" href="/local-assets/sector-editor.css">','<style>'+(ROOT/'observer/v1/local_assets/sector-editor.css').read_text()+'</style>').replace('<script src="/local-assets/sector-editor.js"></script>','<script>'+(ROOT/'observer/v1/local_assets/sector-editor.js').read_text()+'</script>')
  html=html.replace('<script>', '<script>window.fetch=async (path,options={})=>{let r=await window.bridge(path,options.method||"GET",options.body||null);return {ok:r.status>=200&&r.status<300,status:r.status,json:async()=>JSON.parse(r.body),text:async()=>r.body}};</script><script>',1)
  page.set_content(html);page.wait_for_selector('#planes button');assert page.locator('#flightPopup').is_hidden();assert page.evaluate('document.documentElement.scrollHeight <= innerHeight && document.documentElement.scrollWidth <= innerWidth');assert page.locator('#mapStage').bounding_box()['height']>240
  assert page.locator('#planes').bounding_box()['y'] < page.locator('#mapStage').bounding_box()['y']
  assert not tile_urls
  page.locator('#planes button').first.click();assert page.locator('#flightPopup').is_visible();assert page.locator('#detail h3').count()>0
  page.locator('#closeFlight').click();page.wait_for_timeout(2200);assert page.locator('#flightPopup').is_hidden()
  page.locator('#range').select_option('10');page.locator('#radar [data-kind=radar] circle').last.click();assert page.locator('#flightPopup').is_visible();page.keyboard.press('Escape');assert page.locator('#flightPopup').is_hidden()
  if w in (1366,390):page.screenshot(path=f'/mnt/data/Observer-Map-Workspace-{w}.png')
  print("map click",w,flush=True);page.locator('#mapToggle').click();print("clicked",flush=True);page.wait_for_function("document.querySelectorAll('#radarTiles img').length>0");page.wait_for_timeout(500)
  print("tiles",len(tile_urls),flush=True);assert page.locator('#radarAttribution').is_visible();assert tile_urls and all(u.startswith('https://tile.openstreetmap.org/') for u in tile_urls)
  before=page.locator('#radarTiles img').first.get_attribute('src');page.locator('#range').select_option('5');after=page.locator('#radarTiles img').first.get_attribute('src');assert before!=after
  assert page.evaluate('(()=>{const loc={fix:{lat:52.3,lon:21.1}},m=mapGeometry(loc,10000,800,400),p=m.project(52.3,21.1),n=m.destination(0,10000),e=m.destination(90,10000);return p[0]===400&&p[1]===200&&Math.abs(n[0]-400)<.001&&n[1]<200&&e[0]>400&&Math.abs(e[1]-200)<2})()')
  page.locator('#mapToggle').click();assert page.locator('#radarTiles img').count()==0
  page.locator('nav button[data-tab="zones"]').click();page.wait_for_selector('#zoneSvg circle[data-handle="range"]');page.locator('nav button[data-tab="radarPage"]').click();assert page.locator('#radar').is_visible();assert not errors,errors
  print(f'PASS {w}x{h}: viewport, top list, floating panel and close, marker selection, tile requests (mock), zoom/projection, navigation');page.close()
 b.close()
