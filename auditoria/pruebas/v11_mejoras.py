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
    ok('Sin errores JS', not errs, '; '.join(errs)[:150])
    b.close()
print(f"\nResumen: {sum(R)}/{len(R)} PASS"); sys.exit(0 if all(R) else 1)
