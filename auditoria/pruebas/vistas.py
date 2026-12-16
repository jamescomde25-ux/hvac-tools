"""Soporte de vistas separadas (showView) para las pruebas: antes de usar un elemento, abre la vista que lo contiene.
Sin efecto en páginas que no definen showView/viewGroups."""
from playwright.sync_api._generated import Page
_JS = """([sel,full])=>{try{try{document.querySelectorAll(full).forEach(e=>{let d=e.parentElement?.closest('details');while(d){d.open=true;d=d.parentElement?.closest('details')}})}catch(_){}
 if(typeof showView!=='function'||typeof viewGroups==='undefined')return;const el=document.querySelector(sel);if(!el)return;
 if(el.checkVisibility&&el.checkVisibility())return;
 const g=Object.entries(viewGroups).find(([k,ids])=>ids.some(id=>{const n=document.getElementById(id);return n&&n.contains(el)}));if(g)showView(g[0]);}catch(e){}}"""
def _wrap(name):
    orig = getattr(Page, name)
    def f(self, selector, *a, **k):
        if isinstance(selector, str) and selector.startswith('#'):
            try: self.evaluate(_JS, [selector.split(' ')[0].split('>')[0].split(':')[0].split('[')[0] or selector, selector])
            except Exception: pass
        return orig(self, selector, *a, **k)
    setattr(Page, name, f)
for n in ('fill', 'click', 'check', 'select_option', 'input_value', 'inner_text', 'set_input_files', 'locator', 'dispatch_event', 'is_visible', 'get_attribute'):
    _wrap(n)

# Etiquetas: acepta los nombres anteriores y los de ca187cc («Ancho interior (cm)», «Punto 1 (FPM)»).
import re as _re
from playwright.sync_api._generated import Locator as _Locator
def _label_map(text):
    if not isinstance(text, str): return text
    m = _re.fullmatch(r'(Ancho|Alto|Diámetro) \(cm\)', text)
    if m: return _re.compile(rf'^\s*{m.group(1)}( interior)? \(cm\)\s*$')
    m = _re.fullmatch(r'P(\d+) \(FPM\)', text)
    if m: return _re.compile(rf'^\s*(P|Punto )({m.group(1)}) \(FPM\)\s*$')
    return text
for _cls in (_Locator, Page):
    _orig_gbl = _cls.get_by_label
    def _gbl(self, text, *a, _o=_orig_gbl, **k): return _o(self, _label_map(text), *a, **k)
    _cls.get_by_label = _gbl
