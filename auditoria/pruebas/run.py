import json,sys,asyncio
from playwright.sync_api import sync_playwright
path=sys.argv[1]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    pg=b.new_page(locale='es-CO',bypass_csp=True)  # la CSP se prueba aparte en funcional.py
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('dialog',lambda d:d.accept())
    pg.goto('file://'+path)
    res=pg.evaluate(open(__import__('os').path.join(__import__('os').path.dirname(__file__),'browser_tests.js')).read())
    res['page_errors']=errs
    print(json.dumps(res,indent=1,ensure_ascii=False))
    # Captura móvil
    m=b.new_page(viewport={'width':375,'height':812},device_scale_factor=2,is_mobile=True,has_touch=True,locale='es-CO')
    m.goto('file://'+path); m.screenshot(path='mobile_top.png',full_page=False)
    m.evaluate("switchModule(8)"); m.locator('#other').screenshot(path='mobile_m9.png')
    sw=m.evaluate("document.documentElement.scrollWidth"); print("MOBILE_SCROLLWIDTH",sw)
    b.close()
