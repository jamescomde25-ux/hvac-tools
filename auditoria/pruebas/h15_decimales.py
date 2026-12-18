"""H-15: entrada con coma decimal, tecleada carácter a carácter. Uso: python3 h15_decimales.py /ruta/index.html"""
import os, re, sys
from playwright.sync_api import sync_playwright
import vistas  # abre la vista que contiene cada elemento (sin efecto en páginas sin vistas)
URL = 'file://' + os.path.abspath(sys.argv[1]); R = []
def ok(c, cond, d=''): R.append(cond); print(f"[{'PASS' if cond else 'FAIL'}] {c}" + (f' — {d}' if d else ''))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None, args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 375, 'height': 812}, is_mobile=True, has_touch=True, locale='es-CO'); pg.goto(URL)
    def typ(sel, txt):
        pg.fill(sel, ''); pg.click(sel); pg.keyboard.type(txt, delay=20); return pg.input_value(sel)
    inputs = pg.evaluate("[...document.querySelectorAll('input')].filter(e=>!['checkbox','file','date'].includes(e.type)&&!['pdv','site','city','tech','notes'].includes(e.id)&&!e.id.startsWith('survey')&&!e.hasAttribute('data-texto')).map(e=>[e.id||e.closest('label')?.textContent?.slice(0,12),e.type,e.inputMode])")
    bad = [i for i in inputs if i[1] == 'number' or i[2] != 'decimal']
    ok('Todos los campos numéricos visibles: inputmode=decimal y sin type=number', not bad, f'{len(inputs)} campos; no conformes: {bad[:5]}')
    pg.locator('#nav button').nth(1).click()
    v = typ('#m_q', '1000,5'); typ('#m_w', '30'); typ('#m_h', '30')
    t = pg.inner_text('#mresult')
    ok('M02: teclear «1000,5» → 1000.5 y calcula', v == '1000.5' and '1.032,77' in t, f'campo={v!r} · {t.splitlines()[3] if len(t.splitlines())>3 else t}')
    ok('aria-invalid=false en valor válido', pg.get_attribute('#m_q', 'aria-invalid') == 'false')
    v = typ('#m_q', '1.000,5'); t = pg.inner_text('#mresult')
    ok('«1.000,5» (miles + decimal) → marcado inválido y sin cálculo', pg.get_attribute('#m_q', 'aria-invalid') == 'true' and 'válidos' in t, f'campo={v!r}')
    ok('Mensaje de validación del navegador presente', pg.evaluate("document.getElementById('m_q').validationMessage") != '', pg.evaluate("document.getElementById('m_q').validationMessage"))
    v = typ('#m_q', '1.900'); t = pg.inner_text('#mresult')
    q = re.search(r'Velocidad media\s*\n?([\d.,]+) FPM', t)
    ok('RIESGO «1.900» (miles es-CO) → ¿se advierte?', pg.get_attribute('#m_q', 'aria-invalid') == 'true' or 'miles' in t.lower(),
       f'aria-invalid={pg.get_attribute("#m_q", "aria-invalid")} · resultado: {t.strip()[:110]!r}')
    for txt, exp_v, exp_inv in (('1,500', '1.5000', 'false'), ('12,750', '12.7500', 'false'), ('1.500', '1.500', 'true')):
        v = typ('#m_q', txt)
        ok(f'R-15b teclear «{txt}» → {exp_v} aria-invalid={exp_inv}', v == exp_v and pg.get_attribute('#m_q', 'aria-invalid') == exp_inv, f'{v!r} {pg.get_attribute("#m_q", "aria-invalid")}')
    v = typ('#m_q', ',5'); ok('«,5» → 0.5 / .5 válido', v in ('.5', '0.5') and pg.get_attribute('#m_q', 'aria-invalid') == 'false', repr(v))
    v = typ('#m_q', '1,2,3'); ok('«1,2,3» → inválido', pg.get_attribute('#m_q', 'aria-invalid') == 'true', repr(v))
    v = typ('#m_q', 'abc'); ok('«abc» → inválido', pg.get_attribute('#m_q', 'aria-invalid') == 'true', repr(v))
    # M01 lecturas con coma
    pg.locator('#nav button').nth(0).click(); ed = pg.locator('#editor')
    ed.get_by_label('Ancho (cm)').click(); pg.keyboard.type('60,5'); ed.get_by_label('Alto (cm)').click(); pg.keyboard.type('40')
    for i, x in enumerate(['500,5', '520', '480', '500']): ed.get_by_label(f'P{i+1} (FPM)').click(); pg.keyboard.type(x)
    s = pg.inner_text('#individual'); ref = 0.605 * 0.40 / 0.3048 ** 2 * (500.5 + 520 + 480 + 500) / 4
    ok('M01: ancho «60,5» y lectura «500,5»', f'{ref:,.1f}'.replace(',', 'X').replace('.', ',').replace('X', '.') in s, f'{s} · ref {ref:.2f}')
    # M10 W/kW con coma
    pg.locator('#nav button').nth(9).click()
    typ('#m_pa', '2,5'); t = pg.inner_text('#mresult')
    ok('M10: potencia «2,5» kW con selector de unidad', re.search(r'kWh/día\s+30,00', t) is not None, re.search(r'kWh/día[^\n]*', t).group(0))
    # Diagnóstico con coma y negativo
    typ('#d_temp_m', '-2,5'); typ('#d_temp_t', '24'); d = pg.inner_text('#diagResult')
    ok('Diagnóstico: temperatura «-2,5»', 'Temperatura ambiente: Dentro del límite' in d, [l for l in d.splitlines() if 'Temperatura' in l][0][:80])
    # Persistencia: guardar con coma y reabrir
    pg.locator('#nav button').nth(1).click(); typ('#m_q', '1500,25'); typ('#m_w', '30'); typ('#m_h', '30')
    pg.locator('#nav button').nth(0).click(); pg.fill('#pdv', 'COMA')
    pg.evaluate("()=>{data[0]=Object.assign(fresh(),{w:'60',h:'40',n:1,v:Array(25).fill('').map((x,i)=>i?'':'500')});num=1;active=0;render()}")
    pg.locator('#nav button').nth(1).click(); pg.click('#saveRecord')
    pg.locator('#history button', has_text='Abrir').last.click(); pg.wait_for_timeout(200)
    ok('Historial: valor «1500,25» guardado como 1500.25 y restaurado', pg.input_value('#m_q') == '1500.25', pg.input_value('#m_q'))
    b.close()
print(f"\nResumen: {sum(R)}/{len(R)} PASS"); sys.exit(0 if all(R) else 1)
