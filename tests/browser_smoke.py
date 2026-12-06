"""Check view changes, map controls, deep links and the static directory on mobile and desktop."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

def main():
    screenshots=ROOT/'browser-checks'
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(ROOT/'dist',Path(tmp)/'sightlines')
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=tmp))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        base=f'http://127.0.0.1:{server.server_port}/sightlines/'
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch()
                for width,height in [(1280,850),(390,844),(320,720)]:
                    page=browser.new_page(viewport={'width':width,'height':height})
                    errors=[]
                    page.on('pageerror',lambda error: errors.append(str(error)))
                    page.goto(base)
                    page.locator('path.active').wait_for()
                    assert page.locator('#name').inner_text()=='Charleson Seawall'
                    assert page.locator('.tip').count()==1
                    assert page.locator('#profile').bounding_box()['y'] < height
                    assert page.locator('#visibility').inner_text()=='View clear'
                    page.locator('#trig summary').click()
                    expect(page.locator('#tri-angle')).to_contain_text('8.53° above')
                    expect(page.locator('#edge-work')).to_contain_text('87 m')
                    page.locator('#math-floors').press('End')
                    assert page.locator('#floors').input_value()=='60'
                    page.locator('#math-distance').press('ArrowRight')
                    assert page.locator('#distance').input_value()=='510'
                    expect(page.locator('#edge-work')).to_contain_text('88.5 m')
                    page.locator('#math-distance').press('ArrowLeft')
                    assert page.url.endswith('#trig')
                    page.reload()
                    expect(page.locator('#angle-work')).to_be_visible()
                    page.locator('#trig summary').click()
                    page.locator('#fit-tower').click()
                    assert page.locator('#floors').input_value()=='28'
                    page.locator('#floors').press('ArrowRight')
                    assert page.locator('#visibility').inner_text()=='View blocked'
                    page.reload()
                    page.locator('#play').wait_for()
                    assert page.locator('#floors').input_value()=='29'
                    page.get_by_role('button',name='Halifax',exact=True).click()
                    assert page.locator('#landmark').inner_text().endswith('Ship’s mast')
                    page.locator('#profile').scroll_into_view_if_needed()
                    page.locator('#trig summary').click()
                    expect(page.locator('#tri-angle')).to_contain_text('5.88° below')
                    expect(page.locator('#edge-explanation')).to_contain_text('far edge')
                    expect(page.locator('#edge-work')).to_contain_text('−0.103')
                    page.locator('#profile').scroll_into_view_if_needed()
                    grip=page.locator('#roof-grip circle').bounding_box()
                    page.mouse.move(grip['x']+grip['width']/2,grip['y']+grip['height']/2)
                    page.mouse.down()
                    page.mouse.move(grip['x']+40,grip['y']-36,steps=8)
                    page.mouse.up()
                    assert int(page.locator('#floors').input_value())>23
                    assert int(page.locator('#distance').input_value())>360
                    page.locator('#city-map').click()
                    page.locator('path.active').wait_for()
                    assert page.locator('#city').input_value()=='halifax'
                    assert not page.locator('#play').is_visible()
                    page.goto(base)
                    page.locator('path.active').wait_for()
                    assert 'City of Vancouver' in page.locator('#status').inner_text()
                    page.screenshot(path=str(screenshots/f'vancouver-{width}.png'))
                    page.select_option('#city','halifax')
                    page.select_option('#view','DART_VP3')
                    assert 'Dartmouth Common'==page.locator('#name').inner_text()
                    assert page.locator('.tip').count()==0
                    assert len(page.locator('#map .ghost').all())>0
                    page.locator('#others').uncheck()
                    assert page.locator('#map .ghost').count()==0
                    path=page.locator('#map .active').get_attribute('d')
                    page.locator('#extent').click()
                    assert page.locator('#extent').get_attribute('aria-pressed')=='true'
                    assert page.locator('#map .active').get_attribute('d')!=path
                    zoom_path=page.locator('#map .active').get_attribute('d')
                    page.select_option('#orientation','90')
                    assert 'East is up' in page.locator('#map-desc').text_content()
                    assert '-90deg' in page.locator('#north-arrow').get_attribute('style')
                    assert page.locator('#map .active').get_attribute('d')!=zoom_path
                    page.select_option('#orientation','0')
                    assert page.locator('#map .active').get_attribute('d')==zoom_path
                    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                    page.goto(page.locator('#permalink').get_attribute('href'))
                    page.locator('path.active').wait_for()
                    assert page.locator('#view').input_value()=='DART_VP3'
                    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                    page.screenshot(path=str(screenshots/f'dartmouth-{width}.png'))
                    page.goto(base+'results/halifax-citadel/')
                    page.get_by_role('link',name='Halifax Citadel · HFX_VP2',exact=True).click()
                    page.locator('path.active').wait_for()
                    assert page.locator('#view').input_value()=='HFX_VP2'
                    page.select_option('#city','ottawa')
                    assert page.locator('#name').inner_text()=='Kìwekì Point'
                    assert page.locator('.tip').count()==1
                    assert '/MapServer/17/query?' in page.locator('#source').get_attribute('href')
                    page.goto(base+'results/ottawa/')
                    page.get_by_role('link',name='Beechwood Cemetery · Beechwood viewshed',exact=True).click()
                    page.locator('path.active').wait_for()
                    assert page.locator('#view').input_value()=='BEECHWOOD-1'
                    assert page.locator('.tip').count()==2
                    assert 'Tommy Douglas Memorial' in page.locator('#map-desc').text_content()
                    assert page.locator('#origin-legend').is_visible()
                    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                    page.screenshot(path=str(screenshots/f'ottawa-{width}.png'))
                    page.goto(base+'?embed=1#play')
                    page.locator('#play').wait_for()
                    assert not page.locator('.workspace').is_visible()
                    assert not page.locator('.mast').is_visible()
                    page.get_by_role('button',name='Ottawa',exact=True).click()
                    assert page.locator('#visibility').inner_text()=='View blocked'
                    page.locator('#fit-tower').click()
                    assert page.locator('#visibility').inner_text()=='Perfect fit!'
                    assert page.url==base+'?embed=1#play'
                    page.locator('#trig summary').click()
                    expect(page.locator('#tri-angle')).to_contain_text('3.89° above')
                    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                    exact=page.locator('#tower-link').get_attribute('href')
                    assert 'embed=' not in exact and 'scene=ottawa' in exact
                    page.goto(base+exact)
                    assert page.locator('#visibility').inner_text()=='Perfect fit!'
                    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                    assert not errors,errors
                    page.close()
                browser.close()
        finally:
            server.shutdown()
    print('Passed desktop, narrow mobile, map layers, zoom, stable deep links and city guide navigation.')

if __name__=='__main__':
    main()
