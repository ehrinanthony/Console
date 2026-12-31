from playwright.sync_api import sync_playwright
from pathlib import Path
from PIL import Image
import tempfile
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True,args=['--mute-audio'])
    page=browser.new_page()
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((Path(__file__).resolve().parent/'Tape Lab.html').as_uri())
    page.set_default_timeout(4000)
    for w,h in [(1920,1080),(1366,768),(390,844)]:
        page.set_viewport_size(dict(width=w,height=h))
        assert page.evaluate('document.body.scrollWidth<=innerWidth')
        print(w,page.locator('h1').inner_text(),errors)
        fp=Path(tempfile.gettempdir())/f'tape-lab-{w}.png'
        page.screenshot(path=fp)
        im=Image.open(fp)
        im.thumbnail((830,540))
        im.save(fp)
    page.set_viewport_size(dict(width=1920,height=1080))
    page.click('#play')
    page.wait_for_function('voices.length===3')
    page.click('#dry')
    assert page.evaluate('dry')
    page.click('#physical')
    assert page.evaluate('physical&&!dry')
    page.click('#wet')
    for b in page.locator('nav button').all():
        b.click()
        assert b.inner_text()==page.locator('h1').inner_text()
        for option in page.locator('#config option').all():
            val=option.get_attribute('value')
            if page.locator('#config').is_visible():page.select_option('#config',val)
            page.wait_for_function('key=>[key,key+"_physical"].every(k=>cache[k] && Math.abs(cache[k].duration-6)<.001)',arg=val)
    page.click('#play')
    assert not errors,errors
    print('Passed',page.evaluate('Object.keys(cache).length'),'decoded audio files')
    browser.close()
