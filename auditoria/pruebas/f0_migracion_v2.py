"""F0 parte 2: migración de levantamientos v1 -> v2 (hvac08_surveys_v1 -> hvac08_surveys_v2).
Uso: python3 f0_migracion_v2.py candidata.html [produccion.html]
"""
import json, sys, copy
from playwright.sync_api import sync_playwright

CAND = sys.argv[1]
PROD = sys.argv[2] if len(sys.argv) > 2 else None
V1, V2, BK = 'hvac08_surveys_v1', 'hvac08_surveys_v2', 'hvac08_surveys_v1_respaldo'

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

results = []
def check(name, ok, detail=''):
    results.append((name, bool(ok), detail))
    print(('PASS ' if ok else 'FAIL ') + name + (' — ' + str(detail) if detail and not ok else ''))

def page_with(b, html, store, pre_js=None):
    ctx = b.new_context()
    pg = ctx.new_page()
    init = 'localStorage.clear();' + ''.join(
        f'localStorage.setItem({json.dumps(k)},{json.dumps(v)});' for k, v in store.items())
    pg.goto('file://' + html)
    pg.evaluate(init)
    if pre_js:
        pg.add_init_script(pre_js)
    pg.reload()
    return ctx, pg

def ls(pg, k):
    return pg.evaluate(f'localStorage.getItem({json.dumps(k)})')

