"""Run against the two-board interactive artefact."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os,sys
folder=Path(sys.argv[1]).resolve()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM'))
    for width in [1300,390]:
        page=browser.new_page(viewport={'width':width,'height':980},offline=True)
        errors=[]
        page.on('pageerror',lambda x: errors.append(str(x)))
        page.goto((folder/'Nuron-Frame-Study.html').as_uri())
        assert not errors,errors
        assert 'F.SilkS + B.SilkS · Arrow aligned with H1 (0°).' in page.inner_text('#silk')
        assert '8.70 mm' in page.inner_text('#numbers')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(folder/f'frame-{width}.png'),full_page=True)
        page.select_option('#board','1')
        assert 'F.SilkS · Arrow aligned with H1 (0°).' in page.inner_text('#silk')
        assert '4.70 mm' in page.inner_text('#numbers')
        page.fill('#base','88')
        assert 'overlap' in page.inner_text('#state')
        page.select_option('#board','0')
        assert 'Positive' in page.inner_text('#state')
        page.click('#reset')
        assert '4.594' in page.inner_text('#detail')
        assert not errors,errors
        print('PASS',browser.version,width,'offline CAD study, board switch, 88 mm conflict, reset')
    browser.close()
