"""Soporte de vistas separadas (showView) para las pruebas: antes de usar un elemento, abre la vista que lo contiene.
Sin efecto en páginas que no definen showView/viewGroups."""
from playwright.sync_api._generated import Page
_JS = """sel=>{try{if(typeof showView!=='function'||typeof viewGroups==='undefined')return;const el=document.querySelector(sel);if(!el)return;
 if(el.checkVisibility&&el.checkVisibility())return;
 const g=Object.entries(viewGroups).find(([k,ids])=>ids.some(id=>{const n=document.getElementById(id);return n&&n.contains(el)}));if(g)showView(g[0]);}catch(e){}}"""
def _wrap(name):
    orig = getattr(Page, name)
    def f(self, selector, *a, **k):
        if isinstance(selector, str) and selector.startswith('#'):
            try: self.evaluate(_JS, selector.split(' ')[0].split('>')[0].split(':')[0].split('[')[0] or selector)
            except Exception: pass
        return orig(self, selector, *a, **k)
    setattr(Page, name, f)
for n in ('fill', 'click', 'check', 'select_option', 'input_value', 'inner_text', 'set_input_files', 'locator', 'dispatch_event', 'is_visible', 'get_attribute'):
    _wrap(n)
