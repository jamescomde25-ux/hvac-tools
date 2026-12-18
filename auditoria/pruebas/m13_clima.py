"""PR #3 clima/electricidad: contraste independiente con ref_clima_electrico.py (misma base de masa). Uso: python3 m13_clima.py candidata.html"""
import sys, math, json
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import ref_clima_electrico as R
from playwright.sync_api import sync_playwright
F = sys.argv[1]; res = []
def check(n, ok, d=''):
    res.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + n + (' — ' + str(d)[:400] if d and not ok else ''))
near = lambda a, b, r: a is not None and abs(a - b) <= r * max(1, abs(b))
def ref_loads_outdoor_base(cfm, to, Wo, ti, Wi, z):  # misma base que ChatGPT: masa a la toma exterior, cp húmedo
    p = R.p_atm(z); v = 287.055 * (to + 273.15) * (1 + 1.607858 * Wo) / p; m = cfm * 0.00047194745 / v
    return m * (1.006 + 1.86 * Wo) * (to - ti) * 1000, m * (Wo - Wi) * (2501 + 1.86 * ti) * 1000
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); pg = b.new_page(); pg.goto('file://' + F)
    ev = lambda js, *a: pg.evaluate(js, *a)
    # C1
    d0 = ev('()=>gcDewW(0.012,gcBaro(0))'); d26 = ev('()=>gcDewW(0.012,gcBaro(2600))')
    check('C1 rocío con W=0,012: 16,8 °C a nivel del mar y ~12 °C a 2600 m', near(d0, R.dp_from_W(0.012, 0), 0.01) and near(d26, R.dp_from_W(0.012, 2600), 0.01), (d0, d26))
    # C2 húmedo (misma base de masa)
    r = ev("()=>{const pr=gcBaro(30),s=gcFrom(34,'wb',28,pr),g=gcPoint(24,50,pr);return {s,g,o:gcOutdoor(s,g,1000)}}")
    Wo, Wi = R.W_from_wb(34, 28, 30), R.W_from_rh(24, 50, 30)
    S, L = ref_loads_outdoor_base(1000, 34, Wo, 24, Wi, 30)
    check('C2a W exterior desde BS/BH (ASHRAE ec. 33)', near(r['s']['w'], Wo, 0.003), (r['s']['w'], Wo))
    check('C2b carga sensible y latente del aire exterior, misma base de masa (±1 %)', near(r['o']['sensible'] * 1000, S, 0.01) and near(r['o']['latent'] * 1000, L, 0.01), (r['o']['sensible'] * 1000, S, r['o']['latent'] * 1000, L))
    check('C2c clasificación húmeda: latente > sensible', r['o']['latent'] > r['o']['sensible'])
    # C3 Bogotá
    r = ev("()=>{const pr=gcBaro(2546),s=gcFrom(21.1,'wb',13.9,pr),g=gcPoint(24,50,pr);return gcOutdoor(s,g,1000)}")
    check('C3 Bogotá: el aire exterior enfría y seca (S<0 y L<0)', r['sensible'] < 0 and r['latent'] < 0)
    # C4 evaporativo
    e1 = ev("()=>{const pr=gcBaro(2546);return gcEvap(gcFrom(21.1,'wb',13.9,pr),85)}"); e2 = ev("()=>gcEvap(gcFrom(34,'wb',28,gcBaro(30)),85)")
    check('C4 evaporativo ε=85 %: 14,98 °C en Bogotá y 28,9 °C en la Costa (±0,1)', near(e1['temp'], 14.98, 0.007) and near(e2['temp'], 28.9, 0.004), (e1['temp'], e2['temp']))
    check('C4b evaporativo agrega humedad (W_s > W_exterior)', e1['w'] > R.W_from_wb(21.1, 13.9, 2546))
    # C5
    check('C5 presión ISA a 2600 m / nivel del mar = 0,728', near(ev('()=>gcBaro(2600)/gcBaro(0)'), 0.7278, 0.001))
    # Electricidad (balance aparente)
    x = ev('()=>gdBlank()'); c = x['climate']
    c.update({'capacityKva': '', 'allowedA': '100', 'voltage': '220', 'phase': '3', 'existingKva': '20', 'electricMode': 'ficha', 'newKva': '10', 'electricalSource': 'placa',
              'existingA': '40', 'existingB': '45', 'existingC': '50', 'newA': '26.2', 'newB': '26.2', 'newC': '26.2'})
    el = ev('x=>gcElectrical(x,{worst:null})', x)
    cap = 100 * 220 * math.sqrt(3) / 1000
    check('E1 capacidad desde corriente admisible trifásica = √3·V·I', near(el['cap'], cap, 1e-9) and el['capFromCurrent'])
    check('E2 margen = capacidad − existente − nueva', near(el['after'], cap - 20 - 10, 1e-9))
    check('E3 corriente de la carga nueva = kVA/(√3·V)', near(el['amps'], 10000 / (math.sqrt(3) * 220), 1e-9))
    check('E4 margen por fase con corrientes asignadas', [m['after'] for m in el['phaseMargins']] == [100 - 40 - 26.2, 100 - 45 - 26.2, 100 - 50 - 26.2] or all(near(m['after'], v, 1e-9) for m, v in zip(el['phaseMargins'], [33.8, 28.8, 23.8])))
    c['newKva'] = ''; el = ev('x=>gcElectrical(x,{worst:null})', x)
    check('E5 sin dato de ficha: no hay demanda (no se inventa)', el['demand'] is None)
    c.update({'electricMode': 'estimate', 'cop': '3', 'pf': '0.9', 'auxKva': '0.5'}); el = ev('x=>gcElectrical(x,{worst:9})', x)
    check('E6 estimación con COP/FP queda marcada como escenario', el['scenario'] and near(el['demand'], 9 / 3 / 0.9 + 0.5, 1e-9))
    rep = ev("()=>document.body.innerHTML.includes('breaker')||document.body.innerHTML.includes('calibre')")
    b.close()
print(f'Resumen: {sum(res)}/{len(res)} PASS')
