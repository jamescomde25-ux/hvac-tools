"""Auditoría independiente del diagnóstico modular de ChatGPT (module 100, prefijo md*).
Uso: python3 f2_chatgpt.py candidata.html"""
import sys, json, re
from playwright.sync_api import sync_playwright
F = sys.argv[1]; res = []
def check(n, ok, d=''):
    res.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + n + (' — ' + str(d)[:500] if d and not ok else ''))
A = lambda w, h: w * h / 929.0304
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome')
    ctx = b.new_context(viewport={'width': 375, 'height': 900}); pg = ctx.new_page()
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
    pg.goto('file://' + F); pg.evaluate('localStorage.clear()'); pg.reload(); pg.evaluate("showView('diagnostic')")
    ed = pg.locator('#mdEditor')
    # A. real typing through the UI
    ed.get_by_role('button', name='+ Agregar sistema de extracción').click()
    ed.get_by_role('button', name='+ Agregar campana').click()
    ed.get_by_role('button', name='+ Agregar filtro').click()
    item = ed.locator('.md-item', has=pg.locator('h4', has_text='Filtro 1')).last
    item.get_by_label('Ancho interior (cm)').first.fill('50'); item.get_by_label('Alto interior (cm)').first.fill('50')
    item.get_by_label(re.compile('^Factor Ak')).fill('0,8')
    item.get_by_label('Toma 1 (FPM)').first.fill('200')
    st = pg.evaluate('mdData.extraccion[0].campanas[0].filtros[0]')
    check('A1 escritura en la interfaz llega al estado (coma → punto)', st['a'] == '50' and st['ak'] == '0.8' and st['vias'][0][0] == '200', st)
    out = item.locator('.md-result').first.inner_text()
    check('A2 resultado en vivo de la cara = A·Ak·V', ('%.1f' % (A(50, 50) * 0.8 * 200)).replace('.', ',') in out, out)
    pg.evaluate("mdData.extraccion[0].fuente='filtros';mdData.extraccion[0].nombre='E1';mdRender()")
    # B. extraction only (no mechanical makeup air)
    rep = pg.evaluate('mdReport(mdData)')
    bal = rep.split('BALANCE MECÁNICO')[1] if 'BALANCE MECÁNICO' in rep else ''
    check('B solo extracción: el balance muestra el total de extracción e indica inyección no registrada (sin inferir 0 %)',
          re.search(r'Extracción: [\d.,]+ CFM', bal) is not None and 'no registrada' in bal, bal.strip()[:300])
    # C. duplicate names -> reason stated
    pg.evaluate("mdData.extraccion.push(mdCopy(mdData.extraccion[0]));mdData.inyeccion.push(mdSystem('in'));let i=mdData.inyeccion[0];i.nombre='I1';i.fuente='ducto';Object.assign(i.medicion,{a:'50',b:'50',lecturas:['300']});mdRender()")
    rep = pg.evaluate('mdReport(mdData)')
    check('C nombres repetidos: el informe dice por qué no hay balance', re.search(r'nombre|identificaci', rep.split('BALANCE MECÁNICO')[1], re.I) is not None, rep.split('BALANCE MECÁNICO')[1][:200])
    pg.evaluate("mdData.extraccion[1].nombre='E2';mdRender()")
    rep = pg.evaluate('mdReport(mdData)')
    exp_e = 2 * A(50, 50) * 0.8 * 200; exp_i = A(50, 50) * 300
    m = re.search(r'Extracción ([\d.,]+) CFM · Inyección ([\d.,]+) CFM', rep)
    g = lambda s: float(s.replace('.', '').replace(',', '.'))
    check('C2 balance con dos extracciones y una inyección', m and abs(g(m.group(1)) - exp_e) < 0.11 and abs(g(m.group(2)) - exp_i) < 0.11, rep[-300:])
    # D. NEMA thresholds
    pg.evaluate("Object.assign(mdData.extraccion[0].electrico,{fases:'3',v1:'460',v2:'460',v3:'483',a1:'10',a2:'10',a3:'10',fp:'0.85'});mdRender()")
    el = pg.evaluate('mdElectrical(mdData.extraccion[0])')
    check('D desbalance de tensión 3,3 %: advierte según NEMA MG 1 (>1 % reducir carga, >5 % no operar)', re.search(r'NEMA|reduc|no operar', el, re.I) is not None, el)
    # E. draft persistence and tampered draft
    pg.locator('#mdEditor input').first.fill('E1')  # escritura real -> mdPersist
    pg.reload(); pg.evaluate("showView('diagnostic')")
    check('E1 borrador restaurado tras recarga', pg.evaluate('mdData.extraccion.length') == 2)
    keys = pg.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('hvac08_modular_draft_v1'))")
    pg.evaluate("localStorage.setItem(%s,'{\"v\":1,\"extraccion\":\"x\"}')" % json.dumps(keys[0])); pg.reload(); pg.evaluate("showView('diagnostic')")
    check('E2 borrador alterado se ignora sin errores', pg.evaluate('mdData.extraccion.length') == 0 and not errs, errs)
    # F. many systems saved into survey
    pg.evaluate("$('surveyNew').click()"); pg.fill('#surveyPdv', 'PDV-MULTI'); pg.evaluate("showView('diagnostic')")
    pg.evaluate("""for(const k of ['extraccion','inyeccion'])for(let n=0;n<6;n++){const s=mdSystem(k);s.nombre=k+n;s.fuente='ducto';Object.assign(s.medicion,{a:'40',b:'40',lecturas:['500','520','510']});s.equipo.modelo='<img src=x onerror="window.__x=1">';mdData[k].push(s)};mdData.zonas.push({nombre:'<svg onload="window.__x=1">',temp:'30',hr:'',hora:'',notas:''});mdRender()""")
    pg.click('#mdSave'); pg.evaluate("$('surveySave').click()")
    pg.reload()
    ok = pg.evaluate("(()=>{const s=JSON.parse(localStorage.getItem('hvac08_surveys_v2'))||[];const it=s[0]?.items?.[0];return !!it&&it.module===100&&it.inputs.extraccion.length===6&&it.inputs.inyeccion.length===6&&!surveyBlocked})()")
    check('F1 6+6 sistemas guardados y recargados sin bloqueo', ok)
    pg.evaluate("surveyOpen(JSON.parse(JSON.stringify(surveys[0])))")
    pg.evaluate("window.print=()=>{}"); pg.evaluate("$('surveyPrint').click()")
    pr = pg.inner_text('#surveyPrintPage')
    check('F2 PDF incluye balance de 12 sistemas', 'Reposición 100' in pr, pr[-300:])
    check('F3 XSS en modelo y zona no se ejecuta', not pg.evaluate('window.__x') and pg.evaluate("document.querySelectorAll('#surveyPrintPage img,#surveyItems img,#mdEditor img,svg[onload]').length") == 0)
    # G. import module 100: valid and malformed
    sv = pg.evaluate('surveys[0]')
    open('/tmp/_md_ok.json', 'w').write(json.dumps(dict(sv, id='imp-ok')))
    bad = json.loads(json.dumps(sv)); bad['id'] = 'imp-bad'; bad['items'][0]['inputs']['extraccion'][0]['fuente'] = 'inventada'
    open('/tmp/_md_bad.json', 'w').write(json.dumps(bad))
    pg.set_input_files('#surveyImport', '/tmp/_md_ok.json'); pg.wait_for_timeout(300)
    check('G1 importa levantamiento con module 100', pg.evaluate("survey&&survey.id==='imp-ok'"))
    pg.set_input_files('#surveyImport', '/tmp/_md_bad.json'); pg.wait_for_timeout(300)
    check('G2 rechaza module 100 alterado (fuente inventada)', pg.evaluate("survey.id!=='imp-bad'"), pg.inner_text('#surveyStatus'))
    # H. mobile
    pg.evaluate("window.dispatchEvent(new Event('afterprint'));document.body.classList.remove('survey-print');$('surveyPrintPage').hidden=true")
    pg.evaluate("showView('diagnostic')"); pg.evaluate("mdOpenItem(surveys[0].items[0],0)")
    sw = pg.evaluate('document.documentElement.scrollWidth')
    small = pg.evaluate("[...document.querySelectorAll('#mdEditor button,#mdEditor input,#mdEditor select')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<40).map(e=>e.textContent||e.closest('label')?.firstChild?.textContent).slice(0,5)")
    check('H móvil 375 px: sin desbordamiento; controles ≥40 px', sw <= 375 and not small, (sw, small))
    pg.screenshot(path='/tmp/g_movil.png', full_page=True)
    check('I sin errores de JavaScript', not errs, errs)
    ctx.close(); b.close()
print(f'Resumen: {sum(res)}/{len(res)} PASS')
