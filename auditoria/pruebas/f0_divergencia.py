"""F0: incorporación de cambios guardados en v1 después de migrar a v2.
Uso: python3 f0_divergencia.py candidata.html
"""
import json, sys, copy
from playwright.sync_api import sync_playwright
def duct():
    return {'shape': 'r', 'w': '50', 'h': '40', 'd': '', 'n': 1, 'v': ['500'] + [''] * 24}

def visit(id_, pdv='PDV-001'):
    return {'schemaVersion': 1, 'id': id_, 'Pdv': pdv, 'Site': 'Rest', 'City': 'Bogotá', 'Date': '2026-12-10',
            'Tech': 'T', 'Provider': 'P', 'Notes': 'n',
            'items': [
                {'module': 0, 'phase': 'Antes', 'equipment': 'Extractor 1', 'notes': '', 'result': 'r',
                 'inputs': {'num': 1, 'data': [duct()]}},
                {'module': 99, 'phase': 'Antes', 'equipment': 'Diag', 'notes': '', 'result': 'r',
                 'inputs': {'d_ext_m': '3000', 'd_ex_drive': '2', 'd_z0_m': '24.5'}},
                {'module': 11, 'equipment': 'Diag antiguo', 'notes': '', 'result': 'r',
                 'inputs': {'d_ext_m': '2800', 'd_ext_t': '3000'}},
            ]}


CAND = sys.argv[1]
V1, V2, BK, SY = 'hvac08_surveys_v1', 'hvac08_surveys_v2', 'hvac08_surveys_v1_respaldo', 'hvac08_surveys_v1_incorporado'
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + (' — ' + str(detail) if detail and not ok else ''))

def v2of(xs): return [dict(copy.deepcopy(x), schemaVersion=2) for x in xs]

def open_page(b, store, init=None, mobile=False):
    ctx = b.new_context(viewport={'width': 375, 'height': 800} if mobile else None)
    pg = ctx.new_page(); pg.on('dialog', lambda d: d.accept())
    pg.goto('file://' + CAND)
    pg.evaluate('localStorage.clear();' + ''.join(f'localStorage.setItem({json.dumps(k)},{json.dumps(v)});' for k, v in store.items()))
    if init: pg.add_init_script(init)
    pg.reload(); pg.evaluate("typeof showView==='function'&&showView('historyPanel')")
    return ctx, pg

