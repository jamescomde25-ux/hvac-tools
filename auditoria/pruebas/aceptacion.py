"""Pruebas de aceptación H-01 (XSS) y H-02 (densidad por altitud) — HVAC Tools.

Uso:  python3 aceptacion.py /ruta/absoluta/a/index.html
Requiere: pip install playwright  +  Google Chrome (o `playwright install chromium`).
Salida: PASS/FAIL por criterio y código de salida 0 solo si todo pasa.
"""
import json, os, re, sys, tempfile
from playwright.sync_api import sync_playwright

HTML = os.path.abspath(sys.argv[1])
URL = 'file://' + HTML
CHROME = '/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None
PAYLOAD = '"><img src=x onerror="window.__pwned=true">'
results = []

def check(cid, desc, ok, detail=''):
    results.append((cid, desc, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {cid} {desc}" + (f" — {detail}" if detail else ''))

def base_record():
    blank = {'shape': 'r', 'w': '', 'h': '', 'd': '', 'n': 4, 'v': [''] * 9}
    return {'meta': {'pdv': 'TEST', 'site': '', 'city': '', 'tech': '', 'date': '2026-12-15',
                     'phase': 'Antes', 'notes': ''},
            'module': 0, 'data': [dict(blank, v=[''] * 9) for _ in range(10)], 'num': 1,
            'state': {'1': {'shape': 'r', 'ratio': '1'}}, 'q': None, 'result': ''}

def variants():
    out = {}
    for k in ('w', 'h'):
        r = base_record(); r['data'][0][k] = PAYLOAD; out[f'data[0].{k}'] = r
    r = base_record(); r['data'][0]['shape'] = 'c'; r['data'][0]['d'] = PAYLOAD; out['data[0].d'] = r
    r = base_record(); r['data'][0]['v'][0] = PAYLOAD; out['data[0].v[0]'] = r
    r = base_record(); r['module'] = 1; r['state']['1']['q'] = PAYLOAD; out['state.1.q'] = r
    r = base_record(); r['module'] = 5; r['state']['5'] = {'shape': 'r', 'rho': PAYLOAD}; out['state.5.rho'] = r
    r = base_record(); r['meta']['notes'] = PAYLOAD; r['meta']['pdv'] = PAYLOAD; out['meta.pdv/notes'] = r
    return out

def import_file(page, records):
    f = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False)
    json.dump(records, f); f.close()
    page.set_input_files('input[type=file]', f.name)
    page.wait_for_timeout(300)
    return page.locator('#status').inner_text()

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    def fresh():
        ctx = b.new_context(locale='es-CO', accept_downloads=True)
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
        pg.goto(URL); return ctx, pg, errs

    # ---------------- H-01 ----------------
    for name, rec in variants().items():
        ctx, pg, errs = fresh()
        pg.evaluate('window.__pwned=false')
        status = import_file(pg, [rec])
        for btn in pg.locator('#history button', has_text='Abrir').all():
            btn.click(); pg.wait_for_timeout(200)
        for i in range(10):  # recorrer todos los módulos con el estado cargado
            pg.evaluate(f'typeof switchModule==="function"&&switchModule({i})'); pg.wait_for_timeout(30)
        pwned = pg.evaluate('window.__pwned===true')
        imgs = pg.evaluate('document.querySelectorAll("main img").length')
        check('H-01', f'carga en {name}', not pwned and imgs == 0,
              f'ejecutado={pwned} img={imgs} estado="{status.strip()[:80]}"')
        ctx.close()

    # Registro legítimo: guardar → exportar → importar en sesión limpia
    ctx, pg, errs = fresh()
    pg.evaluate("""()=>{data[0]=Object.assign(fresh(),{w:'60',h:'40',n:4,v:['500','520','480','500','','','','','']});
                     data[1]=Object.assign(fresh(),{shape:'c',d:'30',n:1,v:['800','','','','','','','','']});num=2;render();}""")
    pg.fill('#pdv', 'PDV-001')
    pg.click('#saveRecord')
    with pg.expect_download() as dl: pg.click('#backup')
    path = dl.value.path(); exported = json.load(open(path))
    ctx.close()
    ctx, pg, errs = fresh()
    status = import_file(pg, exported)
    n = pg.evaluate('document.querySelectorAll("#history > div").length')
    check('H-01', 'registro legítimo exportado se reimporta', n == len(exported) == 1, f'estado="{status.strip()[:80]}"')
    pg.locator('#history button', has_text='Abrir').first.click()
    total = pg.locator('#total').inner_text()
    check('H-01', 'registro reimportado conserva el caudal (1.900,4 CFM)', '1.900,4' in total, total.replace('\n', ' | '))
    check('GEN', 'sin errores de JavaScript en la carga', not errs, '; '.join(errs)[:200])
    ctx.close()

    # Regresión: el código fuente no interpola valores de usuario en atributos value="${...}"
    src = open(HTML, encoding='utf8').read()
    hits = [h for h in re.findall(r'value="\$\{([^}]*)\}"', src) if not re.match(r'\s*escape\w*\(', h)]
    check('H-01', 'sin interpolación value="${…}" sin escapar en plantillas HTML', not hits, f'{len(hits)} ocurrencias: {hits}')

    # ---------------- H-02 ----------------
    ctx, pg, errs = fresh()
    alt = pg.evaluate("""()=>{const l=[...document.querySelectorAll('label')].find(l=>/altitud/i.test(l.textContent));
        const i=l&&(l.querySelector('input')||document.getElementById(l.htmlFor));return i?(i.id||'sin-id'):null}""")
    check('H-02', 'existe campo de altitud', alt is not None, f'id={alt}')
    if alt:
        def set_label(rx, val):
            pg.evaluate("""([rx,val])=>{const l=[...document.querySelectorAll('label')].find(l=>new RegExp(rx,'i').test(l.textContent));
              const i=l&&(l.querySelector('input')||document.getElementById(l.htmlFor));if(!i)return false;
              i.value=val;i.dispatchEvent(new Event('input',{bubbles:true}));i.dispatchEvent(new Event('change',{bubbles:true}));return true}""", [rx, val])
        set_label('altitud', '2600'); set_label(r'temperatura (del aire|de referencia|ambiente.*densidad|°C\)?$)', '20')
        rho_txt = pg.evaluate("document.body.innerText.match(/(0[.,]8\\d{2})\\s*kg\\/m³/)?.[1]||null")
        check('H-02', 'ρ mostrada a 2600 m y 20 °C ≈ 0,876 kg/m³ (±0,5 %)',
              rho_txt is not None and abs(float(rho_txt.replace(',', '.')) - 0.8764) <= 0.0044, f'ρ={rho_txt}')
        T19 = {'people': '50', 'ps': '75', 'pl': '55', 'light': '2000', 'equipment': '5000', 'factor': '50',
               'kitchen': '3000', 'kl': '1000', 'wall': '100', 'uw': '2', 'dw': '8', 'roof': '200', 'ur': '1',
               'dr': '15', 'solar': '1500', 'air': '1000', 'dt': '8', 'dh': '5', 'margin': '10'}
        pg.evaluate('switchModule(8)')
        for k, v in T19.items():
            if pg.locator(f'#m_{k}').count():
                pg.fill(f'#m_{k}', v); pg.dispatch_event(f'#m_{k}', 'input')
        txt = pg.locator('#mresult').inner_text()
        m = re.search(r'Aire exterior:\s*([\d.,]+)\s*kW', txt)
        air = float(m.group(1).replace('.', '').replace(',', '.')) if m else None
        check('H-02', 'M09 T19 a 2600 m: aire exterior ≈ 8,50 kW (±1 %) [antes 11,64]',
              air is not None and abs(air - 8.501) <= 0.085, f'aire={air} kW')
        pg.evaluate('switchModule(5)')
        rho6 = pg.locator('#m_rho').input_value() if pg.locator('#m_rho').count() else None
        check('H-02', 'M06 usa ρ calculada por defecto (≈0,876)',
              rho6 not in (None, '') and abs(float(rho6.replace(',', '.')) - 0.8764) <= 0.0044, f'm_rho={rho6}')
    ctx.close()
    b.close()

fails = [r for r in results if not r[2]]
print(f"\nResumen: {len(results) - len(fails)}/{len(results)} PASS")
sys.exit(1 if fails else 0)
