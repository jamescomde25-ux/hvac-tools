"""M03: selector de relación, modos ancho/alto fijo y evaluación de ducto existente.
Uso: python3 m03_relacion.py candidata.html
"""
import sys, math, re, json
from playwright.sync_api import sync_playwright

F = sys.argv[1]
CM2 = 929.0304
res = []
def check(n, ok, d=''):
    res.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + n + (' — ' + str(d) if d and not ok else ''))

def nums(txt, label):
    """Value printed after `label` in the result panel (es-CO format)."""
    m = re.search(re.escape(label) + r'\s*\n?\s*(-?[\d.]+,\d+)', txt)
    return float(m.group(1).replace('.', '').replace(',', '.')) if m else None

def close(a, b, tol=1e-3):
    return a is not None and abs(a - b) <= max(0.006, tol * abs(b))

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome')
    ctx = b.new_context(); pg = ctx.new_page(); pg.on('dialog', lambda d: d.accept())
    pg.goto('file://' + F); pg.evaluate('localStorage.clear()'); pg.reload()

    def go(): pg.evaluate("typeof showView==='function'&&showView('nav');switchModule(2)")
    def setv(k, v):
        el = pg.locator('#m_' + k)
        if el.evaluate('e=>e.tagName') == 'SELECT': el.select_option(v)
        else: el.fill(str(v))
    def out(): return pg.inner_text('#mresult')
    def hidden(k): return pg.evaluate(f"$('field_{k}').hidden")

    go()
    # 1. Defaults / backward compatible: old-style state {q,v,shape,ratio}
    setv('q', '6000'); setv('v', '1800')
    ar = 6000 / 1800 * CM2
    t = out()
    check('1a área requerida 3096,77 cm²', close(nums(t, 'Área requerida'), ar), t[:200])
    check('1b modo por defecto: relación 1 → cuadrado', close(nums(t, 'Ancho'), math.sqrt(ar)) and close(nums(t, 'Alto'), math.sqrt(ar)))
    check('1c campos existentes ocultos por defecto', hidden('existingW') and hidden('existingShape') and hidden('fixedW'))

    # 2. Ratio buttons 1..4
    for n in (1, 2, 3, 4):
        pg.click(f'#m03ratios button[data-ratio="{n}"]')
        t = out(); w, h = nums(t, 'Ancho'), nums(t, 'Alto')
        check(f'2.{n} botón {n}:1 → ancho {math.sqrt(ar*n):.2f}, alto {math.sqrt(ar/n):.2f}; aria-pressed',
              close(w, math.sqrt(ar * n)) and close(h, math.sqrt(ar / n)) and
              pg.get_attribute(f'#m03ratios button[data-ratio="{n}"]', 'aria-pressed') == 'true' and pg.input_value('#m_ratio') == str(n), (w, h))
    # custom ratio 2.5 with comma
    setv('ratio', '2,5'); t = out()
    check('2.5 relación personalizada 2,5 (coma)', close(nums(t, 'Ancho'), math.sqrt(ar * 2.5)), t[:160])
    setv('ratio', '5'); t = out()
    check('2.6 relación 5:1 → advertencia de relación extrema', 'superior a 4:1' in t)
    setv('ratio', '1')

    # 3. Fixed width / height
    setv('sizeMode', '2')
    check('3a modo ancho: muestra ancho disponible, oculta relación y botones', not hidden('fixedW') and hidden('ratio') and pg.evaluate("$('m03ratios').hidden"))
    setv('fixedW', '80'); t = out()
    check('3b ancho 80 → alto = A/80', close(nums(t, 'Alto'), ar / 80) and close(nums(t, 'Ancho'), 80), t[:200])
    setv('fixedW', '20'); t = out()
    check('3c ancho 20 → alto 154,8: relación 7,7:1 advertida', 'superior a 4:1' in t)
    setv('sizeMode', '3'); setv('fixedH', '40'); t = out()
    check('3d modo alto 40 → ancho = A/40', close(nums(t, 'Ancho'), ar / 40) and close(nums(t, 'Alto'), 40))
    setv('fixedH', ''); t = out()
    check('3e modo alto sin dato: no muestra dimensiones inventadas', nums(t, 'Ancho') is None, t[:200])
    setv('sizeMode', '1')

    # 4. Existing duct — James's case
    setv('existing', '1'); setv('existingShape', '1'); setv('existingW', '50'); setv('existingH', '50'); t = out()
    check('4a Q geométrico 4843,76 CFM', close(nums(t, 'Caudal geométrico a velocidad de diseño (no medido)'), 4843.76, 1e-4), t)
    check('4b velocidad necesaria 2229,67 FPM', close(nums(t, 'Velocidad necesaria para caudal requerido'), 2229.67, 1e-4))
    check('4c existente/requerida 80,73 %', close(nums(t, 'Área existente / requerida'), 80.73, 1e-4))
    check('4d déficit 19,27 %', close(nums(t, 'Déficit de área'), 19.27, 1e-3))
    check('4e alto requerido conservando ancho 50 = 61,94 cm', close(nums(t, 'Alto requerido conservando ancho existente'), ar / 50))
    check('4f aviso: comparación geométrica, no caudal real', 'no determina el caudal real' in t)
    setv('existingW', '70'); t = out()
    check('4g margen cuando área existente > requerida', nums(t, 'Margen de área') is not None and close(nums(t, 'Margen de área'), 100 * 3500 / ar - 100, 1e-3), t)
    # circular existing
    setv('existingShape', '2')
    check('4h existente circular: muestra diámetro, oculta ancho/alto', not hidden('existingD') and hidden('existingW'))
    setv('existingD', '60'); t = out(); ae = math.pi * 60 ** 2 / 4
    check('4i circular Ø60: % y velocidad', close(nums(t, 'Área existente / requerida'), 100 * ae / ar, 1e-3) and close(nums(t, 'Velocidad necesaria para caudal requerido'), 6000 * CM2 / ae, 1e-3), t)
    check('4j circular: sin “conservando ancho”', 'conservando' not in t)
    setv('existingD', ''); t = out()
    check('4k existente incompleto → pide dimensiones', 'Complete dimensiones' in t)

    # 5. Circular design geometry
    setv('existing', '0'); setv('shape', 'c'); t = out()
    check('5a diseño circular: diámetro √(4A/π), oculta relación y modo', close(nums(t, 'Diámetro'), math.sqrt(4 * ar / math.pi)) and hidden('ratio') and hidden('sizeMode') and pg.evaluate("$('m03ratios').hidden"), t[:160])
    check('5b dibujo circular presente', pg.locator('#m03drawing circle').count() == 1)
    setv('shape', 'r')
    check('5c dibujo rectangular con dimensiones', pg.locator('#m03drawing rect').count() == 1 and ' × ' in pg.inner_text('#m03drawing'))

    # 6. Save / restore in history (hvac08) and survey
    setv('existing', '1'); setv('existingShape', '1'); setv('existingW', '50'); setv('existingH', '50')
    pg.evaluate("$('pdv').value='PDV-M03';$('date').value='2026-12-17';$('saveRecord').click()")
    stored = json.loads(pg.evaluate("localStorage.getItem('hvac08')"))
    check('6a registro guardado con campos nuevos', stored and stored[-1]['state']['2'].get('existingW') == '50', stored and stored[-1]['state'].get('2'))
    pg.reload(); go()
    check('6b tras recarga el registro sigue válido (no en cuarentena)', pg.evaluate("records.length") == 1 and (pg.evaluate("localStorage.getItem('hvac08_rechazados')") in (None, '[]')))
    pg.evaluate("[...document.querySelectorAll('#history button')].find(b=>b.textContent==='Abrir').click()")
    t = out()
    check('6c abrir registro restaura evaluación existente', close(nums(t, 'Área existente / requerida'), 80.73, 1e-4) and pg.input_value('#m_existing') == '1', t[:120])
    # legacy M03 record generated by the production file (argv[2]; default /tmp/main_c3e.html)
    prod = sys.argv[2] if len(sys.argv) > 2 else '/tmp/main_c3e.html'
    pp = ctx.new_page(); pp.goto('file://' + prod); pp.evaluate('localStorage.clear()'); pp.reload()
    pp.evaluate("showView('nav');switchModule(2)"); pp.fill('#m_q', '1000'); pp.fill('#m_v', '1000'); pp.fill('#m_ratio', '2')
    pp.evaluate("$('pdv').value='OLD';$('date').value='2026-12-01';$('saveRecord').click()")
    real = pp.evaluate("localStorage.getItem('hvac08')"); pp.close()
    pg.evaluate("localStorage.setItem('hvac08',%s)" % json.dumps(real)); pg.reload(); go()
    ok_load = pg.evaluate('records.length') == 1
    if ok_load:
        pg.evaluate("[...document.querySelectorAll('#history button')].find(b=>b.textContent==='Abrir').click()")
    t = out()
    check('6d registro M03 antiguo carga y calcula igual (relación 2)', ok_load and close(nums(t, 'Ancho'), math.sqrt(CM2 * 2)) and pg.input_value('#m_sizeMode') == '1', (ok_load, t[:120]))

    # 7. Survey item with new fields validates
    ok_sv = pg.evaluate("""(()=>{const y={module:2,phase:'Antes',equipment:'Ducto',notes:'',result:'r',inputs:{q:'6000',v:'1800',shape:'r',ratio:'1',sizeMode:'1',existing:'1',existingShape:'1',existingW:'50',existingH:'50'}};
      return surveyValid({schemaVersion:2,id:'s',Pdv:'P',Site:'',City:'',Date:'2026-12-17',Tech:'',Provider:'',Notes:'',items:[y]})})()""")
    check('7 ítem de levantamiento M03 con campos nuevos es válido', ok_sv)
    ctx.close()

    # 8. Mobile
    ctx = b.new_context(viewport={'width': 375, 'height': 800}); pg = ctx.new_page(); pg.goto('file://' + F)
    pg.evaluate("typeof showView==='function'&&showView('nav');switchModule(2)")
    pg.fill('#m_q', '6000'); pg.fill('#m_v', '1800'); pg.locator('#m_existing').select_option('1'); pg.fill('#m_existingW', '50'); pg.fill('#m_existingH', '50')
    sw = pg.evaluate('document.documentElement.scrollWidth')
    bh = pg.evaluate("Math.min(...[...document.querySelectorAll('#m03ratios button')].map(b=>b.getBoundingClientRect().height))")
    dw = pg.evaluate("$('m03drawing').getBoundingClientRect().right")
    check('8 móvil 375 px: sin desbordamiento, botones ≥40 px, dibujo dentro', sw <= 375 and bh >= 40 and dw <= 375, (sw, bh, dw))
    pg.screenshot(path='/tmp/m03_movil.png', full_page=True)
    ctx.close(); b.close()
print(f'Resumen: {sum(res)}/{len(res)} PASS')
