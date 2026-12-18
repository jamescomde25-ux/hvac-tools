"""Diagnóstico por sistema (RPM extracción/inyección) y por zonas (17a3491). Uso: python3 diag_zonas.py /ruta/index.html"""
import json, os, sys, tempfile
from playwright.sync_api import sync_playwright
import vistas
URL = 'file://' + os.path.abspath(sys.argv[1]); R = []
def ok(c, cond, d=''): R.append(bool(cond)); print(f"[{'PASS' if cond else 'FAIL'}] {c}" + (f' — {d}' if d else ''))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None, args=['--no-sandbox'])
    ctx = b.new_context(accept_downloads=True, viewport={'width': 375, 'height': 812}, is_mobile=True)
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); ans = []
    pg.on('dialog', lambda d: d.accept(ans.pop(0)) if d.type == 'prompt' and ans else d.accept()); pg.goto(URL)
    pg.locator('#quick a', has_text='Diagnóstico').click()
    D = lambda: pg.inner_text('#diagResult')
    def fill(vals):
        for k, v in vals.items(): pg.fill('#' + k, v)
    fill({'d_ex_motor': '1750', 'd_ex_fan': '860', 'd_ex_dm': '100', 'd_ex_df': '200', 'd_ex_target': '900', 'd_ex_tol': '5', 'd_ex_max': '1000'})
    t = D(); ok('Extracción: 860 vs objetivo 900 ±5 % → inferior (−4,44 %) dentro', 'Extracción ventilador: Dentro de tolerancia' in t and '-4,44 %' in t, [l for l in t.splitlines() if 'Extracción' in l])
    ok('Extracción: transmisión teórica 875 RPM, diferencia −15 RPM', 'Extracción transmisión: Referencia teórica · 875,0 RPM · Medidas 860,0 RPM · Diferencia -15,0 RPM' in t)
    ok('Extracción: dentro del límite 1000', 'Extracción límite RPM: Dentro del límite' in t)
    fill({'d_in_fan': '1100', 'd_in_target': '1000', 'd_in_tol': '5', 'd_in_max': '1050'})
    t = D(); ok('Inyección: 1100 vs 1000 ±5 % → superior; supera el máximo 1050', 'Inyección ventilador: Superior al objetivo' in t and 'Inyección límite RPM: Superior al límite' in t, [l for l in t.splitlines() if 'Inyección' in l])
    fill({'d_in_fan': '-5'}); ok('RPM negativa → datos inválidos', 'Inyección RPM: Datos inválidos' in D()); fill({'d_in_fan': '1100'})
    fill({'d_z0_m': '38', 'd_z0_t': '35', 'd_z4_m': '23', 'd_z4_t': '24', 'd_z5_m': '30'})
    t = D(); ok('Fritura 38 °C vs máx. 35 → superior al límite', any(l.startswith('Fritura: Superior al límite') for l in t.splitlines()), [l for l in t.splitlines() if 'Fritura' in l])
    ok('Comedor 23 °C vs máx. 24 → dentro', any(l.startswith('Comedor: Dentro') for l in t.splitlines()))
    ok('Exterior 30 °C → sin referencia', 'Exterior: Sin referencia · 30,0 °C' in t)
    fill({'d_z1_m': '1.500'}); ok('«1.500» en una zona → aviso de miles', 'Quiso decir 1500' in D()); fill({'d_z1_m': ''})
    pg.fill('#d_ex_fan', '870'); pg.fill('#d_ex_target', '900'); pg.fill('#d_ex_tol', '')
    t = D(); ok('D-1 RPM con objetivo y sin tolerancia → «Sin tolerancia» con la diferencia', 'Extracción ventilador: Sin tolerancia · -3,33 %' in t or 'Sin tolerancia' not in t and False, [l for l in t.splitlines() if 'Extracción ventilador' in l])
    pg.fill('#d_ex_tol', '5')
    # Transmisión (a6bbf88/48b5789)
    if pg.locator('#d_ex_drive').count():
        pg.select_option('#d_ex_drive', '1'); t = D()
        ok('Directa: referencia = RPM del motor (1750) y diferencia 870−1750', 'Extracción transmisión: Referencia teórica · 1.750,0 RPM · Medidas 870,0 RPM · Diferencia -880,0 RPM' in t, [l for l in t.splitlines() if 'transmisión' in l])
        pg.fill('#d_ex_motor', ''); t = D()
        ok('Directa sin RPM del motor → no muestra «NaN» ni una referencia vacía', 'NaN' not in t and 'Referencia teórica · ,' not in t, [l for l in t.splitlines() if 'transmisión' in l])
        pg.fill('#d_ex_motor', '1750'); pg.select_option('#d_ex_drive', '2')
        ok('Correas: vuelve a 875 RPM teóricas', 'Referencia teórica · 875,0 RPM' in D())
        pg.select_option('#d_ex_drive', ''); ok('Sin especificar: usa poleas si hay datos (875 RPM)', 'Referencia teórica · 875,0 RPM' in D())
        ok('D-2 caudal rotulado «Caudal de extracción»', 'Caudal de extracción' in D() or 'Caudal de extracción' in pg.inner_text('#diagFields'))
        pg.select_option('#d_ex_drive', '2')
    # guardar en levantamiento y en registro; exportar/importar
    pg.locator('#quick a', has_text='Registro de campo').click(); pg.click('#surveyNew'); pg.fill('#surveyPdv', 'PDV-D')
    pg.locator('#quick a', has_text='Diagnóstico').click(); ans[:] = ['Cocina', 'Zonas']; pg.click('#surveyDiagAdd')
    with pg.expect_download() as dl: pg.click('#surveyExport')
    x = json.load(open(dl.value.path())); inp = x['items'][0]['inputs']
    ok('Levantamiento: el ítem de diagnóstico guarda los campos nuevos', inp.get('d_ex_fan') == '870' and inp.get('d_z0_m') == '38' and inp.get('d_in_max') == '1050' and inp.get('d_ex_drive', '2') == '2', {k: v for k, v in inp.items() if v}.__repr__()[:160])
    pg2 = ctx.new_page(); pg2.on('dialog', lambda d: d.accept()); pg2.goto(URL); pg2.set_input_files('#surveyImport', dl.value.path()); pg2.wait_for_timeout(300)
    ok('Levantamiento con diagnóstico nuevo se importa', 'importado' in pg2.inner_text('#surveyStatus').lower(), pg2.inner_text('#surveyStatus'))
    pg2.locator('#surveyItems button', has_text='Editar medición').first.click(); pg2.wait_for_timeout(200)
    ok('Recalcular el diagnóstico restaura los campos nuevos', pg2.input_value('#d_z0_m') == '38' and 'Fritura: Superior al límite' in pg2.inner_text('#diagResult'))
    bad = json.loads(json.dumps(x)); bad['items'][0]['inputs']['d_z0_m'] = '"><img src=x onerror=1>'
    f = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False); json.dump(bad, f); f.close()
    pg2.set_input_files('#surveyImport', f.name); pg2.wait_for_timeout(300)
    ok('Carga XSS en un campo de zona → rechazada', 'incompatible' in pg2.inner_text('#surveyStatus').lower(), pg2.inner_text('#surveyStatus'))
    # registro anterior (fieldwork) con campos nuevos
    pg.locator('#nav button').nth(0).click(); pg.evaluate("()=>{data[0]=Object.assign(fresh(),{w:'60',h:'40',n:1,v:Array(25).fill('').map((x,i)=>i?'':'500')});num=1;active=0;render()}")
    pg.fill('#pdv', 'REG-D'); pg.click('#saveRecord'); st = pg.inner_text('#status')
    with pg.expect_download() as dl2: pg.click('#backup')
    recs = json.load(open(dl2.value.path())); dg = recs[-1].get('diagnostic', {})
    ok('Registro Antes/Después guarda los campos nuevos', dg.get('d_z0_m') == '38', f'{st} · claves nuevas: {sorted(k for k in dg if "_z" in k or "_ex_" in k)[:6]}')
    ctx3 = b.new_context(); pg3 = ctx3.new_page(); pg3.on('dialog', lambda d: d.accept()); pg3.goto(URL); pg3.set_input_files('#importHistory', dl2.value.path()); pg3.wait_for_timeout(300)
    ok('Registro con campos nuevos se importa', 'Importados: 1' in pg3.inner_text('#status'), pg3.inner_text('#status'))
    ok('Sin errores JS', not errs, '; '.join(errs)[:150])
    b.close()
print(f"\nResumen: {sum(R)}/{len(R)} PASS"); sys.exit(0 if all(R) else 1)