def save_first(pg):
    # opens the first stored survey and saves it unchanged
    pg.evaluate("surveyOpen(JSON.parse(JSON.stringify(surveys[0])))")
    pg.evaluate("$('surveySave').click()")
    return pg.evaluate("$('surveyStatus').textContent")

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome')
    v1 = json.dumps([visit('a1'), visit('a2', 'PDV-002')])

    # 1. Load v1 without writing
    ctx, pg = page_with(b, CAND, {V1: v1})
    n = pg.evaluate('surveys.length'); blocked = pg.evaluate('surveyBlocked')
    check('1a carga v1: 2 visitas, sin bloqueo', n == 2 and not blocked, (n, blocked))
    check('1b carga no escribe v2 ni respaldo', ls(pg, V2) is None and ls(pg, BK) is None)
    mods = pg.evaluate('surveys[0].items.map(x=>x.module)')
    check('1c ítem 11 con d_ migrado a 99; 0 y 99 intactos', mods == [0, 99, 99], mods)
    check('1d schemaVersion 2 en memoria', pg.evaluate('surveys.every(x=>x.schemaVersion===2)'))
    # 2. First save: literal backup + v2
    st = save_first(pg)
    check('2a guardado correcto', 'guardado' in st.lower(), st)
    check('2b respaldo literal == v1 original', ls(pg, BK) == v1)
    check('2c v1 intacta', ls(pg, V1) == v1)
    v2 = json.loads(ls(pg, V2) or '[]')
    check('2d v2 con 2 visitas schemaVersion 2', len(v2) == 2 and all(x['schemaVersion'] == 2 for x in v2), len(v2))
    orig = json.loads(v1)
    same = all(json.dumps(a['items'][0]) == json.dumps(next(x for x in v2 if x['id'] == a['id'])['items'][0]) and
               next(x for x in v2 if x['id'] == a['id'])['items'][1]['inputs'] == a['items'][1]['inputs'] for a in orig)
    check('2e datos de ítems preservados', same)
    # 3. Reload: reads v2
    pg.reload()
    check('3 recarga lee v2 (2 visitas)', pg.evaluate('surveys.length') == 2 and not pg.evaluate('surveyBlocked'))
    ctx.close()

    # 4. Existing backup not overwritten
    ctx, pg = page_with(b, CAND, {V1: v1, BK: '["respaldo-previo"]'})
    save_first(pg)
    check('4 respaldo existente no se sobrescribe', ls(pg, BK) == '["respaldo-previo"]')
    ctx.close()

    # 5. Quota failure on v2 write
    quota = """(()=>{const o=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k==='hvac08_surveys_v2')throw new DOMException('quota','QuotaExceededError');return o.call(this,k,v)}})();"""
    ctx, pg = page_with(b, CAND, {V1: v1}, quota)
    st = save_first(pg)
    check('5a cuota: mensaje de error', 'no se pudo guardar' in st.lower(), st)
    check('5b cuota: v1 intacta, v2 ausente', ls(pg, V1) == v1 and ls(pg, V2) is None)
    ctx.close()
    # 5c Quota failure on backup write
    quota_bk = quota.replace('hvac08_surveys_v2', 'hvac08_surveys_v1_respaldo')
    ctx, pg = page_with(b, CAND, {V1: v1}, quota_bk)
    st = save_first(pg)
    check('5c cuota en respaldo: no escribe v2', 'no se pudo guardar' in st.lower() and ls(pg, V2) is None, st)
    ctx.close()

    # 6. Invalid v1 -> blocked, no mutation
    bad = json.dumps([visit('a1'), {'schemaVersion': 1, 'id': 'x', 'Pdv': '', 'items': []}])
    ctx, pg = page_with(b, CAND, {V1: bad})
    check('6a v1 inválida bloquea', pg.evaluate('surveyBlocked'))
    pg.evaluate("$('surveyNew').click()"); pg.evaluate("$('surveyPdv').value='P';$('surveySave').click()")
    check('6b sin mutación ni respaldo', ls(pg, V1) == bad and ls(pg, V2) is None and ls(pg, BK) is None)
    ctx.close()

    # 7. Duplicate IDs
    dup = json.dumps([visit('a1'), visit('a1')])
    ctx, pg = page_with(b, CAND, {V1: dup})
    check('7 ID duplicado bloquea', pg.evaluate('surveyBlocked'))
    ctx.close()

    # 8. Import v1 file
    ctx, pg = page_with(b, CAND, {})
    tmp = '/tmp/_imp_v1.json'; open(tmp, 'w').write(json.dumps(visit('imp1')))
    pg.set_input_files('#surveyImport', tmp)
    pg.wait_for_timeout(300)
    check('8 importa archivo v1 como v2', pg.evaluate("survey&&survey.id==='imp1'&&survey.schemaVersion===2"),
          pg.evaluate("$('surveyStatus').textContent"))
    # 8b XSS in imported text stays text
    x = visit('imp2'); x['Pdv'] = '<img src=x onerror="window.__x=1">'; x['items'][0]['equipment'] = '<svg onload="window.__x=1">'
    open(tmp, 'w').write(json.dumps(x)); pg.set_input_files('#surveyImport', tmp); pg.wait_for_timeout(300)
    pg.evaluate("$('surveySave').click()")
    check('8b XSS en importación no se ejecuta', not pg.evaluate('window.__x'))
    ctx.close()

    # 9. Divergence: v2 exists, older app later writes a new visit to v1
    v1b = json.dumps(json.loads(v1) + [visit('nuevo-en-v1', 'PDV-003')])
    v2s = json.dumps([dict(copy.deepcopy(x), schemaVersion=2) for x in json.loads(v1)])
    ctx, pg = page_with(b, CAND, {V1: v1b, V2: v2s})
    ids = pg.evaluate('surveys.map(x=>x.id)')
    warn = pg.evaluate("(document.getElementById('surveyLegacyNotice')||document.body).textContent.toLowerCase()")
    seen = 'nuevo-en-v1' in ids
    avisa = ('versión anterior' in warn or 'version anterior' in warn) and ('pendiente' in warn or 'después de la actualización' in warn)
    check('9 DIVERGENCIA: visita guardada con versión anterior tras migrar es visible o se avisa', seen or avisa,
          f'ids={ids}; la visita nuevo-en-v1 queda invisible sin aviso')
    ctx.close()

    # 10. Production app with v2 present keeps using v1 (no corruption)
    if PROD:
        ctx, pg = page_with(b, PROD, {V1: v1, V2: v2s})
        check('10 producción ignora v2 y sigue con v1', pg.evaluate('surveys.length') == 2 and not pg.evaluate('surveyBlocked'))
        ctx.close()
    b.close()

ok = sum(r[1] for r in results)
print(f'Resumen: {ok}/{len(results)} PASS')
