"""Prueba funcional integral de HVAC Tools a través de la interfaz (sin eval, con la CSP activa).

Uso:  python3 funcional.py /ruta/absoluta/index.html [carpeta_capturas]
Cubre: 10 calculadoras con casos de referencia independientes, flujo de registro, historial,
comparación antes/después, exportación e importación JSON, transferencia de caudal, diagnóstico,
copia al portapapeles, impresión, reinicio, CSP y bloqueo de red, y vista móvil de 375 px.
"""
import json, math, os, re, sys, tempfile
from playwright.sync_api import sync_playwright
import vistas  # abre la vista que contiene cada elemento (sin efecto en páginas sin vistas)

HTML = os.path.abspath(sys.argv[1]); URL = 'file://' + HTML
SHOTS = sys.argv[2] if len(sys.argv) > 2 else None
if SHOTS: os.makedirs(SHOTS, exist_ok=True)
CHROME = '/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None
R = []

def ok(area, caso, cond, detalle=''):
    R.append((area, caso, bool(cond), detalle))
    print(f"[{'PASS' if cond else 'FAIL'}] {area} · {caso}" + (f" — {detalle}" if detalle else ''))

def num(s):
    return float(s.replace('.', '').replace(',', '.'))

def grab(txt, label, n=0):
    """n-ésimo número que sigue a una etiqueta en el texto del resultado (formato es-CO)."""
    ms = re.findall(re.escape(label) + r'[^\d\-]*?(-?\d[\d.]*(?:,\d+)?)', txt)
    return num(ms[n]) if len(ms) > n else None

def near(v, ref, rel=5e-4, ab=0.006):
    return v is not None and abs(v - ref) <= max(ab, rel * abs(ref))

# ---------- Referencias independientes ----------
CFM_M3S = 0.3048 ** 3 / 60; CFM_M3H = CFM_M3S * 3600; FT2 = 0.3048 ** 2
def rho_isa(z, t): return 101325 * (1 - 2.25577e-5 * z) ** 5.25588 / (287.05 * (t + 273.15))
def m06(q, d, L, K, rho, eps=0.15e-3):
    A = math.pi * d * d / 4; V = q * CFM_M3S / A; Re = rho * V * d / 1.81e-5
    f = 0.25 / math.log10(eps / (3.7 * d) + 5.74 / Re ** 0.9) ** 2; pv = rho * V * V / 2
    return f * L / d * pv + K * pv
