"""Dated results, arbitrary query, retained capture history and mobile layout."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import shutil,tempfile,threading,json,os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
def main():
 screenshots=ROOT/'browser-checks';screenshots.mkdir(exist_ok=True)
 with tempfile.TemporaryDirectory()as temp:
  shutil.copytree(ROOT/'dist',Path(temp)/'waternotice');server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=temp));threading.Thread(target=server.serve_forever,daemon=True).start()
  try:
   with sync_playwright()as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROME_BIN'));page=browser.new_page(viewport={'width':1280,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.route('**/assets/tool-metrics.js',lambda r:r.fulfill(status=200,body=''))
    # A visitor can finish a search before a saved edition has downloaded.
    slow=browser.new_page(viewport={'width':360,'height':800})
    slow.route('**/assets/tool-metrics.js',lambda r:r.fulfill(status=200,body=''))
    slow.add_init_script("""const real = window.fetch;
      const gate = new Promise(ok => window.releaseIndex = ok);
      window.fetch = async (...args) => {
        if (String(args[0]).endsWith('data/index.json')) await gate;
        return real(...args);
      };""")
    slow.goto(f'http://127.0.0.1:{server.server_port}/waternotice/?province=NL&q=old')
    slow.fill('#query','Grates Cove')
    slow.evaluate('window.releaseIndex()')
    slow.wait_for_function("document.querySelector('#status').textContent.includes('matching records')")
    assert slow.input_value('#query')=='Grates Cove'
    assert slow.input_value('#province')=='NL'
    assert 'Grates Cove' in slow.inner_text('#results')
    assert 'q=Grates+Cove' in slow.url
    slow.close()
    first=json.loads((ROOT/'dist/data/index.json').read_text())['captures'][0]['id'];page.goto(f'http://127.0.0.1:{server.server_port}/waternotice/?capture={first}');page.wait_for_function("document.querySelector('#status').textContent.includes('matching records')");assert page.locator('#results article').count()>0
    assert 'predates Newfoundland' in page.locator('#status').inner_text()
    page.click('#refine summary')
    assert page.locator('#older').is_disabled()
    page.fill('#query','Candle Lake')
    page.click('#newer')
    page.wait_for_function("document.querySelector('#status').textContent.includes('matching records')")
    assert page.input_value('#capture')!=first and page.input_value('#query')=='Candle Lake'
    page.reload()
    page.wait_for_function("document.querySelector('#status').textContent.includes('matching records')")
    assert page.input_value('#query')=='Candle Lake'
    if not page.locator('#refine').evaluate('n=>n.open'):page.click('#refine summary')
    page.click('#latest')
    page.wait_for_function("document.querySelector('#status').textContent.includes('matching records')")
    assert page.locator('#newer').is_disabled() and page.locator('#latest').is_disabled()
    page.select_option('#capture',first)
    page.wait_for_function("document.querySelector('#status').textContent.includes('predates Newfoundland')")
    page.locator('#query').fill('CANDLE LAKE');page.locator('#search-form button').first.click();assert page.locator('#results article').count()>=1;page.locator('#results summary').first.click();page.get_by_text('History begins with our first capture.',exact=False).first.wait_for()
    page.locator('#clear').click();page.locator('#capture').select_option(first);page.wait_for_function("document.querySelector('#status').textContent.includes('predates Newfoundland')");page.locator('#province').select_option('MB');page.locator('#query').fill('LEAF RAPIDS');page.locator('#search-form button').first.click();assert 'BWA' in page.locator('#results').inner_text()
    with page.expect_download()as download:page.locator('#export').click()
    assert download.value.suggested_filename.endswith('.csv');page.reload();page.wait_for_function("document.querySelector('#status').textContent.includes('matching records')");assert page.locator('#query').input_value()=='LEAF RAPIDS'
    page.locator('#query').fill('not a real system 999');page.locator('#search-form button').first.click();assert 'does not mean your water is safe' in page.locator('#results').inner_text();page.screenshot(path=str(screenshots/'desktop.png'),full_page=True);page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if not page.locator('#refine').evaluate('n=>n.open'):page.click('#refine summary')
    page.get_by_role('button',name='Rocky Harbour, NL').click()
    page.wait_for_function("document.querySelector('#status').textContent.includes('All saved editions')")
    assert page.locator('#older').is_disabled() and page.locator('#newer').is_disabled()
    assert page.locator('#latest').is_enabled()
    assert '2026-08-11' in page.locator('#results').inner_text()
    assert '2026-11-20' in page.locator('#results').inner_text()
    page.locator('#state').select_option('lifted')
    page.reload()
    page.wait_for_function("document.querySelector('#status').textContent.includes('All saved editions')")
    assert page.locator('#state').input_value()=='lifted'
    assert '2026-11-20' in page.locator('#results').inner_text()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.screenshot(path=str(screenshots/'mobile.png'),full_page=True)
    page.set_viewport_size({'width':320,'height':780})
    page.locator('main>details>summary').click()
    assert page.locator('main>details a:visible').count()==8
    if not page.locator('#refine').evaluate('n=>n.open'):page.click('#refine summary')
    for town,province,needle in [('Fall River','NS','St. Thomas'),('Alma','NB','2026-03-27')]:
        page.get_by_role('button',name=f'{town}, {province}').click()
        page.get_by_text(needle,exact=False).first.wait_for()
        assert page.locator('#province').input_value()==province
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.locator('#query').fill('Scoudouc')
    page.locator('#kind').select_option('DND')
    assert 'Do not drink' in page.locator('#results').inner_text()
    page.locator('#province').select_option('NL')
    page.locator('#capture').select_option('0124d1454392af5377f4')
    page.wait_for_function("document.querySelector('#status').textContent.includes('matching records')")
    page.locator('#query').fill('Grates Cove')
    page.get_by_text('Arsenic (0.010 mg/L)',exact=True).wait_for()
    assert 'Non-consumption advisory' in page.locator('#results').inner_text()
    page.locator('#query').fill('Fogo Island')
    page.get_by_text('Site specific problem only.',exact=False).first.wait_for()
    assert 'Town Council Office' in page.locator('#results').inner_text()
    page.locator('#capture').select_option(first)
    page.wait_for_function("document.querySelector('#status').textContent.includes('predates Nova Scotia')")
    page.get_by_role('link',name='Rocky Harbour notice history',exact=True).click()
    assert 'Gull Pond' in page.locator('main').inner_text()
    page.goto(f'http://127.0.0.1:{server.server_port}/waternotice/isc/')
    page.locator('#isc-provinces a[href="#province-ON"]').click()
    page.locator('#province-ON li a').first.click()
    first_name=page.locator('h1').inner_text()
    page.locator('.history-links a').first.click()
    assert page.locator('h1').inner_text()!=first_name
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.locator('.history-links a[href="../#province-ON"]').click()
    assert page.locator('#province-ON:target').count()==1
    page.locator('#isc-query').fill('Weenusk')
    assert page.locator('#isc-provinces').is_hidden()
    assert page.locator('#isc-list li:visible').count()>0
    page.locator('#isc-query').fill('')
    assert page.locator('#isc-provinces').is_visible()
    for code in ('149','153'):
        page.goto(f'http://127.0.0.1:{server.server_port}/waternotice/isc/{code}/')
        link=page.locator('article a[href^="#isc-"]').first
        link.click()
        assert page.locator('article:target').count()==1
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.goto(f'http://127.0.0.1:{server.server_port}/waternotice/')
    page.locator('#clear').click()
    page.wait_for_function("document.querySelector('#status').textContent.includes('matching records')")
    for width in (390,320,1280):
        page.set_viewport_size({'width':width,'height':844})
        page.goto(f'http://127.0.0.1:{server.server_port}/waternotice/?capture=0124d1454392af5377f4')
        page.wait_for_function("document.querySelector('#status').textContent.includes('matching records')")
        page.fill('#query','Grates Cove')
        item=page.locator('#results article').first
        assert item.locator('p').first.bounding_box()['y'] < 775
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        direct=page.locator('#results .notice-links a:last-child').last
        identity=direct.get_attribute('href').split('#')[-1]
        direct.click()
        page.wait_for_selector('#results .record.selected-notice')
        assert page.locator('#results article').first.get_attribute('id')==identity
        assert '0124d1454392af5377f4' in page.url
        page.fill('#query','Grates')
        page.wait_for_url(lambda url:'#notice-' not in url and 'q=Grates&' in url)
        assert not page.locator('.selected-notice').count()
    page.goto(f'http://127.0.0.1:{server.server_port}/waternotice/')
    page.wait_for_function("document.querySelector('#status').textContent.includes('matching records')")
    page.set_viewport_size({'width':320,'height':780})
    for query,slug in [('Montreal','quebec'),('Hay River','northwest-territories'),('Langley','british-columbia')]:
        page.locator('#query').fill(query)
        page.locator('#regional-matches a').first.click()
        assert '/'+slug+'/' in page.url
        page.locator('#place').fill(query)
        assert page.locator('.regional-row:visible').count()>0
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.goto(f'http://127.0.0.1:{server.server_port}/waternotice/')
        page.wait_for_function("document.querySelector('#status').textContent.includes('matching records')")
    page.locator('#query').fill('Langley')
    page.locator('#regional-matches a').first.click()
    page.goto(f'http://127.0.0.1:{server.server_port}/waternotice/british-columbia/')
    page.fill('#place','Langley')
    assert page.locator('#place').bounding_box()['y'] < 650
    assert page.locator('#authority-1 h2').bounding_box()['y'] < 741
    page.locator('#authority-1 a[href="#bc-snapshot-fraser"]').click()
    page.wait_for_selector('[data-area=fraser]:visible')
    assert page.input_value('#bc-area')=='fraser'
    page.goto(f'http://127.0.0.1:{server.server_port}/waternotice/')
    page.locator('#query').fill('Hemlock Valley')
    page.locator('#regional-matches a').first.click()
    assert page.locator('.bc-event:target').count()==1
    assert '26 days elapsed' in page.locator('.bc-event:target').inner_text()
    for width in (320, 1280):
        page.set_viewport_size({'width':width,'height':812})
        for area, total in [('all','862'), ('fraser','10'), ('interior','604'), ('coastal','71')]:
            page.select_option('#bc-area', area)
            assert page.locator('[data-area]:visible').count()==1
            assert page.locator('[data-area]:visible tbody tr:first-child td:last-child').inner_text()==total
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.fill('#event-filter','Hemlock Valley')
        assert page.locator('.bc-event:visible').count()==3
        page.fill('#event-filter','1990')
        assert 'No match' in page.inner_text('#event-count')
        page.fill('#event-filter','Sumas 2021')
        assert 'December 9' in page.locator('.bc-event:visible').inner_text()
        page.fill('#event-filter','')
        assert page.locator('#bc-fiscal-fnha + table tbody tr').count()==5
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.select_option('#bc-area', 'all')
    page.evaluate('window.scrollTo(0,0)')
    page.screenshot(path=str(screenshots/'bc-wide.png'))
    page.set_viewport_size({'width':375,'height':950})
    page.screenshot(path=str(screenshots/'bc-phone.png'))
    assert not errors,errors;browser.close()
  finally:server.shutdown()
if __name__=='__main__':main()
