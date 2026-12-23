from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':1366,'height':768})
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content((Path(__file__).resolve().parents[1]/'design/observer-concept.html').read_text())
    assert page.locator('#name').inner_text()=='Boeing 787-9'
    old=page.locator('#eta').inner_text();page.click('#advance');assert '+15 s' in page.locator('#status').inner_text()
    page.locator('#aircraftList button').nth(1).click();assert page.locator('#name').inner_text()=='Airbus A320'
    page.click('#reset');assert page.locator('#eta').inner_text()==old
    old=page.locator('#sector').get_attribute('d');page.locator('#direction').focus();page.keyboard.press('ArrowLeft');assert page.locator('#sector').get_attribute('d')!=old
    for w in (360,768,1366):
        page.set_viewport_size({'width':w,'height':800});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not errors,errors
    browser.close();print('PASS: Chromium set_content UI concept; selection, advance, reset, direction, 360/768/1366 px no horizontal overflow; no JS exceptions')