notice = lambda pg: pg.evaluate("($('surveyLegacyNotice')||{}).innerText||''")
click = lambda pg: pg.evaluate("[...document.querySelectorAll('#surveyLegacyNotice button')].forEach(b=>b.click())")
ids = lambda pg: pg.evaluate('surveys.map(x=>x.id)')
ls = lambda pg, k: pg.evaluate(f'localStorage.getItem({json.dumps(k)})')

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome')
    base = [visit('a1'), visit('a2', 'PDV-002')]
    bk = json.dumps(base)

    # A. Nothing changed -> no notice
    ctx, pg = open_page(b, {V1: bk, BK: bk, V2: json.dumps(v2of(base))})
    check('A sin cambios en v1: sin aviso', notice(pg).strip() == '', notice(pg))
    ctx.close()

    # B. New visit in v1 (case 9/21)
    v1 = base + [visit('nuevo', 'PDV-003')]
    st = {V1: json.dumps(v1), BK: bk, V2: json.dumps(v2of(base))}
    ctx, pg = open_page(b, st)
    check('B1 aviso con 1 pendiente', notice(pg).startswith('1 '), notice(pg))
    click(pg)
    check('B2 incorporada', ids(pg) == ['a1', 'a2', 'nuevo'], ids(pg))
    check('B3 respaldo original inmutable', ls(pg, BK) == bk)
    check('B4 checkpoint = v1 vigente', ls(pg, SY) == json.dumps(v1))
    check('B5 v1 intacta', ls(pg, V1) == json.dumps(v1))
    pg.reload()
    check('B6 tras recarga: persistida y sin aviso', ids(pg) == ['a1', 'a2', 'nuevo'] and notice(pg).strip() == '', (ids(pg), notice(pg)))
    ctx.close()

    # C. Conflict: same id modified in v1 and in v2
    v1c = copy.deepcopy(base); v1c[0]['Notes'] = 'editado en version vieja'
    v2c = v2of(base); v2c[0]['Notes'] = 'editado en version nueva'
    ctx, pg = open_page(b, {V1: json.dumps(v1c), BK: bk, V2: json.dumps(v2c)})
    click(pg)
    s = pg.evaluate('surveys.map(x=>[x.id,x.Notes])')
    check('C1 conflicto: copia -v1-1, nada sobrescrito',
          ['a1', 'editado en version nueva'] in s and ['a1-v1-1', 'editado en version vieja'] in s and len(s) == 3, s)
    # C2 second click / idempotence
    click(pg); pg.reload(); click(pg)
    check('C2 reintento no duplica', len(ids(pg)) == 3, ids(pg))
    ctx.close()

    # D. v1 changed identically to v2 -> skip
    v1d = copy.deepcopy(base); v1d[0]['Notes'] = 'igual'
    v2d = v2of(base); v2d[0]['Notes'] = 'igual'
    ctx, pg = open_page(b, {V1: json.dumps(v1d), BK: bk, V2: json.dumps(v2d)})
    click(pg)
    check('D cambio idéntico en ambas: no crea copia', len(ids(pg)) == 2, ids(pg))
    ctx.close()

    # E. Pre-existing -v1-1 id with different content -> -v1-2
    v2e = v2of(base); v2e[0]['Notes'] = 'nueva'; extra = dict(copy.deepcopy(v2e[1]), id='a1-v1-1'); v2e.append(extra)
    ctx, pg = open_page(b, {V1: json.dumps(v1c), BK: bk, V2: json.dumps(v2e)})
    click(pg)
    check('E colisión con -v1-1 existente → -v1-2', 'a1-v1-2' in ids(pg) and len(ids(pg)) == 4, ids(pg))
    ctx.close()

    # F. Checkpoint write fails -> retry is idempotent
    fail_sync = "(()=>{const o=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k==='hvac08_surveys_v1_incorporado'&&!sessionStorage.getItem('ok'))throw new DOMException('q','QuotaExceededError');return o.call(this,k,v)}})();"
    ctx, pg = open_page(b, st, fail_sync)
    click(pg)
    msg = pg.evaluate("$('surveyStatus').textContent")
    check('F1 fallo de checkpoint: mensaje de reintento', 'vuelva a intentar' in msg, msg)
    check('F2 v2 ya escrita, checkpoint ausente', json.loads(ls(pg, V2))[-1]['id'] == 'nuevo' and ls(pg, SY) is None)
    pg.evaluate("sessionStorage.setItem('ok','1')"); pg.reload(); click(pg)
    check('F3 reintento: sin duplicados y checkpoint escrito', ids(pg).count('nuevo') == 1 and ls(pg, SY) is not None, ids(pg))
    ctx.close()

    # G. Quota on v2 write -> nothing changes
    fail_v2 = fail_sync.replace('hvac08_surveys_v1_incorporado', 'hvac08_surveys_v2')
    ctx, pg = open_page(b, st, fail_v2)
    click(pg)
    check('G cuota en v2: sin cambios, aviso sigue', json.loads(ls(pg, V2)) == v2of(base) and ids(pg) == ['a1', 'a2'] and notice(pg).startswith('1 '), ids(pg))
    ctx.close()

    # H. Open draft untouched
    ctx, pg = open_page(b, st)
    pg.evaluate("surveyOpen(JSON.parse(JSON.stringify(surveys[0])));$('surveyNotes').value='borrador sin guardar'")
    click(pg)
    check('H borrador abierto intacto', pg.evaluate("survey.id==='a1'&&$('surveyNotes').value==='borrador sin guardar'"))
    ctx.close()

    # I. v1 appears with no backup (v1 did not exist at migration)
    ctx, pg = open_page(b, {V1: json.dumps([visit('solo-v1')]), V2: json.dumps(v2of(base))})
    click(pg)
    check('I v1 nueva sin respaldo previo: se incorpora', 'solo-v1' in ids(pg), ids(pg))
    ctx.close()

    # J. Invalid v1 -> safe message, no button
    ctx, pg = open_page(b, {V1: '[{"bad":1}]', BK: bk, V2: json.dumps(v2of(base))})
    t = notice(pg)
    check('J v1 inválida: mensaje seguro sin botón', 'conserve' in t.lower() and pg.evaluate("document.querySelectorAll('#surveyLegacyNotice button').length") == 0, t)
    ctx.close()

    # K. XSS in legacy visit
    x = visit('xss'); x['Pdv'] = '<img src=x onerror="window.__x=1">'
    ctx, pg = open_page(b, {V1: json.dumps(base + [x]), BK: bk, V2: json.dumps(v2of(base))})
    click(pg); pg.wait_for_timeout(200)
    check('K XSS en visita incorporada no se ejecuta', not pg.evaluate('window.__x') and 'xss' in ids(pg))
    ctx.close()

    # L. Mobile layout
    ctx, pg = open_page(b, st, mobile=True)
    sw = pg.evaluate('document.documentElement.scrollWidth')
    vis = pg.evaluate("(()=>{const b=document.querySelector('#surveyLegacyNotice button');if(!b)return false;const r=b.getBoundingClientRect();return r.width>0&&r.right<=375&&r.height>=40})()")
    check('L móvil 375 px: sin desbordamiento, botón visible ≥40 px', sw <= 375 and vis, (sw, vis))
    ctx.close()
    b.close()
print(f'Resumen: {sum(results)}/{len(results)} PASS')
