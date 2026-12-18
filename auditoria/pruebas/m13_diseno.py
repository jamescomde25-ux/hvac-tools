"""M13 Predimensionamiento integrado: referencia independiente (Python) de dsTotals/dsSegmentCalc/dsCritical.
Uso: python3 m13_diseno.py candidata.html"""
import sys, json, math
from playwright.sync_api import sync_playwright
F = sys.argv[1]; res = []
def check(n, ok, d=''):
    res.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + n + (' — ' + str(d)[:400] if d and not ok else ''))
near = lambda a, b, r=1e-6: a is not None and abs(a - b) <= r * max(1, abs(b))
CFM = 0.00047194745
def rho(z, T): return 101325 * (1 - 2.25577e-5 * z) ** 5.25588 / (287.05 * (T + 273.15))
case = {'v': 1, 'local': {'nombre': 'Local', 'ciudad': 'Bogotá', 'hoodMode': 'con', 'largo': '12', 'ancho': '8', 'altura': '3', 'altitud': '2600',
        'temperatura': '26', 'tempExterior': '19', 'tempSuministro': '16', 'ach': '20', 'extraccionAdicional': '150', 'reposicion': '85',
        'transferencia': '200', 'aireExterior': '1800', 'rejillas': '4', 'velRejilla': '500', 'akRejilla': '0.7', 'cargaSensible': '2000',
        'cargaLatente': '500', 'fuenteCriterios': 'ficha'},
        'campanas': [{'nombre': 'C1', 'tipo': 'mural', 'largo': '300', 'fondo': '120', 'altura': '90', 'equipos': 'freidoras', 'modo': 'lineal', 'tasa': '600', 'caudal': '', 'fuente': 'fabricante'},
                     {'nombre': 'C2', 'tipo': 'isla', 'largo': '', 'fondo': '', 'altura': '', 'equipos': 'plancha', 'modo': 'ficha', 'tasa': '', 'caudal': '1200', 'fuente': 'ficha'}],
        'calor': [{'nombre': 'Freidora', 'cantidad': '2', 'sensible': '1500', 'latente': '300', 'simultaneidad': '80', 'fuente': 'ASHRAE'},
                  {'nombre': 'Plancha', 'cantidad': '1', 'sensible': '2500', 'latente': '0', 'simultaneidad': '100', 'fuente': 'ASHRAE'}],
        'trayectos': []}
seg = lambda n, q='', mode='total', forma='r', ancho='', alto='', d='', L='10': {'nombre': n, 'modoCaudal': mode, 'caudal': q, 'forma': forma, 'velocidad': '1800', 'relacion': '2',
        'ancho': ancho, 'alto': alto, 'diametro': d, 'longitud': L, 'temperatura': '30', 'rugosidad': '0.09', 'n90': '2', 'k90': '0.3', 'n45': '0', 'k45': '',
        'k': '0.5', 'fijos': '50', 'fuente': 'SMACNA'}
case['trayectos'] = [{'nombre': 'Principal', 'sistema': 'ex', 'tramos': [seg('A'), seg('B', '1800', 'manual', L='5')]},
                     {'nombre': 'Ramal', 'sistema': 'ex', 'tramos': [seg('A'), seg('C', '1200', 'manual', 'c', L='20')]},
                     {'nombre': 'Iny', 'sistema': 'in', 'tramos': [seg('I', forma='r', ancho='40', alto='30')]}]
