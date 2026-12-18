"""Informes agrupados por PDV con búsqueda (59fd741). Uso: python3 informes_pdv.py /ruta/index.html"""
import json, os, sys
from playwright.sync_api import sync_playwright
import vistas
URL = 'file://' + os.path.abspath(sys.argv[1]); R = []
def ok(c, cond, d=''): R.append(bool(cond)); print(f"[{'PASS' if cond else 'FAIL'}] {c}" + (f' — {d}' if d else ''))
def visit(i, pdv, site, city, date, n):
    return {'schemaVersion': 1, 'id': f'id{i}', 'Pdv': pdv, 'Site': site, 'City': city, 'Date': date, 'Tech': '', 'Provider': '', 'Notes': '',
            'items': [{'module': 1, 'equipment': 'E', 'notes': '', 'result': 'r', 'inputs': {'q': '1000', 'shape': 'r', 'w': '30', 'h': '30'}, 'phase': 'Sin etapa'}] * n}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None, args=['--no-sandbox'])
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept()); pg.goto(URL)
    key = pg.evaluate("typeof surveyKey!=='undefined'?surveyKey:'hvac08_surveys_v1'")
    data = [visit(1, 'F23', 'Restaurante Centro', 'Manizales', '2026-12-10', 2), visit(2, 'f23', 'Restaurante Centro', 'Manizales', '2026-12-15', 3),
            visit(3, 'B07', 'Sede Norte', 'Bogotá', '2026-12-12', 1), visit(4, '<img src=x onerror="window.__p=1">', 'X', 'Cali', '2026-12-01', 1)]
    pg.evaluate("([k,v])=>localStorage.setItem(k,v)", [key, json.dumps(data)]); pg.reload(); pg.evaluate('window.__p=0')
    pg.locator('#quick a').last.click()
    groups = pg.evaluate("[...document.querySelectorAll('#surveyList > details')].map(d=>({s:d.querySelector('summary').textContent,b:[...d.querySelectorAll('button')].map(x=>x.textContent)}))")
    ok('3 grupos (F23 y f23 se agrupan; B07; PDV con HTML)', len(groups) == 3, [g['s'] for g in groups])
    f23 = next((g for g in groups if g['s'].upper().startswith('F23')), None)
    ok('F23: 2 visitas, la más reciente primero', f23 and '(2 visitas)' in f23['s'] and f23['b'][0].startswith('2026-12-15') and '3 mediciones' in f23['b'][0], f23)
    ok('PDV con HTML: se muestra como texto y no se ejecuta', pg.evaluate('window.__p') == 0 and pg.evaluate('document.images.length') == 0 and any('<img' in g['s'] for g in groups))
    for term, exp in (('manizales', 1), ('b07', 1), ('norte', 1), ('zzz', 0), ('', 3)):
        pg.fill('#surveySearch', term); n = pg.locator('#surveyList > details').count(); t = pg.inner_text('#surveyList')
        ok(f'Buscar «{term}» → {exp} grupo(s)', n == exp and (exp or 'No se encontraron' in t), f'{n} · {t[:60]!r}')
    pg.fill('#surveySearch', 'f23'); opened = pg.evaluate("[...document.querySelectorAll('#surveyList > details')].every(d=>d.open)")
    ok('Con búsqueda, los grupos se abren', opened)
    pg.locator('#surveyList button').first.click(); pg.wait_for_timeout(200)
    ok('Abrir visita desde el grupo → editor con 3 ítems', pg.locator('#surveyItems > div').count() == 3 and pg.input_value('#surveyPdv') == 'f23')
    pg.locator('#quick a').last.click()
    ok('Historial anterior y JSON en sección plegable', pg.evaluate("document.getElementById('legacyReports')?.tagName") == 'DETAILS' and pg.evaluate("document.getElementById('legacyReports').contains(document.getElementById('backup'))"))
    pg.evaluate(f"localStorage.setItem('{key}','[]')"); pg.reload(); pg.locator('#quick a').last.click()
    ok('Sin visitas → mensaje de ayuda', 'Todavía no hay visitas guardadas' in pg.inner_text('#surveyList'))
    ok('Sin errores JS', not errs, '; '.join(errs)[:150])
    b.close()
print(f"\nResumen: {sum(R)}/{len(R)} PASS"); sys.exit(0 if all(R) else 1)
