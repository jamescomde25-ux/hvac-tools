"""M13 guiado (PR #2): referencia independiente de campanas, reposición, calor y ductos. Uso: python3 m13_guiado.py candidata.html"""
import sys, json, math
from playwright.sync_api import sync_playwright
F = sys.argv[1]; res = []
def check(n, ok, d=''):
    res.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + n + (' — ' + str(d)[:400] if d and not ok else ''))
near = lambda a, b, r=1e-6: a is not None and abs(a - b) <= r * max(1, abs(b))
CFM = 0.00047194745
def rho(z, T): return 101325 * (1 - 2.25577e-5 * z) ** 5.25588 / (287.05 * (T + 273.15))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); pg = b.new_page(viewport={'width': 375, 'height': 812})
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('file://' + F); pg.evaluate('localStorage.clear()'); pg.reload()
    H = lambda h: pg.evaluate('h=>gdHoodCalc(h)', h)
    item = lambda t, n='1', w='', d='', power='', roomHeat='', pct='', duty='': {'type': t, 'name': '', 'count': n, 'width': w, 'depth': d, 'power': power, 'roomHeat': roomHeat, 'heatPct': pct, 'duty': duty}
    hood = lambda items, style='wall', L='', D='', cfm='', src='': {'name': 'C', 'style': style, 'length': L, 'depth': D, 'height': '', 'cfm': cfm, 'source': src, 'items': items}
    # 1 tasas IMC/FMC 507 (pared 200/300/400; isla 400/500/600 CFM/ft)
    r = H(hood([item('fryer', '3', '80', '90')]))
    check('1a 3 freidoras 80 cm: L = 240 + 2×16 = 272 cm; D = 90 + 16', r['minL'] == 272 and r['minD'] == 106 and r['L'] == 272)
    check('1b media (300 CFM/ft) en pared: 272/30,48×300 = 2677,2 CFM', near(r['q'], 272 / 30.48 * 300))
    r = H(hood([item('oven', '1', '100', '80'), item('wok', '1', '100', '80')], 'island'))
    check('1c isla con wok: categoría más exigente (pesada, 600 CFM/ft); voladizo de 32 cm en profundidad', r['duty'] == 3 and r['rate'] == 600 and r['minD'] == 112 and near(r['q'], 232 / 30.48 * 600))
    r = H(hood([item('solid', '1', '100', '80')]))
    check('1d leña/carbón: sin cálculo básico', r['q'] is None and r['solid'])
    r = H(hood([item('fryer', '1', '80', '90')], cfm='1500'))
    check('1e caudal de ficha sin fuente: sin caudal', r['q'] is None)
    r = H(hood([item('fryer', '1', '80', '90')], cfm='1500', src='ficha X'))
    check('1f caudal de ficha con fuente: 1500', r['q'] == 1500)
    r = H(hood([item('fryer', '1', '80', '90')], L='100'))
    check('1g largo ingresado menor que el mínimo: advertencia de geometría', r['fit'] is False and r['geometryWarning'])
    r = H(hood([item('gas', '1', '100', '80')]))
    check('1h estufa de gas de llama abierta = PESADA (ASHRAE 154 / IMC: «gas open-burner ranges» es heavy duty)', r['duty'] == 3, r['duty'])
    r = H(hood([item('electric', '1', '100', '80')]))
    check('1i estufa eléctrica de resistencias = media (ASHRAE 154 / IMC)', r['duty'] == 2, r['duty'])
    # 2 totales
    x = pg.evaluate('gdBlank()')
    x['local'].update({'l': '10', 'w': '8', 'h': '3', 'alt': '1000', 'out': '32', 'target': '27', 'zone': '40', 'otherEx': '0', 'otherHeat': '1', 'supplyMode': 'conditioned', 'supplyTemp': '20', 'minutes': '10', 'percent': '90', 'grilles': '4', 'grilleV': '500', 'ak': '0.7'})
    x['hoods'] = [hood([item('fryer', '3', '80', '90', power='15', roomHeat='1.5')])]
    t = pg.evaluate('x=>gdTotals(x)', x)
    ex = 272 / 30.48 * 300; repl = ex * .9; renew = 40 * 3 / 600 / CFM; inj = max(repl, renew)
    check('2a extracción = campana + otros', near(t['ex'], ex))
    check('2b renovación: zona 40 m² × 3 m cada 10 min', near(t['renew'], renew))
    check('2c inyección = máx(90 % de reposición, renovación); transferencia = ex − iny', near(t['inj'], inj) and near(t['transfer'], max(0, ex - inj)) and near(t['surplus'], max(0, inj - ex)))
    r_ = rho(1000, 27); heat = 3 * 1.5 + 1
    check('2d caudal para calor sensible = Q/(ρ·cp·ΔT) con densidad ISA a 1000 m y 27 °C', near(t['qHeat'], heat * 1000 / (r_ * 1006 * 7 * CFM), 1e-3), (t['qHeat'], heat * 1000 / (r_ * 1006 * 7 * CFM)))
    check('2e rejillas: caudal, área efectiva y bruta', near(t['per'], inj / 4) and near(t['eff'], inj / 4 / 500 * 929.0304) and near(t['gross'], inj / 4 / 500 * 929.0304 / .7))
    x2 = json.loads(json.dumps(x)); x2['local']['supplyMode'] = 'ambient'
    t2 = pg.evaluate('x=>gdTotals(x)', x2)
    check('2f aire exterior más caliente que el objetivo: no puede enfriar (sin caudal térmico)', t2['qHeat'] is None)
    # 3 ductos
    d = pg.evaluate("[gdDuct('ex')][0]"); dr = pg.evaluate("([d,q])=>gdDuctCalc(d,q,gdBlank().local,'ex')", [d, 2677.2])
    a = 2677.2 / 1500 * 929.0304; w = math.ceil(math.sqrt(a) / 5) * 5
    check('3 ducto de extracción a 1500 FPM, relación 1: lado redondeado hacia arriba a 5 cm', dr.get('w') == w or dr.get('W') == w or w in [v for v in dr.values() if isinstance(v, (int, float))], {k: v for k, v in dr.items() if isinstance(v, (int, float))})
    # 4 validador, XSS y móvil
    bad = json.loads(json.dumps(x)); bad['hoods'][0]['style'] = 'x'
    check('4a validador rechaza estilo inventado', not pg.evaluate('x=>gdValid(x)', bad) and pg.evaluate('x=>gdValid(x)', x))
    bad = json.loads(json.dumps(x)); bad['local']['l'] = '1.200'
    check('4b separador de miles rechazado', not pg.evaluate('x=>gdValid(x)', bad))
    x3 = json.loads(json.dumps(x)); x3['local']['name'] = '<img src=x onerror="window.__x=1">'; x3['hoods'][0]['name'] = '<svg onload="window.__x=1">'
    pg.evaluate("x=>{localStorage.setItem('hvac13_guided_v2',JSON.stringify(x))}", x3); pg.reload()
    pg.get_by_role('link', name='13 · Diseño del local').click()
    for _ in range(4):
        btn = pg.locator('button', has_text='Siguiente').filter(visible=True)
        if btn.count(): btn.first.click()
    check('4c XSS en nombres guardados: no se ejecuta', not pg.evaluate('window.__x') and pg.evaluate("document.querySelectorAll('#design img,#design svg[onload]').length") == 0)
    check('4d móvil 375 px sin desbordamiento', pg.evaluate('document.documentElement.scrollWidth') <= 375)
    check('4e sin errores de JavaScript', not errs, errs)
    b.close()
print(f'Resumen: {sum(res)}/{len(res)} PASS')
