from playwright.sync_api import sync_playwright
from pathlib import Path
import math,json
with sync_playwright() as p:
 b=p.chromium.launch(args=['--no-sandbox'])
 ctx=b.new_context(viewport={'width':375,'height':812});page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
 page.goto(Path('index.html').resolve().as_uri());page.wait_for_timeout(200)
 assert not errors,errors
 page.locator('a[href="#diagnostic"]').first.click();assert page.locator('#mdEditor').is_visible();assert page.locator('#legacyDiag').is_visible();assert not page.locator('#diagFields').is_visible()
 page.get_by_role('button',name='+ Agregar sistema de extracción').click();page.get_by_role('button',name='+ Agregar campana').click();page.get_by_role('button',name='+ Agregar boca').click();page.get_by_role('button',name='+ Agregar boca').click();page.get_by_role('button',name='+ Agregar sistema de inyección').click();page.get_by_role('button',name='+ Agregar rejilla').click()
 print('UI add lists OK')
 print(page.evaluate('''()=>{const h=mdData.extraccion[0].campanas[0];Object.assign(h.bocas[0],{a:'37',b:'76',lecturas:['1000','1100']});Object.assign(h.bocas[1],{a:'27',b:'27',lecturas:['1000']});mdData.extraccion[0].fuente='bocas';let i=mdData.inyeccion[0];i.fuente='rejillas';Object.assign(i.rejillas[0],{tipo:'4vias',a:'50',b:'50',ak:'0.8',vias:[['500'],['500'],['500'],['500']]});mdRender();return {valid:mdValid(mdData),x:mdSystemFlow(mdData.extraccion[0],'extraccion'),i:mdSystemFlow(i,'inyeccion'),balance:mdBalance(mdData)}}'''))
 result=page.evaluate('''()=>{let h=mdData.extraccion[0].campanas[0],i=mdData.inyeccion[0];return {balance:mdBalance(mdData),good:mdValid(mdData),flow:mdFaceResult(h.bocas[0])}}''')
 assert result['good'],result
 assert abs(result['flow']['q']-37*76/929.0304*1050)<0.001
 assert abs(result['balance']['I']-50*50/929.0304*.8*500)<0.001
 assert page.evaluate('''()=>{let i=mdData.inyeccion[0].rejillas[0];i.ak='';let out=mdBalance(mdData)===null&&mdFaceResult(i,true).estimated;i.ak='0.8';return out}''')
 assert page.evaluate('''()=>{let s=mdData.extraccion[0],old=s.medicion;Object.assign(s.medicion,{a:'50',b:'50',lecturas:['1000']});return mdSystemFlow(s,'extraccion').q===mdCaudales(s,'extraccion').bocas.q}''')
 # new survey and module 100 persistence, editing, report regenerated
 page.locator('a[href="#survey"]').first.click();page.locator('#surveyNew').click();page.locator('#surveyPdv').fill('F23');page.locator('#surveySite').fill('Test');page.locator('a[href="#diagnostic"]').first.click();
 page.evaluate('''()=>{mdData.extraccion.push(mdSystem('extraccion'));let s=mdData.extraccion[0];s.nombre='E1';s.fuente='ducto';Object.assign(s.medicion,{a:'50',b:'50',lecturas:['1000']});s.equipo.modelo='<img src=x onerror=alert(1)>';s.electrico.fases='3';Object.assign(s.electrico,{v1:'220',v2:'218',v3:'222',a1:'10',a2:'9',a3:'11'});mdData.zonas.push({nombre:'Fritura',temp:'35',hr:'60',hora:'12:00',notas:''});mdRender();}''')
 page.locator('#mdSave').click();assert page.evaluate('survey.items[0].module===100 && surveyInputs(survey.items[0])');page.locator('a[href="#survey"]').first.click();page.locator('#surveySave').click();assert page.evaluate('JSON.parse(localStorage.getItem(surveyKey))[0].items[0].module===100');page.reload();assert not errors,errors
 page.locator('a[href="#historyPanel"]').first.click();page.get_by_role('button',name='Abrir visita',exact=False).first.click();assert page.get_by_text('Diagnóstico modular · Sistemas de ventilación mecánica',exact=True).is_visible();page.get_by_role('button',name='Editar medición y recalcular').click();assert page.locator('#mdEditor').is_visible();assert page.evaluate("mdData.extraccion[0].equipo.modelo==='<img src=x onerror=alert(1)>'");assert page.locator('#mdEditor img').count()==0
 page.evaluate("mdData.zonas[0].temp='36';mdRender()");page.locator('#mdSave').click();page.locator('a[href="#survey"]').first.click();page.locator('#surveySave').click();assert page.evaluate('survey.items.length===1 && survey.items[0].inputs.zonas[0].temp==="36"');page.evaluate('window.print=()=>{}');page.locator('#surveyPrint').click();assert page.locator('#surveyPrintPage').inner_text().find('Fritura: 36 °C')>=0;assert page.locator('#surveyPrintPage img').count()==0
 page.evaluate("document.body.classList.remove('survey-print');document.getElementById('surveyPrintPage').hidden=true");page.locator('a[href="#diagnostic"]').first.click();assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');
 print('PASS modular calculations, estimated exclusion, one source, save/reload/edit/print, XSS text, mobile width. Errors:',errors)
 b.close()
