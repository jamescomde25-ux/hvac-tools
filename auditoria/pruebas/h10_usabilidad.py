"""Pruebas específicas de usabilidad M10 (H-10) y accesibilidad H-14. Uso: python3 h10_usabilidad.py /ruta/index.html"""
import re, sys, os
from playwright.sync_api import sync_playwright
import vistas  # abre la vista que contiene cada elemento (sin efecto en páginas sin vistas)
URL = 'file://' + os.path.abspath(sys.argv[1]); R = []
def ok(c, cond, d=''): R.append(cond); print(f"[{'PASS' if cond else 'FAIL'}] {c}" + (f' — {d}' if d else ''))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None, args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 375, 'height': 812}, is_mobile=True, has_touch=True, locale='es-CO')
    pg.on('dialog', lambda d: d.accept()); pg.goto(URL)
    # ---- H-14 accesibilidad ----
    hs = pg.evaluate("[...document.querySelectorAll('#quick a')].map(a=>Math.round(a.getBoundingClientRect().height))")
    ok('H-14 enlaces rápidos ≥ 44 px', min(hs) >= 44, str(hs))
    tabs = pg.evaluate("({list:document.getElementById('tabs').getAttribute('role'),t:[...document.querySelectorAll('#tabs button')].map(b=>[b.getAttribute('role'),b.getAttribute('aria-selected')])})")
    ok('H-14 #tabs role=tablist', tabs['list'] == 'tablist', str(tabs))
    ok('H-14 pestañas role=tab y aria-selected coherente', tabs['t'] == [['tab', 'true'], ['tab', 'false']], str(tabs['t']))
    pg.locator('#tabs button').nth(1).click()
    t2 = pg.evaluate("[...document.querySelectorAll('#tabs button')].map(b=>b.getAttribute('aria-selected'))")
    ok('H-14 aria-selected sigue a la pestaña activa', t2 == ['false', 'true'], str(t2))
    pg.locator('#tabs button').nth(0).focus(); pg.keyboard.press('ArrowRight'); pg.wait_for_timeout(100)
    ar = pg.evaluate("[...document.querySelectorAll('#tabs button')].map(b=>b.getAttribute('aria-selected'))")
    ok('H-14 teclado: flecha derecha cambia de pestaña (pendiente declarado)', ar == ['false', 'true'] and pg.evaluate("document.activeElement.textContent").endswith('2'), str(ar))
    # ---- M10 modo básico ----
    pg.locator('#nav button').nth(9).click()
    vis = pg.evaluate("[...document.querySelectorAll('#other input')].filter(e=>e.checkVisibility()).map(e=>e.id)")
    ok('M10 modo básico ≤ 6 campos visibles', len(vis) <= 6, str(vis))
    txt = pg.inner_text('#mresult')
    ok('U-10a moneda «$» en tabla y tarifa, «COP» solo como eficiencia', '$/mes' in txt and 'COP/mes' not in txt and '($/kWh)' in pg.inner_text('#other'),
       'sufijo de montos: ' + ', '.join(sorted(set(re.findall(r'\d,\d\d (COP|\$)', txt)))))
    ok('U-10b promedio rotulado como mes calendario', 'por mes del año (12 meses)' in txt)
    ok('U-10c inversión 0 → «Recuperación inmediata»', 'Recuperación inmediata' in txt)
    pg.fill('#m_pb', '3'); pg.fill('#m_investment', '500000'); txt = pg.inner_text('#mresult')
    ok('U-10c consumo mayor → mensaje de no ahorro', re.search(r'no (hay|genera) ahorro|consume más|sin ahorro|no se recupera', txt, re.I) is not None and 'No aplica' not in txt.split('Indicadores')[0],
       (re.findall(r'[^\n]*(?:ahorro|recupera)[^\n]*', txt, re.I) or [''])[-1])
    pg.fill('#m_pb', '1.5'); pg.fill('#m_investment', '1000000'); txt = pg.inner_text('#mresult')
    ok('M10 recuperación 6,94 meses', '6,94' in txt)
    # ---- sincronización de horas ----
    pg.fill('#m_ha', '10'); hb = pg.input_value('#m_hb')
    ok('Horas: editar «horas» sincroniza la propuesta mientras no se ajuste aparte', hb == '10', f'hb={hb}')
    pg.evaluate("document.querySelectorAll('#other details').forEach(d=>d.open=true)")
    pg.fill('#m_ha', '14'); pg.fill('#m_hb', '8'); txt = pg.inner_text('#mresult')
    kwh = re.search(r'kWh/día\s+([\d.,]+)\s+([\d.,]+)', txt).groups()
    ok('Horas: ajuste independiente calculado (14 h / 8 h → 28 / 12 kWh/día)', kwh == ('28,00', '12,00'), f'kWh/día={kwh}')
    # historial con horas distintas
    pg.fill('#pdv', 'PDV-H'); pg.click('#saveRecord')
    pg.locator('#nav button').nth(9).click(); pg.fill('#m_ha', '6')
    pg.locator('#history button', has_text='Abrir').last.click(); pg.wait_for_timeout(200)
    pg.evaluate("document.querySelectorAll('#other details').forEach(d=>d.open=true)")
    ha, hb3 = pg.input_value('#m_ha'), pg.input_value('#m_hb')
    kwh2 = re.search(r'kWh/día\s+([\d.,]+)\s+([\d.,]+)', pg.inner_text('#mresult')).groups()
    ok('Historial: reabre con horas distintas (14 / 8) y mismos kWh', (ha, hb3) == ('14', '8') and kwh2 == ('28,00', '12,00'), f'ha={ha} hb={hb3} kWh/día={kwh2}')
    pg.fill('#m_ha', '16'); hb4 = pg.input_value('#m_hb')
    ok('Horas: corregir «horas» NO borra el ajuste independiente (hb sigue 8)', hb4 == '8', f'hb={hb4} (sobrescrito)' if hb4 != '8' else '')
    # ---- visibilidad de resultados ----
    pg.locator('#nav button').nth(9).click(); pg.evaluate("document.querySelectorAll('#other details').forEach(d=>d.open=false)")
    pg.evaluate("document.getElementById('other').scrollIntoView()")
    top = pg.evaluate("(()=>{const el=[...document.querySelectorAll('#mresult *')].find(e=>/Ahorro promedio/.test(e.textContent)&&e.children.length===0);return el?Math.round(el.getBoundingClientRect().top):null})()")
    ok('Resultado clave visible sin desplazarse (≤ 812 px desde el inicio del módulo)', top is not None and top <= 812, f'«Ahorro promedio» a {top} px')
    b.close()
print(f"\nResumen: {sum(R)}/{len(R)} PASS"); sys.exit(0 if all(R) else 1)
