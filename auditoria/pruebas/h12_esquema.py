"""H-12: versión de esquema y migración. Uso: python3 h12_esquema.py /ruta/index.html"""
import json, os, sys, tempfile
from playwright.sync_api import sync_playwright
import vistas  # abre la vista que contiene cada elemento (sin efecto en páginas sin vistas)
URL = 'file://' + os.path.abspath(sys.argv[1]); R = []
def ok(c, cond, d=''): R.append(cond); print(f"[{'PASS' if cond else 'FAIL'}] {c}" + (f' — {d}' if d else ''))
blank = {'shape': 'r', 'w': '', 'h': '', 'd': '', 'n': 4, 'v': [''] * 9}
def legacy(pdv, state=None):  # registro tal como lo exportaba RC2 (sin schemaVersion, v de 9)
    d = [dict(blank, v=[''] * 9) for _ in range(10)]; d[0] = dict(blank, w='60', h='40', v=['500'] * 4 + [''] * 5)
    return {'meta': {'pdv': pdv, 'site': '', 'city': '', 'tech': '', 'date': '2026-12-14', 'phase': 'Antes', 'notes': ''}, 'module': 0, 'data': d,
            'num': 1, 'state': state if state is not None else {'1': {'shape': 'r', 'ratio': '1'}}, 'q': 1291.67, 'result': ''}
