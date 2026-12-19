from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=['--no-sandbox'],**({'executable_path':sys.argv[1]} if len(sys.argv)>1 else {}))
    page=b.new_page(viewport={'width':375,'height':812});errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
    page.goto(Path('index.html').resolve().as_uri())
    page.get_by_role('link',name='13 · Diseño del local').click()
    def fill(label,v): page.locator('#guidedFields').get_by_label(label,exact=False).filter(visible=True).first.fill(v)
    def scroll(): assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    fill('Largo del local','10');fill('Ancho del local','8');fill('Altura libre','3');fill('Área de cocina','40');fill('Altitud','1000');fill('Temperatura exterior','32');fill('Temperatura interior','27')
    assert '240' in page.locator('#guidedFields .gd-result').inner_text();scroll()
    page.get_by_role('button',name='Siguiente: Equipos y campanas').click()
    page.get_by_label('Tipo de equipo').select_option('fryer')
    fill('Cantidad','3');fill('Ancho por equipo','80');fill('Fondo por equipo','90');fill('Altura entre cocción','100');fill('Potencia nominal','15');fill('Calor sensible que queda','1.5')
    assert '2.677' in page.locator('#guidedFields').inner_text(),page.locator('#guidedFields').inner_text()
    scroll()
    page.get_by_role('button',name='Siguiente: Inyección y calor').click()
    assert 'no puede enfriar' in page.locator('#guidedFields').inner_text();fill('Otras cargas sensibles','1')
    page.get_by_label('Tipo de aire de inyección').select_option('conditioned');fill('Temperatura del aire impulsado','20');scroll()
    page.get_by_role('button',name='5. Recorrido de ductos').click()
    ex=page.locator('#guidedFields > .gd-card').first
    ex.get_by_label('Longitud total').fill('50');ex.get_by_label('Cantidad de codos 90°').fill('7')
    assert 'Faltan pérdidas' in ex.inner_text()
    ex.locator('summary').click();ex.get_by_label('Pérdida de campana').fill('100');assert 'Faltan pérdidas' not in ex.inner_text();scroll()
    page.get_by_role('button',name='Siguiente: Resultado').click()
    assert 'Extractor' in page.locator('#guidedFields').inner_text();assert 'Inyector' in page.locator('#guidedFields').inner_text();scroll()
    page.reload();page.get_by_role('link',name='13 · Diseño del local').click();assert page.locator('#guidedFields').get_by_label('Largo del local').input_value()=='10'
    page.get_by_role('button',name='Abrir diseño avanzado').click();assert page.get_by_label('Largo interior (m)').is_visible();page.get_by_label('Largo interior (m)').fill('99');page.get_by_role('button',name='Volver al diseño guiado').click();assert page.locator('#guidedFields').get_by_label('Largo del local').input_value()=='10'
    page.get_by_role('button',name='Abrir diseño avanzado').click();assert page.get_by_label('Largo interior (m)').input_value()=='99';assert not errs,errs
    print('PASS guided mobile workflow, local draft, advanced coexistence, no JS errors');b.close()
