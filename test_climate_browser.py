# Browser acceptance. Run python test_climate_browser.py [path-to-chromium] [html]
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    opts={'args':['--no-sandbox']}
    if len(sys.argv)>1 and sys.argv[1]!='-': opts['executable_path']=sys.argv[1]
    b=p.chromium.launch(**opts)
    page=b.new_page(viewport={'width':375,'height':812});errs=[]
    page.on('pageerror',lambda e:errs.append(str(e)))
    page.goto(Path(sys.argv[2] if len(sys.argv)>2 else 'index.html').resolve().as_uri())
    page.get_by_role('link',name='13 · Diseño del local').click()
    root=page.locator('#guidedFields')
    def fill(label,v): root.get_by_label(label,exact=False).filter(visible=True).first.fill(v)
    def select(label,v): root.get_by_label(label,exact=False).filter(visible=True).first.select_option(v)
    def scroll(): assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    fill('Largo del local','10');fill('Ancho del local','8');fill('Altura libre','3');fill('Área de cocina','40');fill('Altitud','1000');fill('Temperatura exterior','32');fill('Temperatura interior','26')
    assert '240' in root.locator('.gd-result').inner_text();scroll()
    page.get_by_role('button',name='Siguiente: Equipos y campanas').click()
    select('Tipo de equipo','fryer')
    fill('Cantidad','3');fill('Ancho por equipo','80');fill('Fondo por equipo','90');fill('Altura entre cocción','100');fill('Potencia nominal','15');fill('Calor sensible que queda','1,5')
    assert '2.677' in root.inner_text();scroll()
    page.get_by_role('button',name='Siguiente: Inyección y calor').click()
    fill('Otras cargas sensibles','1');select('Tipo de aire de inyección','conditioned');fill('Temperatura del aire impulsado','20');scroll()
    page.get_by_role('button',name='Siguiente: Clima y electricidad').click()
    fill('Humedad exterior con la temperatura','80')
    assert 'deshumidificación' in root.inner_text()
    select('Dato de humedad del día caluroso','wb');fill('Bulbo húmedo coincidente','27')
    fill('Carga latente interna','2');fill('Humedad relativa del aire acondicionado','90')
    root.get_by_text('Otro escenario: día de mayor humedad',exact=False).click()
    root.locator('[data-gd-detail="humid"]').get_by_label('Dato de humedad').select_option('dew')
    assert root.locator('[data-gd-detail="humid"]').get_attribute('open') is not None
    fill('Temperatura exterior simultánea','30');fill('Rocío simultáneo','27')
    select('Suministro','3');fill('Tensión entre líneas','220');fill('Capacidad admisible documentada','45');fill('Demanda máxima simultánea','35');fill('Demanda aparente conjunta adicional','12')
    assert 'Capacidad insuficiente' in root.inner_text()
    root.get_by_text('Verificar por corriente y por fase',exact=False).click();fill('Límite de corriente','100');fill('Corriente simultánea existente L1','60');fill('Corriente simultánea existente L2','70');fill('Corriente simultánea existente L3','95');fill('Corriente adicional de diseño L1','20');fill('Corriente adicional de diseño L2','10');fill('Corriente adicional de diseño L3','10')
    assert 'Una línea supera su límite' in root.inner_text();scroll()
    page.get_by_role('button',name='Siguiente: Recorrido de ductos').click()
    ex=root.locator(':scope > .gd-card').first
    ex.get_by_label('Longitud total').fill('50');ex.get_by_label('Cantidad de codos 90°').fill('7')
    assert 'Faltan pérdidas' in ex.inner_text();scroll()
    page.get_by_role('button',name='Siguiente: Resultado').click()
    assert 'Clima y capacidad eléctrica' in root.inner_text();assert 'revisar línea sobrecargada' in root.inner_text();scroll()
    page.reload();page.get_by_role('link',name='13 · Diseño del local').click();assert root.get_by_label('Largo del local').input_value()=='10';page.get_by_role('button',name='4. Clima y electricidad').click();assert root.get_by_label('Bulbo húmedo coincidente').input_value()=='27'
    page.get_by_role('button',name='Abrir diseño avanzado').click();assert page.get_by_label('Largo interior (m)').is_visible()
    assert not errs,errs
    print('PASS 375 px climate, dual scenarios, phase capacity, duct, draft, advanced coexistence');b.close()
