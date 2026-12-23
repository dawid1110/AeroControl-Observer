from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content((Path(__file__).resolve().parents[1]/'AeroControl-Observer-DEMO.html').read_text());page.wait_for_selector('#incomingList .flight');assert page.locator('#tracked').inner_text()=='5';assert int(page.locator('#alerts').inner_text())>0;page.locator('#advance').click();page.locator('#zoom').click();assert page.locator('#zoom').inner_text()=='Zasięg: 5 km';assert not errors,errors;assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');browser.close();print('PASS: offline Chromium, mobile viewport, alert list, zoom and advance, no JS exceptions')
