"""Flujo de levantamientos de restaurante (feature/restaurant-surveys). Uso: python3 encuestas.py /ruta/index.html"""
import json, re, os, sys, tempfile
from playwright.sync_api import sync_playwright
import vistas  # abre la vista que contiene cada elemento (sin efecto en páginas sin vistas)
URL = 'file://' + os.path.abspath(sys.argv[1]); R = []
def ok(c, cond, d=''): R.append(bool(cond)); print(f"[{'PASS' if cond else 'FAIL'}] {c}" + (f' — {d}' if d else ''))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None, args=['--no-sandbox'])
    ctx = b.new_context(accept_downloads=True, viewport={'width': 375, 'height': 812}, is_mobile=True, has_touch=True, locale='es-CO')
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    answers = []
    pg.on('dialog', lambda d: d.accept(answers.pop(0)) if d.type == 'prompt' and answers else d.accept())
    pg.goto(URL)
    pg.click('#surveyNew')
    ok('Nuevo levantamiento abre el editor y la captura', pg.is_visible('#surveyEditor') and pg.is_visible('#surveyCapture'))
    pg.fill('#surveyPdv', 'PDV-777'); pg.fill('#surveySite', 'Restaurante Prueba'); pg.fill('#surveyCity', 'Bogotá'); pg.fill('#surveyProvider', 'Proveedor X')
    # ítem 1: M02
    pg.locator('#nav button').nth(1).click()
    for k, v in (('q', '1000'), ('w', '30'), ('h', '30')): pg.fill(f'#m_{k}', v)
    pg.fill('#surveyEquipment', 'Extractor campana 1'); pg.fill('#surveyItemNotes', 'Rejilla sucia'); pg.click('#surveyAdd')
    ok('Agregar ítem M02', '1.032,26' in pg.inner_text('#surveyItems'), pg.inner_text('#surveyCaptureStatus'))
    # ítem inválido
    pg.fill('#m_w', '0'); pg.fill('#surveyEquipment', 'X'); pg.click('#surveyAdd')
    ok('No agrega un cálculo inválido', 'válido' in pg.inner_text('#surveyCaptureStatus') and pg.locator('#surveyItems > div').count() == 1, pg.inner_text('#surveyCaptureStatus'))
    # ítem 2: M01
    pg.locator('#nav button').nth(0).click(); ed = pg.locator('#editor'); pg.select_option('#num', '1')
    ed.get_by_label('Ancho (cm)').fill('60'); ed.get_by_label('Alto (cm)').fill('40')
    for i, v in enumerate(['500', '520', '480', '500']): ed.get_by_label(f'P{i+1} (FPM)').fill(v)
    pg.fill('#surveyEquipment', 'Inyección cocina'); pg.click('#surveyAdd')
    ok('Agregar ítem M01', pg.locator('#surveyItems > div').count() == 2 and '1.291,7' in pg.inner_text('#surveyItems'))
    # ítem 3: diagnóstico
    pg.fill('#d_ext_m', '1800'); pg.fill('#d_ext_t', '2000'); pg.fill('#d_ext_p', '5')
    answers[:] = ['Zona de cocción', 'Revisar poleas']; pg.click('#surveyDiagAdd')
    ok('Agregar diagnóstico', 'Diagnóstico técnico' in pg.inner_text('#surveyItems') and re.search(r'(Caudal de e|E)xtracción: Inferior al objetivo', pg.inner_text('#surveyItems')))
    # guardar, recargar, abrir
    pg.click('#surveySave'); saved = pg.inner_text('#surveyStatus')
    pg.reload(); lst = pg.inner_text('#surveyList')
    ok('Guardar y persistir tras recargar', 'guardado' in saved.lower() and 'PDV-777' in lst and ('3 ítems' in lst or '3 mediciones' in lst), lst)
    pg.locator('#surveyList button').first.click()
    ok('Abrir levantamiento guardado', pg.input_value('#surveyProvider') == 'Proveedor X' and pg.locator('#surveyItems > div').count() == 3)
    # exportar / importar
    with pg.expect_download() as dl: pg.click('#surveyExport')
    path = dl.value.path(); x = json.load(open(path))
    ok('Exportar JSON', x['Pdv'] == 'PDV-777' and len(x['items']) == 3 and x['schemaVersion'] in (1, 2))
    pg2 = ctx.new_page(); pg2.on('dialog', lambda d: d.accept()); pg2.goto(URL)
    pg2.evaluate("localStorage.removeItem('hvac08_surveys_v1');localStorage.removeItem('hvac08_surveys_v2')"); pg2.reload()
    pg2.set_input_files('#surveyImport', path); pg2.wait_for_timeout(300)
    ok('Importar JSON como borrador', pg2.locator('#surveyItems > div').count() == 3, pg2.inner_text('#surveyStatus'))
    # XSS en levantamiento importado
    evil = dict(x); evil['Site'] = '<img src=x onerror="window.__p=1">'; evil['items'] = [dict(x['items'][0], equipment='<img src=x onerror="window.__p=1">', result='<b>r</b>')]
    f = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False); json.dump(evil, f); f.close()
    pg2.evaluate('window.__p=0'); pg2.set_input_files('#surveyImport', f.name); pg2.wait_for_timeout(300)
    pg2.click('#surveySave'); pg2.reload(); pg2.locator('#surveyList button').first.click(); pg2.wait_for_timeout(200)
    ok('Levantamiento con HTML malicioso: se muestra como texto, no se ejecuta', pg2.evaluate('window.__p') != 1 and pg2.evaluate('document.images.length') == 0 and '<img' in pg2.inner_text('#surveyList'))
    bad = dict(x); bad['items'] = [dict(x['items'][0], module=99)]; json.dump(bad, open(f.name, 'w')); pg2.set_input_files('#surveyImport', f.name); pg2.wait_for_timeout(300)
    ok('Importación con módulo inválido rechazada', 'incompatible' in pg2.inner_text('#surveyStatus').lower(), pg2.inner_text('#surveyStatus'))
    # impresión
    pg.evaluate("window.print=()=>{window.__printed={cls:document.body.classList.contains('survey-print'),h1:document.querySelector('#surveyPrintPage h1')?.textContent,secs:document.querySelectorAll('#surveyPrintPage section').length};window.dispatchEvent(new Event('afterprint'))}")
    pg.click('#surveyPrint'); pr = pg.evaluate('window.__printed')
    ok('Imprimir: arma informe con 3 secciones y modo survey-print durante print()', pr and pr['cls'] and pr['secs'] == 3, str(pr))
    ok('Imprimir: limpia el modo al terminar', not pg.evaluate("document.body.classList.contains('survey-print')"))
    # ---- Comparativo Antes/Después dentro del levantamiento (si existe) ----
    if pg.evaluate("typeof surveyComparison==='function'"):
        pg.locator('#quick a').first.click() if pg.locator('#quick a').count() else None
        pg.locator('#nav button').nth(0).click(); ed = pg.locator('#editor'); pg.select_option('#num', '1')
        for vals, et in ((['500', '520', '480', '500'], 'Antes'), (['600', '620', '580', '600'], 'Después')):
            pg.locator('#nav button').nth(0).click()  # volver a la vista de calculadoras (elegir la etapa abre el informe)
            ed.get_by_label('Ancho (cm)').fill('60'); ed.get_by_label('Alto (cm)').fill('40')
            for i, v in enumerate(vals): ed.get_by_label(f'P{i+1} (FPM)').fill(v)
            pg.fill('#surveyEquipment', 'Extractor E-1'); pg.click('#surveyAdd')
            sel = pg.locator('#surveyItems select').last; sel.select_option(et)
        cmp = pg.inner_text('#surveyItems')
        ok('Comparativo Antes/Después en el levantamiento (1.291,7 → 1.550,0 CFM, +20,0 %)', 'Antes 1.291,7 CFM · Después 1.550,0 CFM · Diferencia 258,3 CFM' in cmp and 'Variación 20,0 %' in cmp, [l for l in cmp.splitlines() if 'Extractor E-1:' in l][:1])
        with pg.expect_download() as dl3: pg.click('#surveyExport')
        y = json.load(open(dl3.value.path())); y['items'][-1]['phase'] = '<b>x</b>'
        f3 = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False); json.dump(y, f3); f3.close()
        pg.set_input_files('#surveyImport', f3.name); pg.wait_for_timeout(300)
        ok('Etapa inválida en importación → rechazada', 'incompatible' in pg.inner_text('#surveyStatus').lower(), pg.inner_text('#surveyStatus'))
    # Registro de campo anterior
    ok('Registro de campo (guardar Antes/Después) sigue accesible', pg.is_visible('#saveRecord'), 'sección #fieldwork oculta, sin enlace')
    ok('Transferir caudal total a otro módulo sigue accesible', pg.is_visible('#transfer'))
    ok('Sin errores de JavaScript', not errs, '; '.join(errs)[:150])
    b.close()
print(f"\nResumen: {sum(R)}/{len(R)} PASS"); sys.exit(0 if all(R) else 1)
