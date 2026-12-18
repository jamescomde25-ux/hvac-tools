# Verifica el filtrado de registros inválidos ya guardados en localStorage (H-01, observación O-01). Uso: python3 h01_localstorage.py /ruta/index.html
import json,sys
from playwright.sync_api import sync_playwright
import vistas  # abre la vista que contiene cada elemento (sin efecto en páginas sin vistas)
url='file://'+sys.argv[1]
blank={'shape':'r','w':'','h':'','d':'','n':4,'v':['']*9}
def rec(pdv,w='60'):
    d=[dict(blank,v=['']*9) for _ in range(10)]; d[0]=dict(blank,w=w,h='40',v=['500','500','500','500','','','','',''])
    return {'meta':{'pdv':pdv,'site':'','city':'','tech':'','date':'2026-12-15','phase':'Antes','notes':''},'module':0,'data':d,'num':1,'state':{'1':{'shape':'r','ratio':'1'}},'q':1291.67,'result':''}
with sync_playwright() as p:
    b=p.chromium.launch(args=['--no-sandbox']); pg=b.new_page()
    pg.goto(url)
    pg.evaluate("v=>localStorage.setItem('hvac08',v)", json.dumps([rec('LEGIT'),rec('EVIL','"><img src=x onerror=1>')]))
    pg.reload()
    print("registros visibles tras recargar:",pg.evaluate("document.querySelectorAll('#history > div').length"))
    print("mensaje de estado:",repr(pg.locator('#status').inner_text()))
    print("localStorage aún contiene EVIL:", 'EVIL' in pg.evaluate("localStorage.getItem('hvac08')"))
    pg.fill('#pdv','NUEVO'); pg.evaluate("data[0]=Object.assign(fresh(),{w:'60',h:'40',n:1,v:['500','','','','','','','','']});num=1;render()"); pg.click('#saveRecord')
    print("tras guardar uno nuevo, localStorage contiene EVIL:", 'EVIL' in pg.evaluate("localStorage.getItem('hvac08')"), "| claves:", pg.evaluate("Object.keys(localStorage)"))
    b.close()
