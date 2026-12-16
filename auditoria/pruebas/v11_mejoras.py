"""Mejoras 1.1: H-09 (tolerancia M04), W-1 (aviso de vatios), H-11 (valores orientativos ε/K), H-14b y R-10e (en h10_usabilidad.py)."""
import os, re, sys
from playwright.sync_api import sync_playwright
import vistas
URL = 'file://' + os.path.abspath(sys.argv[1]); R = []
def ok(c, cond, d=''): R.append(bool(cond)); print(f"[{'PASS' if cond else 'FAIL'}] {c}" + (f' — {d}' if d else ''))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None, args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 375, 'height': 812}, is_mobile=True, locale='es-CO'); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.goto(URL)
    pg.locator('#nav button').nth(3).click()
    for e_, i_, tol, exp in (('1000', '999.9', '', 'Equilibrado (dentro de ±5,0 %)'), ('1000', '960', '', 'Equilibrado (dentro de ±5,0 %)'), ('1000', '940', '', 'Déficit de inyección'),
                             ('1000', '1040', '', 'Equilibrado'), ('1000', '1060', '', 'Excedente de inyección'), ('1000', '980', '1', 'Déficit de inyección'), ('1000', '1000', '0', 'Equilibrado (dentro de ±0,0 %)'),
                             ('0', '0', '', 'Equilibrado'), ('1000', '900', '150', 'Tolerancia inválida')):
        pg.fill('#m_e', e_); pg.fill('#m_i', i_); pg.fill('#m_tol', tol); t = pg.inner_text('#mresult')
        ok(f'H-09 E {e_} / I {i_} / tol «{tol or "vacío"}» → {exp}', exp in t, t.replace('\n', ' | ')[-70:])
    pg.locator('#nav button').nth(9).click()
    pg.fill('#m_pa', '1500'); t = pg.inner_text('#mresult'); ok('W-1 potencia 1500 kW → aviso de vatios', 'verifique si ingresó vatios' in t)
    pg.fill('#m_pa', '2'); t = pg.inner_text('#mresult'); ok('W-1 potencia 2 kW → sin aviso', 'vatios' not in t)
    first = t.strip().splitlines()[:6]; ok('R-10e resumen primero (ahorro mensual, anual, recuperación)', first[0].startswith('Ahorro promedio') and any('Recuperación' in l for l in first), first)
    ok('R-10e sin duplicar el ahorro mensual', t.count('Ahorro promedio por mes') == 1)
    pg.locator('#nav button').nth(5).click()
    lists = pg.evaluate("['rough','k90','k45'].map(k=>[k,document.getElementById('m_'+k).getAttribute('list'),[...(document.getElementById('dl_'+k)?.options||[])].map(o=>o.value+'='+o.label)])")
    ok('H-11 datalist de ε, K90 y K45', all(l[1] and len(l[2]) >= 3 for l in lists), str(lists)[:220])
    ok('H-11 valores iniciales sin cambio (0,15 / 0,75 / 0,35)', [pg.input_value('#m_rough'), pg.input_value('#m_k90'), pg.input_value('#m_k45')] == ['0.15', '0.75', '0.35'])
    pg.fill('#m_q', '1000'); pg.select_option('#m_shape', 'c'); pg.fill('#m_d', '30'); pg.fill('#m_l', '10'); pg.fill('#m_n90', '2'); pg.fill('#m_alt', '0'); pg.fill('#m_rho', '1.2')
    t1 = pg.inner_text('#mresult'); pg.fill('#m_rough', '0.09'); t2 = pg.inner_text('#mresult')
    g = lambda t: float(re.search(r'Pérdida total del tramo\s*\n?([\d.,]+)', t).group(1).replace('.', '').replace(',', '.'))
    ok('H-11 elegir ε = 0,09 recalcula (pérdida menor que con 0,15)', g(t2) < g(t1), f'{g(t1)} → {g(t2)} Pa')
    # E-1: rendimiento del motor en M11
    import math
    pg.locator('#nav button').nth(10).click()
    def m11(ph, mode, V, x, pf, eff):
        for k, v in (('ph', ph), ('mode', mode), ('volts', V), ('value', x), ('pf', pf), ('eff', eff)):
            el = pg.locator(f'#m_{k}')
            (el.select_option(v) if el.evaluate('e=>e.tagName') == 'SELECT' else el.fill(v))
        return pg.inner_text('#mresult')
    num = lambda t, l: float(re.search(re.escape(l) + r'\s*\n?([\d.,]+)', t).group(1).replace('.', '').replace(',', '.'))
    SHAFT = '4' if pg.locator('#m_mode option[value="4"]').count() else '3'  # f8402ae: modo explícito «potencia mecánica al eje»
    t = m11('3', SHAFT, '440', '10', '0.85', '90'); Pel = 10 / 0.9; S = Pel / 0.85; I = S * 1000 / (math.sqrt(3) * 440)
    ok('E-1 kW de placa 10 kW, η 90 % → eléctrica 11,111 kW, 13,072 kVA, 17,15 A', abs(num(t, 'Potencia activa') - Pel) < 0.001 and abs(num(t, 'Potencia aparente') - S) < 0.001 and abs(num(t, 'Corriente por línea') - I) < 0.006 and 'Potencia al eje (placa)' in t, t.replace(chr(10), ' | '))
    t = m11('3', '1', '220', '10', '0.85', '90'); P = math.sqrt(3) * 220 * 10 / 1000 * 0.85
    ok('E-1 con amperios, η 90 % → potencia al eje estimada = P × η', abs(num(t, 'Potencia al eje estimada') - P * 0.9) < 0.001, f'ref {P*0.9:.3f}')
    t = m11('3', '3', '440', '10', '0.85', ''); ok('E-1 sin rendimiento: kW se toma como eléctrico (igual que la 1.0)', abs(num(t, 'Potencia activa') - 10) < 0.001 and 'eje' not in t)
    t = m11('3', '3', '440', '10', '0.85', '120'); ok('E-1 rendimiento 120 % → rechazado', 'Rendimiento del motor' in t)
    if SHAFT == '4':
        t = m11('3', '4', '440', '10', '0.85', ''); ok('E-1 modo eje sin rendimiento → pide el rendimiento', 'rendimiento' in t.lower() and 'kVA' not in t, t[:90])
        t = m11('3', '3', '440', '10', '0.85', '90'); ok('E-1 modo kW eléctrico + η → eléctrica 10 kW y eje estimado 9 kW', abs(num(t, 'Potencia activa') - 10) < 0.001 and abs(num(t, 'Potencia al eje estimada') - 9) < 0.001)
    ok('Sin errores JS', not errs, '; '.join(errs)[:150])
    b.close()
print(f"\nResumen: {sum(R)}/{len(R)} PASS"); sys.exit(0 if all(R) else 1)
