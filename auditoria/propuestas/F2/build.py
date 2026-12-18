"""Aplica F2 (levantamiento modular) sobre un index.html base. Uso: python3 build.py base.html salida.html"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
js = open(__file__.rsplit('/', 1)[0] + '/levantamiento.js', encoding='utf-8').read()

def rep(old, new):
    global s
    assert s.count(old) == 1, ('anchor', old[:60], s.count(old))
    s = s.replace(old, new)

css = ('.lev-card{border:1px solid #c9d8de;border-radius:12px;padding:8px 12px;margin:12px 0}'
       '.lev-card>summary{font-weight:700;font-size:1.1rem;padding:8px 0;cursor:pointer}'
       '.lev-sys{border:1px solid #dfe8eb;border-radius:10px;margin:10px 0;padding:10px;min-width:0}'
       '.lev-sys legend{font-weight:600}.lev-face{border-left:4px solid #0891b2;padding:6px 0 6px 10px;margin:10px 0}'
       '.lev-out{background:#f4f8fa;padding:10px;border-radius:6px;white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.4 system-ui;margin:8px 0}'
       '#levantamiento textarea{width:100%;font:inherit;padding:10px;border:1px solid #a8bcc4;border-radius:8px}'
       '@media print{#levantamiento button,#levantamiento summary::marker{display:none!important}.lev-card{break-inside:auto}}')
rep('</style>', css + '</style>')

html = ('<section id="levantamiento"><h2>Levantamiento técnico modular</h2>'
        '<p><small>Secciones independientes: complete solo lo medido. Cada sistema entra al balance con una sola fuente de caudal; '
        'Ak vacío se calcula con área bruta y se marca como estimación. Use dimensiones interiores en cm y velocidades en FPM.</small></p>'
        '<div id="levForm"></div><p id="levStatus" role="status" aria-live="polite"></p>'
        '<button id="levAdd" type="button">Agregar levantamiento al informe</button>'
        '<button id="levReset" type="button">Nuevo levantamiento en pantalla</button></section>')
rep('<section id="diagnostic"><h2>Diagnóstico técnico</h2>', html + '<section id="diagnostic"><h2>Diagnóstico rápido (formato anterior)</h2>')

rep("(y.module<=11||y.module===99)", "(y.module<=11||y.module===99||y.module===100)")
rep("if(y.module===99){const allowed", "if(y.module===100)return levValid(x);if(y.module===99){const allowed")
rep("item.module===99?'Diagnóstico técnico'", "item.module===100?'Levantamiento técnico modular':item.module===99?'Diagnóstico técnico'")
rep("x.module===99?'Diagnóstico técnico'", "x.module===100?'Levantamiento técnico modular':x.module===99?'Diagnóstico técnico'")
rep("if(item.module===99){$('diagFields')", "if(item.module===100){levLoad(x);showView('diagnostic');$('levantamiento').scrollIntoView();}else if(item.module===99){$('diagFields')")
rep("diagnostic:['diagnostic']", "diagnostic:['levantamiento','diagnostic']")
vjs = open(__file__.rsplit('/', 1)[0] + '/lev_valid.js', encoding='utf-8').read()
rep("try{const current=localStorage.getItem(surveyKey)", vjs + "try{const current=localStorage.getItem(surveyKey)")
i = s.rindex('</script>')
s = s[:i] + js + s[i:]
open(dst, 'w', encoding='utf-8').write(s)
print('ok', len(s))
