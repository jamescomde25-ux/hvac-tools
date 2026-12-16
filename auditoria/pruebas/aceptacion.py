"""Pruebas de aceptación H-01 (XSS) y H-02 (densidad por altitud) — HVAC Tools.

Uso:  python3 aceptacion.py /ruta/absoluta/a/index.html
Requiere: pip install playwright  +  Google Chrome (o `playwright install chromium`).
Salida: PASS/FAIL por criterio y código de salida 0 solo si todo pasa.
"""
import json, os, re, sys, tempfile
from playwright.sync_api import sync_playwright
import vistas  # abre la vista que contiene cada elemento (sin efecto en páginas sin vistas)

HTML = os.path.abspath(sys.argv[1])
URL = 'file://' + HTML
CHROME = '/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None
REF_M6_2600 = 42.591  # Colebrook, ρ(2600 m, 20 °C) = 0,8764 kg/m³ (ver reference.py)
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
    page.set_input_files('#importHistory', f.name)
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
    has_fn = pg.evaluate('typeof airDensity==="function"')
    if has_fn:
        for z, ref in ((0, 1.2041), (1495, 1.0050), (2600, 0.8764)):
            v = pg.evaluate(f'airDensity("{z}","20")')
            check('H-02', f'airDensity({z} m, 20 °C) ≈ {ref} (±0,5 %)', abs(v - ref) / ref <= 0.005, f'{v:.4f}')
    else:
        check('H-02', 'existe función de densidad (airDensity)', False)
    def num(txt, label):
        m = re.search(label + r'\s*([\d.]*\d,\d+|\d+)\s*', txt)
        return float(m.group(1).replace('.', '').replace(',', '.')) if m else None
    T19 = {'people': '50', 'ps': '75', 'pl': '55', 'light': '2000', 'equipment': '5000', 'factor': '50',
           'kitchen': '3000', 'kl': '1000', 'wall': '100', 'uw': '2', 'dw': '8', 'roof': '200', 'ur': '1',
           'dr': '15', 'solar': '1500', 'air': '1000', 'dt': '8', 'dh': '5', 'margin': '10',
           'alt': '2600', 'temp': '20'}
    pg.evaluate('switchModule(8)')
    present = pg.locator('#m_alt').count() > 0
    check('H-02', 'M09 tiene campo de altitud (#m_alt)', present)
    for k, v in T19.items():
        if pg.locator(f'#m_{k}').count():
            pg.fill(f'#m_{k}', v); pg.dispatch_event(f'#m_{k}', 'input')
    txt = pg.locator('#mresult').inner_text()
    air = num(txt, r'Aire exterior:')
    check('H-02', 'M09 T19 a 2600 m/20 °C: aire exterior ≈ 8,50 kW (±1 %) [RC2: 11,64]',
          air is not None and abs(air - 8.501) <= 0.085, f'aire={air} kW')
    for k, v in (('alt', '0'), ('temp', '20')):
        if pg.locator(f'#m_{k}').count(): pg.fill(f'#m_{k}', v); pg.dispatch_event(f'#m_{k}', 'input')
    air0 = num(pg.locator('#mresult').inner_text(), r'Aire exterior:')
    check('H-02', 'M09 T19 a nivel del mar ≈ 11,68 kW (±1 %)', air0 is not None and abs(air0 - 11.678) <= 0.117, f'aire={air0} kW')
    # M06: caso T12 a 2600 m con densidad automática
    pg.evaluate('switchModule(5)')
    for k, v in {'shape': 'c', 'q': '1000', 'd': '30', 'l': '10', 'n90': '2', 'alt': '2600', 'temp': '20', 'rho': ''}.items():
        if pg.locator(f'#m_{k}').count():
            if k == 'shape': pg.select_option('#m_shape', 'c'); pg.dispatch_event('#m_shape', 'input')
            else: pg.fill(f'#m_{k}', v); pg.dispatch_event(f'#m_{k}', 'input')
    t6 = pg.locator('#mresult').inner_text()
    tot = num(t6, r'Pérdida total del tramo\s*')
    # referencia: Colebrook/Swamee-Jain con rho=0,8764 → pv y Re escalan; valor app esperado ≈ 42,5 Pa
    check('H-02', 'M06 T12 a 2600 m usa ρ automática (pérdida total ≈ 42,6 Pa ±1,5 %)',
          tot is not None and abs(tot - REF_M6_2600) / REF_M6_2600 <= 0.015, f'total={tot} Pa')
    ctx.close()
    b.close()

fails = [r for r in results if not r[2]]
print(f"\nResumen: {len(results) - len(fails)}/{len(results)} PASS")
sys.exit(1 if fails else 0)
