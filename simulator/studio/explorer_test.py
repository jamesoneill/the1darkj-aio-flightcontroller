"""Local Studio ↔ Nuron PCB integration. Test the packaged HTML offline."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys
out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM'),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage'])
    for width in (1440,390):
        page=b.new_page(viewport={'width':width,'height':960},offline=True)
        issues=[]
        page.on('pageerror',lambda e:issues.append(str(e)))
        page.on('console',lambda m:issues.append(m.text[:175]) if m.type=='error' else None)
        page.on('request',lambda r:issues.append(r.url[:160]) if r.url.startswith(('https:','http:')) else None)
        page.goto(Path(sys.argv[1]).resolve().as_uri())
        page.bring_to_front();page.wait_for_timeout(500)
        page.set_default_timeout(6000)
        assert 'the1DarkJ Nuron Studio' in page.title() and 'AIO Whoop' in page.title()
        page.click('button:text-is("Board")')
        page.locator('#find').click();page.locator('#find').press_sequentially('U101')
        print(width, page.inner_text('#part'),page.inner_text('#cadinfo'),issues)
        assert 'AT32' in page.inner_text('#part') and '158' in page.inner_text('#cadinfo')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),page.evaluate('document.documentElement.scrollWidth')
        assert '158 of 533' in page.inner_text('#copperNote')
        page.fill('#find','U1301')
        assert '142 pins' in page.inner_text('#part')
        page.fill('#find','U99999')
        assert 'No matching' in page.inner_text('#part')
        page.fill('#find','U101')
        page.screenshot(timeout=60000,path=str(out/f'placement-{width}.png'))
        assert not issues,issues
        print('PASS local board search and offline layout',width)
        page.close()
    b.close()