def tmp(obj):
    f = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False); json.dump(obj, f); f.close(); return f.name
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None, args=['--no-sandbox'])
    ctx = b.new_context(accept_downloads=True); pg = ctx.new_page(); pg.on('dialog', lambda d: d.accept()); pg.goto(URL)
    key = pg.evaluate("Object.keys(localStorage).length, (document.title.includes('PRUEBA')?'hvac_rc3_test':'hvac08')")
    # 1. registro nuevo lleva schemaVersion 1
    pg.fill('#pdv', 'NUEVO'); pg.evaluate("()=>{data[0]=Object.assign(fresh(),{w:'60',h:'40',n:1,v:Array(25).fill('').map((x,i)=>i?'':'500')});num=1;active=0;render()}"); pg.click('#saveRecord')
    stored = json.loads(pg.evaluate(f"localStorage.getItem('{key}')"))
    ok('Registro nuevo con schemaVersion = 1', stored[-1].get('schemaVersion') == 1, str(stored[-1].get('schemaVersion')))
    # 2. legado en localStorage → migrado al cargar, sin pérdida
    pg.evaluate("([k,v])=>localStorage.setItem(k,v)", [key, json.dumps([legacy('LEG-1')])]); pg.reload()
    n = pg.locator('#history > div').count()
    pg.evaluate("()=>{data[0]=Object.assign(fresh(),{w:'60',h:'40',n:1,v:Array(25).fill('').map((x,i)=>i?'':'500')});num=1;active=0;render()}")
    pg.fill('#pdv', 'X'); pg.click('#saveRecord')
    st = json.loads(pg.evaluate(f"localStorage.getItem('{key}')"))
    ok('Legado en localStorage: visible y migrado a v1 al persistir', n == 1 and st[0]['meta']['pdv'] == 'LEG-1' and st[0].get('schemaVersion') == 1, f'visibles={n}, v={st[0].get("schemaVersion")}')
    # 3. importar legado (RC2) y reimportar → duplicado detectado
    pg.evaluate(f"localStorage.removeItem('{key}')"); pg.reload()
    f = tmp([legacy('LEG-2')]); pg.set_input_files('#importHistory', f); pg.wait_for_timeout(300); s1 = pg.inner_text('#status')
    pg.set_input_files('#importHistory', f); pg.wait_for_timeout(300); s2 = pg.inner_text('#status')
    ok('Importar legado RC2', 'Importados: 1' in s1, s1)
    ok('Reimportar el mismo legado → duplicado', 'Duplicados omitidos: 1' in s2, s2)
    # 4. exportar (v1) e importar en limpio → sin duplicar con el legado migrado
    with pg.expect_download() as dl: pg.click('#backup')
    exp = json.load(open(dl.value.path())); ok('Exportación incluye schemaVersion', all(r.get('schemaVersion') == 1 for r in exp), str([r.get('schemaVersion') for r in exp]))
    pg.set_input_files('#importHistory', dl.value.path()); pg.wait_for_timeout(300)
    ok('Reimportar lo exportado → sin duplicados', 'Importados: 0' in pg.inner_text('#status'), pg.inner_text('#status'))
    # 5. versión futura
    fut = legacy('FUT'); fut['schemaVersion'] = 2; pg.set_input_files('#importHistory', tmp([fut])); pg.wait_for_timeout(300); s5 = pg.inner_text('#status')
    ok('Registro de versión futura (2) no se importa ni rompe', 'Importados' not in s5 or 'Importados: 0' in s5, s5)
    ok('Mensaje explica que es de una versión más reciente', 'versi' in s5.lower() and ('reciente' in s5.lower() or 'posterior' in s5.lower() or 'nueva' in s5.lower()), s5)
    # 6. abrir registro legado sin state[5..10] → valores por defecto conservados
    pg.evaluate(f"localStorage.removeItem('{key}')"); pg.reload()
    pg.set_input_files('#importHistory', tmp([legacy('SINSTATE', state={})])); pg.wait_for_timeout(300)
    pg.locator('#history button', has_text='Abrir').first.click(); pg.wait_for_timeout(200)
    res = {}
    for i, (k, exp_v) in {8: ('ps', '80'), 9: ('pa', '2'), 5: ('k90', '0.75')}.items():
        pg.locator('#nav button').nth(i).click(); pg.evaluate("document.querySelectorAll('#other details').forEach(d=>d.open=true)")
        res[k] = pg.input_value(f'#m_{k}')
    m9 = (pg.locator('#nav button').nth(8).click(), pg.inner_text('#mresult'))[1][:60]
    ok('Abrir registro sin state conserva valores por defecto (M06 K90, M09 ps, M10 pa)', res == {'ps': '80', 'pa': '2', 'k90': '0.75'}, f'{res} · M09: {m9!r}')
    # 7. registro REAL exportado desde producción RC2 (634b5fe) con M09 y M06 configurados
    if len(sys.argv) > 2:
        c2 = b.new_context(accept_downloads=True); old = c2.new_page(); old.on('dialog', lambda d: d.accept()); old.goto('file://' + os.path.abspath(sys.argv[2]))
        old.evaluate("()=>{data[0]=Object.assign(fresh(),{w:'60',h:'40',n:4,v:['500','520','480','500','','','','','']});num=1;active=0;render()}")
        old.evaluate("switchModule(8)")
        for k, v in (('people', '40'), ('air', '800'), ('dt', '6'), ('dh', '4')): old.fill(f'#m_{k}', v); old.dispatch_event(f'#m_{k}', 'input')
        rc2_m9 = old.inner_text('#mresult').split('\n')[1]
        old.evaluate("switchModule(9)"); old.fill('#m_cool', '24000'); old.dispatch_event('#m_cool', 'input')
        old.evaluate("switchModule(0)"); old.fill('#pdv', 'RC2-REAL'); old.click('#saveRecord')
        with old.expect_download() as dl2: old.click('#backup')
        rc2_path = dl2.value.path(); rc2 = json.load(open(rc2_path))
        pg.evaluate(f"localStorage.removeItem('{key}')"); pg.reload()
        pg.set_input_files('#importHistory', rc2_path); pg.wait_for_timeout(300)
        ok('Registro real de producción RC2 se importa', 'Importados: 1' in pg.inner_text('#status'), pg.inner_text('#status'))
        pg.locator('#history button', has_text='Abrir').first.click(); pg.wait_for_timeout(200)
        out = {}
        for i in (5, 8, 9, 10):
            pg.locator('#nav button').nth(i).click(); pg.evaluate("document.querySelectorAll('#other details').forEach(d=>d.open=true)")
            out[i] = pg.inner_text('#mresult').split('\n')[:3]
        ok('RC2 real: M09 calcula (sin error de validación) tras abrir', not out[8][0].startswith('Ingrese'), f'RC2 decía {rc2_m9!r}; ahora {out[8]}')
        ok('RC2 real: M10 calcula tras abrir', not out[9][0].startswith('Revise'), str(out[9]))
        ok('RC2 real: M11 (inexistente en RC2) usa valores por defecto', not out[10][0].startswith('Ingrese'), str(out[10]))
        ok('RC2 real: M06 conserva K y rugosidad', pg.locator('#nav button').nth(5).click() or pg.input_value('#m_k90') == '0.75', pg.input_value('#m_k90'))
    b.close()
print(f"\nResumen: {sum(R)}/{len(R)} PASS"); sys.exit(0 if all(R) else 1)