# ---- referencia
hood = 3.0 * 600 + 1200; ex = hood + 150; makeup = ex * .85; inj = makeup - 200
vol = 12 * 8 * 3; minVent = vol * 20 / 3600 / CFM; ach = 1800 * CFM * 3600 / vol
sens = 2 * 1500 * .8 + 2500 + 2000; lat = 2 * 300 * .8 + 500
r = rho(2600, 26); heatAir = sens / (r * 1006 * (26 - 16)) / CFM; sOA = r * 1006 * 1800 * CFM * (19 - 26)
per = inj / 4; eff = per / 500 * 929.0304; gross = eff / .7
A = ex / 1800 * 929.0304; w = math.sqrt(A * 2); h = A / w
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); pg = b.new_page(); pg.goto('file://' + F)
    out = pg.evaluate("x=>{const t=dsTotals(x),paths=dsPathResults(x,t);return {t,paths:paths.map(r=>({loss:r.loss,tramos:r.tramos})),ce:dsCritical(paths,'ex'),ci:dsCritical(paths,'in'),valid:dsValid(x),rep:dsReport(x)}}", case)
    t = out['t']
    check('1 esquema válido', out['valid'])
    for k, v in [('hood', hood), ('ex', ex), ('makeup', makeup), ('inj', inj), ('minVent', minVent), ('actualACH', ach), ('sens', sens), ('lat', lat),
                 ('heatAir', heatAir), ('sensibleOA', sOA), ('perGrille', per), ('effGrille', eff), ('grossGrille', gross)]:
        check(f'2 {k} = {v:.3f}', near(t[k], v, 1e-4), t[k])
    a = out['paths'][0]['tramos'][0]
    check('3a tramo «total» usa extracción total y dimensiona por V y relación 2:1', near(a['q'], ex) and near(a['w'], w, 1e-6) and near(a['h'], h, 1e-6), a)
    i0 = out['paths'][2]['tramos'][0]
    check('3b ducto existente 40×30: velocidad y % de área', near(i0['existingV'], inj * 929.0304 / 1200, 1e-6) and near(i0['areaRatio'], 1200 / (inj / 1800 * 929.0304) * 100, 1e-6) and i0['used'] == 'existente', i0)
    l0 = out['paths'][0]['loss']; l1 = out['paths'][1]['loss']
    check('4a pérdida de trayecto = suma de tramos en serie', near(l0, sum(x['loss'] for x in out['paths'][0]['tramos'])), (l0,))
    check('4b crítica de extracción = máxima entre trayectos paralelos (no suma)', near(out['ce']['loss'], max(l0, l1)))
    # pressure segment cross-check against M06 itself (same inputs)
    m06 = pg.evaluate("x=>pressure(x)", {'q': str(ex), 'shape': 'r', 'w': str(w), 'h': str(h), 'd': '', 'l': '10', 'rough': '0.09', 'alt': '2600', 'temp': '30', 'rho': '',
                                          'n90': '2', 'n45': '0', 'k90': '0.3', 'k45': '0', 'kother': '0.5', 'filter': '0', 'grille': '0', 'other': '50'})
    check('4c pérdida del tramo = M06 con los mismos datos', near(a['loss'], m06['total']))
    # independent Darcy check for that segment
    rr = rho(2600, 30); Am2 = A / 1e4; V = ex * CFM / Am2; Dh = 4 * Am2 / (2 * (w + h) / 100)
    mu = 1.458e-6 * (303.15 ** 1.5) / (303.15 + 110.4); Re = rr * V * Dh / mu
    fD = 0.25 / math.log10(0.09e-3 / (3.7 * Dh) + 5.74 / Re ** 0.9) ** 2; pv = rr * V * V / 2
    tot = fD * 10 / Dh * pv + (2 * .3 + .5) * pv + 50
    check('4d Darcy–Weisbach + Swamee–Jain independiente (±1 %)', near(a['loss'], tot, 0.01), (a['loss'], tot))
    # guards
    bad = json.loads(json.dumps(case)); bad['local']['extraccionAdicional'] = ''
    check('5a extracción adicional vacía → total pendiente (0 explícito)', pg.evaluate("x=>dsTotals(x).ex", bad) is None)
    bad = json.loads(json.dumps(case)); bad['campanas'][0]['fuente'] = ''
    check('5b campana sin fuente documentada → sin caudal', pg.evaluate("x=>dsTotals(x).hood", bad) is None)
    bad = json.loads(json.dumps(case)); bad['local']['reposicion'] = '120'
    check('5c reposición >100 % rechazada', pg.evaluate("x=>dsTotals(x).makeup", bad) is None)
    bad = json.loads(json.dumps(case)); bad['local']['tempSuministro'] = '27'
    check('5d suministro más caliente que la zona → sin caudal térmico', pg.evaluate("x=>dsTotals(x).heatAir", bad) is None)
    bad = json.loads(json.dumps(case)); bad['local']['largo'] = '1.200'
    check('5e separador de miles rechazado en el esquema', not pg.evaluate("x=>dsValid(x)", bad))
    bad = json.loads(json.dumps(case)); bad['extra'] = 1
    check('5f propiedad ajena rechazada', not pg.evaluate("x=>dsValid(x)", bad))
    check('6 informe con advertencia de no certificado y referencias', 'NO ES DISEÑO CERTIFICADO' in out['rep'] and 'ASHRAE' in out['rep'])
    b.close()
print(f'Resumen: {sum(res)}/{len(res)} PASS')
