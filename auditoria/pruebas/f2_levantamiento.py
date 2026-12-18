"""F2/F3: levantamiento modular (module 100). Uso: python3 f2_levantamiento.py candidata.html"""
import sys, json, math, re
from playwright.sync_api import sync_playwright
F = sys.argv[1]
res = []
def check(n, ok, d=''):
    res.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + n + (' — ' + str(d)[:400] if d and not ok else ''))
def num(txt, pat):
    m = re.search(pat, txt)
    return float(m.group(1).replace('.', '').replace(',', '.')) if m else None
A = lambda w, h: w * h / 929.0304
Q_FIL = A(50, 50) * 0.8 * 205            # cada filtro
Q_EXT = 2 * Q_FIL
Q_BOCA = A(60, 40) * 1050                # bruta
Q_INJ = A(60, 60) * 0.7 * 400
VM = (220 + 218 + 226) / 3; VU = 100 * max(abs(v - VM) for v in (220, 218, 226)) / VM
P = math.sqrt(3) * VM * 10 * 0.85

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome')
    ctx = b.new_context(viewport={'width': 375, 'height': 900}); pg = ctx.new_page()
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    answers = []
    pg.on('dialog', lambda d: d.accept(answers.pop(0) if answers and d.type == 'prompt' else (None if d.type != 'prompt' else 'Cocina principal')))
    pg.goto('file://' + F); pg.evaluate('localStorage.clear()'); pg.reload(); pg.evaluate("showView('diagnostic')")
    sysbox = lambda i: pg.locator('#levForm fieldset.lev-sys').nth(i)
    def fill(box, label, val, n=0): box.get_by_label(label, exact=True).nth(n).fill(val)
    # --- extraction system: 2 filters + boca + duct
    e = sysbox(0)
    fill(e, 'Nombre / ubicación', 'Campana línea caliente')
    fill(e, 'Ancho (cm)', '50'); fill(e, 'Alto (cm)', '50'); fill(e, 'Ak (0–1; vacío = área bruta)', '0,8')
    for i, v in enumerate(['200', '220', '210', '190']): fill(e, f'FPM {i+1}', v)
    e.get_by_role('button', name='+ Agregar filtro / rejilla / boca').click(); e = sysbox(0)
    fill(e, 'Ancho (cm)', '50', 1); fill(e, 'Alto (cm)', '50', 1); fill(e, 'Ak (0–1; vacío = área bruta)', '0.8', 1)
    for i, v in enumerate(['200', '220', '210', '190']): fill(e, f'FPM {i+1}', v, 1)
    e.get_by_role('button', name='+ Agregar filtro / rejilla / boca').click(); e = sysbox(0)
    e.get_by_label('Tipo', exact=True).nth(2).select_option('boca'); e = sysbox(0)
    fill(e, 'Ancho (cm)', '60', 2); fill(e, 'Alto (cm)', '40', 2)
    fill(e, 'FPM 1', '1000', 2); fill(e, 'FPM 2', '1100', 2)
    fill(e, 'Caudal por recorrido en ducto (CFM; desde 01 Caudal)', '900')
    e.locator('summary', has_text='Equipo, transmisión').click()
    fill(e, 'Marca', 'MarcaX'); fill(e, 'Modelo (placa)', 'M-1')
    for l, v in [('V12 (V)', '220'), ('V23 (V)', '218'), ('V31 (V)', '226'), ('I1 (A)', '10'), ('I2 (A)', '11'), ('I3 (A)', '9'),
                 ('Factor de potencia (0–1; opcional)', '0,85'), ('Corriente de placa (A; opcional)', '12')]: fill(e, l, v)
    out = e.locator('pre.lev-out').inner_text()
    check('1a filtros con Ak: caudal del sistema = 2 × A·Ak·FPM̄', abs(num(out, r'Caudal del sistema \(Filtros / rejillas\): ([\d.,]+)') - Q_EXT) < 1, out)
    check('1b boca sin Ak: verificación cruzada rotulada, no sumada', 'Verificación cruzada Boca de campana' in out and 'no se suma' in out and abs(num(out, r'Boca de campana: ([\d.,]+) CFM') - Q_BOCA) < 1, out)
    check('1c cara sin Ak rotulada «estimación con área bruta»', 'área bruta' in out)
    check('1d ducto 900 como verificación cruzada', abs(num(out, r'Recorrido en ducto \(M01\): ([\d.,]+) CFM') - 900) < 0.6)
    check('1e desbalance de tensión NEMA y aviso >1 %', abs(num(out, r'Desbalance de tensión: ([\d.,]+) %') - VU) < 0.01 and 'reducir carga' in out, out)
    check('1f desbalance de corriente 10 %', abs(num(out, r'Desbalance de corriente: ([\d.,]+) %') - 10) < 0.06)
    check('1g potencia √3·V̄·Ī·FP y % de placa', abs(num(out, r'P ≈ ([\d.,]+) kW') - P / 1000) < 0.006 and abs(num(out, r'carga ([\d.,]+) %') - 100 * 11 / 12) < 0.6, out)
    # change source to boca -> balance uses boca, filters become cross-check
    e.get_by_label('Fuente del caudal del sistema').select_option('boca'); out = sysbox(0).locator('pre.lev-out').inner_text()
    check('1h cambiar fuente a boca: el sistema usa la boca y marca ESTIMADO', abs(num(out, r'Caudal del sistema \(Boca de campana\): ([\d.,]+)') - Q_BOCA) < 1 and 'ESTIMADO' in out, out)
    sysbox(0).get_by_label('Fuente del caudal del sistema').select_option('terminales')
    # --- injection: 4-way diffuser, 8 readings
    i_ = sysbox(1)
    check('2a inyección: sin opciones filtro/boca', i_.get_by_label('Tipo', exact=True).first.locator('option').all_inner_texts() == ['Rejilla fija', 'Rejilla regulable', 'Difusor 4 vías', 'Salida / descarga']
          and 'Boca de campana' not in i_.get_by_label('Fuente del caudal del sistema').locator('option').all_inner_texts())
    i_.get_by_label('Tipo', exact=True).first.select_option('4vias'); i_ = sysbox(1)
    fill(i_, 'Nombre / ubicación', 'Inyección cocina'); fill(i_, 'Ancho (cm)', '60'); fill(i_, 'Alto (cm)', '60'); fill(i_, 'Ak (0–1; vacío = área bruta)', '0,7')
    for _ in range(4): i_.get_by_role('button', name='+ lectura').click(); i_ = sysbox(1)
    for k, v in enumerate(['380', '420', '390', '410', '400', '400', '395', '405']): fill(i_, f'FPM {k+1}', v)
    out = i_.locator('pre.lev-out').inner_text()
    check('2b 4 vías: promedio de todas las lecturas (no suma de vías)', abs(num(out, r'Caudal del sistema \(Filtros / rejillas\): ([\d.,]+)') - Q_INJ) < 1, out)
    # --- zones and conclusions
    z = pg.locator('.lev-zone').first; z.get_by_label('Temperatura (°C)').fill('32,5'); z.get_by_label('HR (%; opcional)').fill('60')
    pg.get_by_role('button', name='+ Agregar zona').click(); z2 = pg.locator('.lev-zone').nth(1); z2.get_by_label('Zona').fill('Salón'); z2.get_by_label('Temperatura (°C)').fill('24')
    pg.get_by_label('Hallazgos').fill('Filtros saturados.'); pg.get_by_label('Recomendaciones').fill('Cambiar filtros.')
    bal = pg.inner_text('#levBalance')
    check('3a balance neto = inyección − extracción (solo fuentes elegidas)', abs(num(bal, r'Balance neto \(inyección − extracción\): (-?[\d.,]+)') - (Q_INJ - Q_EXT)) < 1.5, bal)
    check('3b reposición % y aviso de presión positiva', abs(num(bal, r'Reposición: ([\d.,]+) %') - 100 * Q_INJ / Q_EXT) < 0.06 and 'presión positiva' in bal, bal)
    check('3c sin ESTIMADO cuando las fuentes elegidas tienen Ak', 'ESTIMADO' not in bal)
    # thousands guard & invalid Ak
    fill(sysbox(0), 'Ak (0–1; vacío = área bruta)', '1,2', 1)
    check('4a Ak > 1 rechazado en la cara', 'Ak inválido' in sysbox(0).locator('pre.lev-out').inner_text())
    fill(sysbox(0), 'Ak (0–1; vacío = área bruta)', '0,8', 1)
    fill(sysbox(0), 'Caudal por recorrido en ducto (CFM; desde 01 Caudal)', '1.200')
    st = pg.inner_text('#levStatus')
    check('4b separador de miles «1.200» advertido', 'Quiso decir' in st, st)
    fill(sysbox(0), 'Caudal por recorrido en ducto (CFM; desde 01 Caudal)', '900')
    # mobile
    sw = pg.evaluate('document.documentElement.scrollWidth')
    small = pg.evaluate("[...document.querySelectorAll('#levantamiento button,#levantamiento input,#levantamiento select')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<40).length")
    check('5 móvil 375 px: sin desbordamiento; controles ≥40 px', sw <= 375 and small == 0, (sw, small))
    pg.screenshot(path='/tmp/f2_movil.png', full_page=True)
    # --- add to survey without open survey
    pg.click('#levAdd'); check('6a sin levantamiento abierto: pide abrir uno', 'Abra o cree' in pg.inner_text('#levStatus'))
    pg.evaluate("$('surveyNew').click()"); pg.fill('#surveyPdv', 'PDV-F2'); pg.evaluate("showView('diagnostic')")
    answers.append('Cocina principal'); pg.click('#levAdd')
    check('6b agregado al informe', pg.evaluate("survey.items.length===1&&survey.items[0].module===100&&survey.items[0].equipment==='Cocina principal'"), pg.inner_text('#levStatus'))
    pg.evaluate("$('surveySave').click()")
    stored = json.loads(pg.evaluate("localStorage.getItem('hvac08_surveys_v2')") or '[]')
    check('6c guardado en hvac08_surveys_v2 con inputs estructurados', stored and stored[0]['items'][0]['inputs']['v'] == 1 and len(stored[0]['items'][0]['inputs']['sistemas']) == 2)
    pg.reload()
    check('6d tras recarga: válido, sin bloqueo', pg.evaluate('surveys.length===1&&!surveyBlocked'))
    # edit roundtrip
    pg.evaluate("surveyOpen(JSON.parse(JSON.stringify(surveys[0])))")
    pg.locator('#surveyItems button', has_text='Editar medición y recalcular').first.click()
    check('7a editar: carga el formulario modular', pg.input_value('#levForm fieldset.lev-sys >> nth=0 >> input >> nth=0') == 'Campana línea caliente' and 'Actualizar' in pg.inner_text('#levAdd'))
    fill(sysbox(0), 'Caudal por recorrido en ducto (CFM; desde 01 Caudal)', '950')
    answers.append('Cocina principal'); pg.click('#levAdd')
    check('7b actualizar reemplaza el ítem (no duplica)', pg.evaluate("survey.items.length===1&&survey.items[0].inputs.sistemas[0].ductoQ==='950'"))
    # print text
    rep = pg.evaluate('survey.items[0].result')
    check('8 informe contiene secciones y balance', all(k in rep for k in ['Extracción · Campana línea caliente', 'Inyección · Inyección cocina', 'Balance', 'Temperaturas por zona', 'Cocina: 32,5 °C · 60 % HR', 'Hallazgos', 'Recomendaciones']), rep)
    pg.evaluate("window.print=()=>{window.__printed=document.getElementById('surveyPrintPage').innerText}")
    pg.evaluate("$('surveyPrint').click()")
    pr = pg.evaluate('window.__printed') or ''
    check('8b PDF: título y contenido del levantamiento', 'Levantamiento técnico modular' in pr and 'Balance neto' in pr, pr[:300])
    # XSS
    pg.evaluate("window.__x=0")
    fill(sysbox(0), 'Nombre / ubicación', '<img src=x onerror="window.__x=1">'); pg.get_by_label('Hallazgos').fill('<svg onload="window.__x=1">')
    answers.append('<img src=x onerror="window.__x=1">'); pg.click('#levAdd'); pg.wait_for_timeout(200)
    pg.evaluate("$('surveyPrint').click()")
    check('9 XSS en nombres y textos: no se ejecuta', pg.evaluate('window.__x') == 0 and pg.evaluate("document.querySelectorAll('#levantamiento img,#surveyItems img,#surveyPrintPage img').length") == 0)
    # validator
    bad = pg.evaluate("""(()=>{const base=JSON.parse(JSON.stringify(survey.items[0]));const t=(fn)=>{const y=JSON.parse(JSON.stringify(base));fn(y.inputs);return surveyInputs(y)};
      return {ok:t(()=>{}),extra:t(x=>x.hack=1),fuente:t(x=>x.sistemas[0].fuente='x'),num:t(x=>x.sistemas[0].ductoQ='abc'),lect:t(x=>x.sistemas[0].caras[0].lect=Array(51).fill('1')),
      tipo:t(x=>x.sistemas[1].caras[0].tipo='filtro'),fases:t(x=>x.sistemas[0].V=['1','2']),largo:t(x=>x.hallazgos='a'.repeat(2001)),v:t(x=>x.v=2)}})()""")
    check('10 validador module 100: acepta el válido y rechaza 8 alteraciones', bad['ok'] and not any(v for k, v in bad.items() if k != 'ok'), bad)
    check('11 sin errores de JavaScript', not errs, errs)
    ctx.close(); b.close()
print(f'Resumen: {sum(res)}/{len(res)} PASS')