def m09(rho, people=50, ps=75, pl=55, srv=0, ss=73, sl=73, stf=0, ks=110, kl_=183):
    m = 1000 * CFM_M3S * rho
    S = people*ps + srv*ss + stf*ks + 2000 + 2500 + 3000 + (100*2*8 + 200*1*15) + 1500 + m*1006*8
    L = people*pl + srv*sl + stf*kl_ + 1000 + m*2501000*5/1000
    return S, L, (S + L) * 1.1

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    ctx = b.new_context(locale='es-CO', accept_downloads=True, viewport={'width': 1280, 'height': 900})
    ctx.grant_permissions(['clipboard-read', 'clipboard-write'])
    pg = ctx.new_page()
    errs, csp, net, dialogs, failed = [], [], [], [], {}
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: csp.append(m.text) if 'Content Security Policy' in m.text else None)
    pg.on('requestfinished', lambda r: net.append(r.url) if not r.url.startswith(('file:', 'blob:', 'data:')) else None)
    pg.on('requestfailed', lambda r: failed.__setitem__(r.url, r.failure))
    pg.on('dialog', lambda d: (dialogs.append(d.message), d.accept()))
    pg.goto(URL)

    # ---------- Carga ----------
    ok('Carga', 'sin errores de JavaScript', not errs, '; '.join(errs)[:150])
    NMOD = pg.locator('#nav button').count()
    ok('Carga', '10 o más calculadoras en el menú', NMOD >= 10, str(NMOD))
    meta = pg.locator('meta[http-equiv="Content-Security-Policy"]')
    ok('Seguridad', 'CSP declarada', meta.count() == 1, meta.first.get_attribute('content') if meta.count() else 'ausente')

    def module(i, vals, shape=None):
        pg.locator('#nav button').nth(i).click()
        for d in pg.locator('#other details').all(): d.evaluate('e=>e.open=true')
        if shape: pg.select_option('#m_shape', shape)
        for k, v in vals.items():
            el = pg.locator(f'#m_{k}')
            el.select_option(v) if el.evaluate('e=>e.tagName') == 'SELECT' else el.fill(v)
        return pg.locator('#mresult').inner_text()

    # ---------- M01 Caudal ----------
    pg.locator('#nav button').nth(0).click()
    pg.select_option('#num', '2')
    ed = pg.locator('#editor')
    pg.locator('#tabs button').nth(0).click()
    ed.get_by_label('Ancho (cm)').fill('60'); ed.get_by_label('Alto (cm)').fill('40')
    for i, v in enumerate(['500', '520', '480', '500']): ed.get_by_label(f'P{i+1} (FPM)').fill(v)
    s1 = pg.locator('#individual').inner_text()
    ok('M01 Caudal', 'rectangular 60×40, 4 puntos', near(grab(s1, 'Promedio:', 0), 500) and near(grab(s1, 'FPM ·'), 1291.7, ab=0.06), s1)
    pg.locator('#tabs button').nth(1).click()
    ed.locator('select').first.select_option('c')
    ed.locator('select').nth(1).select_option('1')
    ed.get_by_label('Diámetro (cm)').fill('30'); ed.get_by_label('P1 (FPM)').fill('800')
    tot = pg.locator('#total').inner_text()
    ok('M01 Caudal', 'circular Ø30, 1 punto + consolidado', near(grab(tot, 'salidas'), 1900.4, ab=0.06) and near(grab(tot, 'CFM'), 3228.7, ab=0.06),
       tot.replace('\n', ' | '))
    summ = pg.locator('#summary').inner_text()
    ok('M01 Caudal', 'porcentajes por salida 68,0 / 32,0 %', '68,0' in summ and '32,0' in summ)
    ok('M01 Caudal', 'botón Copiar informe habilitado al completar', pg.locator('#copy').is_enabled())
    pg.locator('#copy').click(); pg.wait_for_timeout(200)
    clip = pg.evaluate('navigator.clipboard.readText()')
    ok('Flujo', 'copiar informe al portapapeles', 'CAUDAL TOTAL' in clip and '1.900,4' in clip, clip[:60].replace('\n', ' | '))
    # 25 puntos (H-05)
    pg.select_option('#num', '1')
    ed.locator('select').first.select_option('r')
    opts = ed.locator('select').nth(1).locator('option').all_inner_texts()
    ok('M01 Caudal', 'opciones rectangulares 1/4/9/16/25', opts == ['1', '4', '9', '16', '25'], str(opts))
    ed.locator('select').nth(1).select_option('25')
    ed.get_by_label('Ancho (cm)').fill('100'); ed.get_by_label('Alto (cm)').fill('50')
    for i in range(25): ed.get_by_label(f'P{i+1} (FPM)').fill(str(400 + 10 * i))
    ref25 = 1.0 * 0.5 / FT2 * 520
    ok('M01 Caudal', 'rectangular 100×50, 25 puntos', near(grab(pg.locator('#total').inner_text(), 'salidas'), ref25, ab=0.06), f'ref {ref25:.2f}')
    ok('M01 Caudal', '25 puntos dibujados en el esquema', pg.locator('#diagram circle').count() == 25)
    ed.get_by_label('P3 (FPM)').fill('-5')
    ok('M01 Caudal', 'lectura negativa invalida el cálculo', 'PARCIAL' in pg.locator('#total').inner_text())
    ed.get_by_label('P3 (FPM)').fill('420')

    # ---------- M02–M10 ----------
    t = module(1, {'q': '1000', 'w': '30', 'h': '30'}, 'r')
    ok('M02 Velocidad', '1000 CFM en 30×30 cm', near(grab(t, 'Velocidad media'), 1032.26) and near(grab(t, 'Velocidad media', 1), 5.24), t.replace('\n', ' | '))
    pg.fill('#m_w', '0'); ok('M02 Velocidad', 'dimensión cero rechazada', 'válidos' in pg.locator('#mresult').inner_text())

    t = module(2, {'q': '2000', 'v': '1000', 'ratio': '2'}, 'r')
    ok('M03 Ductos', 'rectangular r = 2: 60,96 × 30,48; De 46,43', near(grab(t, 'Ancho'), 60.96) and near(grab(t, 'Alto'), 30.48)
       and near(grab(t, 'Huebscher)'), 46.43), t.replace('\n', ' | '))
    pg.fill('#m_ratio', '5'); ok('M03 Ductos', 'aviso de relación de aspecto > 4:1', '4:1' in pg.locator('#mresult').inner_text())
    pg.select_option('#m_shape', 'c'); ok('M03 Ductos', 'circular D = 48,64', near(grab(pg.locator('#mresult').inner_text(), 'Diámetro'), 48.64))

    t = module(3, {'e': '1000', 'i': '900'})
    ok('M04 Balance', 'E 1000 / I 900', near(grab(t, 'Balance neto'), -100) and near(grab(t, 'extracción'), 90) and 'Déficit' in t, t.replace('\n', ' | '))

    t = module(4, {'rpm': '1750', 'dm': '10', 'df': '20', 'target': '1000'})
    ok('M05 Poleas', '1750 RPM, 10/20 cm, objetivo 1000', near(grab(t, 'ventilador'), 875) and near(grab(t, 'fija)'), 11.43) and near(grab(t, 'fija)', 1), 17.5), t.replace('\n', ' | '))

    t = module(5, {'q': '1000', 'd': '30', 'l': '10', 'n90': '2', 'alt': '0', 'temp': '20', 'rho': '1.2'}, 'c')
    ok('M06 Presión', 'ρ manual 1,2: T12 = 57,71 Pa', near(grab(t, 'Pérdida total del tramo'), m06(1000, .3, 10, 1.5, 1.2), rel=2e-3), f"{grab(t, 'Pérdida total del tramo')}")
    pg.fill('#m_rho', ''); pg.fill('#m_alt', '2600'); t = pg.locator('#mresult').inner_text()
    ok('M06 Presión', 'ρ automática a 2600 m: 0,876 kg/m³ y 42,65 Pa', near(grab(t, 'Densidad aplicada'), 0.876, ab=0.0006)
       and near(grab(t, 'Pérdida total del tramo'), m06(1000, .3, 10, 1.5, rho_isa(2600, 20)), rel=2e-3), f"{grab(t, 'Densidad aplicada')} / {grab(t, 'Pérdida total del tramo')}")
    pg.fill('#m_n90', '1.5'); ok('M06 Presión', 'codos no enteros rechazados', 'enteras' in pg.locator('#mresult').inner_text()); pg.fill('#m_n90', '2')
    pg.fill('#m_q', '1'); ok('M06 Presión', 'Re < 4000 fuera de alcance', 'Re < 4000' in pg.locator('#mresult').inner_text())

    t = module(6, {'n1': '1000', 'n2': '1200', 'q': '2000', 'p': '250', 'kw': '1.5'})
    ok('M07 Afinidad', 'Q, P, W a 1,2× RPM', near(grab(t, 'actual 2.000,00 CFM'), 2400) and near(grab(t, 'actual 250,00 Pa'), 360)
       and near(grab(t, 'actual 1,50 kW'), 2.59) and near(grab(t, 'Potencia al eje:'), 3.48), t.replace('\n', ' | ')[:120])
    pg.fill('#m_maxrpm', '1100'); ok('M07 Afinidad', 'aviso de RPM sobre el límite', 'superiores al límite' in pg.locator('#mresult').inner_text())

    t = module(7, {'l': '10', 'w': '8', 'h': '3', 'q': '1000', 'target': '10'})
    ok('M08 Renovaciones', '240 m³, 1000 CFM, objetivo 10 ACH', near(grab(t, 'Renovaciones actuales'), 7.08) and near(grab(t, 'renovación'), 8.48)
       and near(grab(t, 'Caudal requerido'), 1412.59), t.replace('\n', ' | ')[:120])

    T19 = {'people': '50', 'ps': '75', 'pl': '55', 'service': '0', 'staff': '0', 'light': '2000', 'equipment': '5000', 'factor': '50',
           'kitchen': '3000', 'kl': '1000', 'wall': '100', 'uw': '2', 'dw': '8', 'roof': '200', 'ur': '1', 'dr': '15', 'solar': '1500',
           'air': '1000', 'dt': '8', 'dh': '5', 'margin': '10', 'alt': '0', 'temp': '20'}
    pg.locator('#nav button').nth(8).click()
    pre = {k: pg.input_value(f'#m_{k}') for k in ('ps', 'pl', 'ss', 'sl', 'ks', 'klp') if pg.locator(f'#m_{k}').count()}
    ok('M09 Carga térmica', 'valores iniciales por ocupante 80/80 · 73/73 · 110/183 W', pre == {'ps': '80', 'pl': '80', 'ss': '73', 'sl': '73', 'ks': '110', 'klp': '183'}, str(pre))
    t = module(8, T19)
    S, L, T = m09(rho_isa(0, 20))
    ok('M09 Carga térmica', 'caso T19 a nivel del mar', near(grab(t, 'Capacidad total con margen'), T / 1000, ab=0.006) and near(grab(t, 'TR'), T * 3.412141633 / 12000, ab=0.006)
       or near(grab(t, 'Capacidad total', 2), T * 3.412141633 / 12000, ab=0.006), f'ref {T/1000:.2f} kW')
    pg.fill('#m_alt', '2600'); t = pg.locator('#mresult').inner_text(); S2, L2, T2 = m09(rho_isa(2600, 20))
    ok('M09 Carga térmica', 'caso T19 a 2600 m', near(grab(t, 'Capacidad total con margen'), T2 / 1000, ab=0.006) and near(grab(t, 'SHR)'), S2 / (S2 + L2), ab=0.006),
       f"app {grab(t, 'Capacidad total con margen')} / ref {T2/1000:.2f} kW")
    pg.fill('#m_service', '4'); pg.fill('#m_staff', '3'); t = pg.locator('#mresult').inner_text(); S3, L3, T3 = m09(rho_isa(2600, 20), srv=4, stf=3)
    ok('M09 Carga térmica', '+4 servicio y +3 cocina', near(grab(t, 'Capacidad total con margen'), T3 / 1000, ab=0.006), f'ref {T3/1000:.2f} kW')
    pg.fill('#m_staff', '2.5'); ok('M09 Carga térmica', 'personal no entero rechazado', 'enteras' in pg.locator('#mresult').inner_text())

    # Desde 18-dic la capacidad frigorífica solo aplica a equipos de frío/AA (kind '1'), si el selector existe.
    pg.locator('#nav button').nth(9).click()
    kind = {'kind': '1'} if pg.evaluate("$('m_kind')&&$('m_kind').tagName==='SELECT'") else {}
    t = module(9, {**kind, 'pa': '2', 'na': '1', 'ha': '12', 'fa': '100', 'pb': '1.5', 'nb': '1', 'hb': '12', 'fb': '100', 'days': '30', 'months': '12',
                   'rate': '800', 'investment': '1000000', 'cool': '24000'})
    for d in pg.locator('#mresult details').all(): d.evaluate('e=>e.open=true')
    t = pg.locator('#mresult').inner_text()
    ret = grab(t, 'Retorno simple'); ret = ret if ret is not None else (grab(t, 'Recuperación de inversión') or 0) / 12
    ok('M10 Energía', 'kWh/año, ahorro, COP, EER y retorno', [num(x) for x in re.search(r'kWh/año\s+([\d.,]+)\s+([\d.,]+)', t).groups()] == [8640, 6480]
       and near(grab(t, 'Ahorro económico anual'), 1728000) and near(grab(t, 'COP frigorífico propuesto') or grab(t, 'eficiencia frigorífica (no moneda)'), 4.69)
       and near(grab(t, 'EER propuesto'), 16) and near(ret, 0.5787, ab=0.002), t.replace('\n', ' | ').replace('\t', ' ')[-160:])
    pg.fill('#m_ha', '25'); ok('M10 Energía', 'horas > 24 rechazadas', 'Revise' in pg.locator('#mresult').inner_text())

    # ---------- M11 Potencia eléctrica (si existe) ----------
    if NMOD >= 11:
        def m11(ph, mode, volts, value, pf):
            pg.locator('#nav button').nth(10).click()
            for d in pg.locator('#other details').all(): d.evaluate('e=>e.open=true')
            for k, v in (('ph', ph), ('mode', mode)):
                el = pg.locator(f'#m_{k}')
                (el.select_option(v) if el.evaluate('e=>e.tagName') == 'SELECT' else el.fill(v))
            for k, v in (('volts', volts), ('value', value), ('pf', pf)): pg.fill(f'#m_{k}', v)
            return pg.locator('#mresult').inner_text()
        for ph, mode, V, x, pf in (('3', '1', '220', '10', '0.85'), ('1', '1', '120', '10', '1'), ('3', '3', '440', '10', '0.9'), ('1', '2', '208', '5', '0.8')):
            k = math.sqrt(3) if ph == '3' else 1; V_, x_, pf_ = float(V), float(x), float(pf)
            S = k * V_ * x_ / 1000 if mode == '1' else x_ if mode == '2' else x_ / pf_
            P, I = S * pf_, S * 1000 / (k * V_)
            t = m11(ph, mode, V, x, pf)
            ok('M11 Potencia', f'{"3φ" if ph=="3" else "1φ"} {V} V, dato {x} ({["A","kVA","kW"][int(mode)-1]}), FP {pf}',
               near(grab(t, 'Potencia aparente'), S, ab=0.0006) and near(grab(t, 'Potencia activa'), P, ab=0.0006) and near(grab(t, 'Corriente por línea'), I, ab=0.006),
               f'ref S={S:.3f} kVA P={P:.3f} kW I={I:.2f} A · app {t.replace(chr(10), " | ")[:110]}')
        t = m11('3', '1', '220', '10', '1.2'); ok('M11 Potencia', 'FP > 1 rechazado', 'factor de potencia' in t.lower())
        t = m11('3', '1', '0', '10', '0.9'); ok('M11 Potencia', 'tensión 0 rechazada', 'tensión' in t.lower())

    # ---------- Flujos ----------
    pg.locator('#nav button').nth(0).click()
    pg.select_option('#num', '2')
    pg.locator('#tabs button').nth(0).click(); ed.locator('select').first.select_option('r'); ed.locator('select').nth(1).select_option('4')
    ed.get_by_label('Ancho (cm)').fill('60'); ed.get_by_label('Alto (cm)').fill('40')
    for i, v in enumerate(['500', '520', '480', '500']): ed.get_by_label(f'P{i+1} (FPM)').fill(v)
    pg.locator('#tabs button').nth(1).click(); ed.locator('select').first.select_option('c'); ed.locator('select').nth(1).select_option('1')
    ed.get_by_label('Diámetro (cm)').fill('30'); ed.get_by_label('P1 (FPM)').fill('800')
    pg.fill('#pdv', 'PDV-001'); pg.fill('#site', 'Restaurante Prueba'); pg.fill('#city', 'Bogotá')
    pg.select_option('#phase', 'Antes'); pg.click('#saveRecord')
    ok('Flujo', 'guardar registro Antes', 'guardado' in pg.inner_text('#status').lower(), pg.inner_text('#status'))
    pg.locator('#tabs button').nth(1).click(); ed.get_by_label('P1 (FPM)').fill('900')
    pg.select_option('#phase', 'Después'); pg.click('#saveRecord')
    n_hist = pg.locator('#history > div').count()
    ok('Flujo', 'historial con 2 registros', n_hist == 2, str(n_hist))
    pg.locator('#history input[type=checkbox]').nth(0).check(); pg.locator('#history input[type=checkbox]').nth(1).check(); pg.click('#compare')
    cmp = pg.inner_text('#comparison'); d_ref = 30 * math.pi * 0.15**2 / FT2 * 100 / 30  # 100 FPM más en Ø30
    ok('Flujo', 'comparación Antes/Después', '1.900,4' in cmp and near(grab(cmp, 'Diferencia:'), math.pi * .15**2 / FT2 * 100, ab=0.06), cmp)
    with pg.expect_download() as dl: pg.click('#backup')
    exported = json.load(open(dl.value.path()))
    ok('Flujo', 'exportar historial JSON (con CSP activa)', len(exported) == 2 and dl.value.suggested_filename.endswith('.json'), dl.value.suggested_filename)
    pg.click('#reset'); ok('Flujo', 'reiniciar limpia el caudal', '—' in pg.inner_text('#total'))
    pg.locator('#history button', has_text='Abrir').first.click()
    ok('Flujo', 'abrir registro restaura medición y metadatos', '1.900,4' in pg.inner_text('#total') and pg.input_value('#city') == 'Bogotá')
    # importación en contexto limpio
    ctx2 = b.new_context(locale='es-CO'); pg2 = ctx2.new_page(); pg2.goto(URL)
    f = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False); json.dump(exported, f); f.close()
    pg2.set_input_files('#importHistory', f.name); pg2.wait_for_timeout(300)
    ok('Flujo', 'importar historial en otro navegador', pg2.locator('#history > div').count() == 2, pg2.inner_text('#status'))
    pg2.set_input_files('#importHistory', f.name); pg2.wait_for_timeout(300)
    ok('Flujo', 'reimportar omite duplicados', 'Duplicados omitidos: 2' in pg2.inner_text('#status'), pg2.inner_text('#status'))
    ctx2.close()
    # transferencia a M08 y diagnóstico
    pg.select_option('#destination', '7'); pg.click('#transfer')
    ok('Flujo', 'transferir caudal a Renovaciones', near(grab(pg.locator('#mresult').inner_text(), 'Caudal exterior'), 1900.35 * CFM_M3H, ab=0.06))
    pg.locator('#nav button').nth(0).click()
    pg.select_option('#diagDest', 'ext'); pg.click('#diagFlow')
    pg.fill('#d_ext_t', '2000'); pg.fill('#d_ext_p', '10'); pg.fill('#d_inj_m', '1800')
    dg = pg.inner_text('#diagResult')
    ok('Flujo', 'diagnóstico: caudal importado y evaluado', re.search(r'(Caudal de e|E)xtracción: Dentro de tolerancia', dg) and 'Inyección/extracción' in dg, dg.split('\n')[0])
    pg.fill('#d_amp_m', '12'); pg.fill('#d_amp_t', '10')
    ok('Flujo', 'diagnóstico: corriente sobre el límite', 'Superior al límite' in pg.inner_text('#diagResult'))

    # ---------- Impresión ----------
    pg.emulate_media(media='print')
    hidden = pg.evaluate("['nav','#quick','#historyPanel'].map(s=>getComputedStyle(document.querySelector(s)).display)")
    ok('Impresión', 'menú, accesos e historial ocultos al imprimir', all(h == 'none' for h in hidden), str(hidden))
    pdf = pg.pdf(path=os.path.join(SHOTS, 'impresion.pdf') if SHOTS else None)
    ok('Impresión', 'genera PDF', len(pdf) > 10000, f'{len(pdf)//1024} kB')
    pg.emulate_media(media='screen')

    # ---------- CSP y red ----------
    before = len(csp)
    res = pg.evaluate("""async()=>{const o={};try{await fetch('https://example.com/');o.fetch='permitido'}catch(e){o.fetch='bloqueado'}
        o.img=await new Promise(r=>{const i=new Image();i.onload=()=>r('permitido');i.onerror=()=>r('bloqueado');i.src='https://example.com/x.png'});
        try{new Function('return 1')();o.eval='permitido'}catch(e){o.eval='bloqueado'}
        const s=document.createElement('script');s.src='https://example.com/x.js';document.head.append(s);
        o.form=document.createElement('form').action;return o}""")
    pg.wait_for_timeout(500)
    ok('Seguridad', 'fetch externo bloqueado (connect-src none)', res['fetch'] == 'bloqueado')
    ok('Seguridad', 'imagen externa bloqueada (img-src)', res['img'] == 'bloqueado')
    ok('Seguridad', 'eval/new Function bloqueado', res['eval'] == 'bloqueado')
    ok('Seguridad', 'violaciones CSP registradas por el navegador', len(csp) > before, f'{len(csp) - before} avisos')
    ok('Seguridad', 'ninguna petición de red completada durante toda la prueba', not net, ', '.join(net)[:150])
    ok('Seguridad', 'peticiones externas abortadas por el navegador', all(u.startswith('https://example.com') for u in failed) and len(failed) >= 1, '; '.join(f'{u} → {v}' for u, v in failed.items())[:200])
    ok('Carga', 'sin errores de JavaScript al final de la prueba', not errs, '; '.join(errs)[:150])
    ctx.close()

    # ---------- Móvil ----------
    m = b.new_context(viewport={'width': 375, 'height': 812}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='es-CO').new_page()
    m.goto(URL)
    overflow = []
    for i in range(m.locator('#nav button').count()):
        m.locator('#nav button').nth(i).click(); m.wait_for_timeout(50)
        if m.evaluate('document.documentElement.scrollWidth') > 375: overflow.append(i + 1)
        if SHOTS: (m.locator('#module1') if i == 0 else m.locator('#other')).screenshot(path=os.path.join(SHOTS, f'movil_M{i+1:02d}.png'))
    ok('Móvil', 'sin desbordamiento horizontal en todos los módulos (375 px)', not overflow, f'desbordan: {overflow}')
    navy = m.evaluate("document.getElementById('nav').getBoundingClientRect().top+scrollY")
    ok('Móvil', '[H-14 abierto] calculadoras a menos de 2 pantallas del inicio', navy < 1624, f'menú a {navy:.0f} px')
    b.close()

fails = [r for r in R if not r[2]]
print(f"\nResumen: {len(R) - len(fails)}/{len(R)} PASS")
json.dump([dict(area=a, caso=c, ok=o, detalle=d) for a, c, o, d in R], open(os.path.join(SHOTS or '.', 'funcional.json'), 'w'), ensure_ascii=False, indent=1)
sys.exit(1 if fails else 0)
