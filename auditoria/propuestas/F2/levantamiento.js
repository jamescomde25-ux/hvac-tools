
// F2/F3 — Levantamiento modular (module 100). Plain DOM, textContent only; no external files (works from file://).
const levNewFace=tipo=>({tipo,forma:'r',ancho:'',alto:'',ak:'',lect:['','','','']});
const levNewSystem=tipo=>({tipo,nombre:'',fuente:tipo==='ext'?'terminales':'terminales',ductoQ:'',caras:[levNewFace(tipo==='ext'?'filtro':'fija')],marca:'',modelo:'',serie:'',transmision:'',rpmMotor:'',rpmVent:'',fases:'3',V:['','',''],A:['','',''],fp:'',aPlaca:'',notas:''});
const levNew=()=>({v:1,sistemas:[levNewSystem('ext'),levNewSystem('inj')],zonas:[{nombre:'Cocina',temp:'',hr:'',notas:''}],hallazgos:'',recomendaciones:''});
let lev=levNew();
// ---------- calculations (pure; F1 criteria) ----------
const levN=v=>{const s=String(v??'').trim();if(s===''||THOUSANDS.test(s)||!surveyNumeric(s))return null;const n=Number(s);return Number.isFinite(n)?n:null;};
const levPos=v=>{const n=levN(v);return n!==null&&n>0?n:null;};
function levMean(list){const xs=(list||[]).filter(v=>String(v??'').trim()!=='');if(!xs.length)return {v:null,n:0};const ns=xs.map(levN);if(ns.some(n=>n===null))return {v:null,n:xs.length,err:'lectura no numérica'};if(ns.some(n=>n<0))return {v:null,n:xs.length,err:'lectura negativa (¿flujo inverso?)'};return {v:ns.reduce((a,b)=>a+b,0)/ns.length,n:ns.length};}
function levFace(c){
 const w=levPos(c.ancho),h=levPos(c.alto);const cm2=c.forma==='c'?(w===null?null:Math.PI*w*w/4):(w===null||h===null?null:w*h);
 if(cm2===null)return {q:null,err:'dimensiones incompletas'};
 const akRaw=String(c.ak??'').trim();let ak=1,bruta=true;if(akRaw!==''){ak=levPos(akRaw);bruta=false;if(ak===null||ak>1)return {q:null,err:'Ak inválido (0 < Ak ≤ 1)'};}
 const m=levMean(c.lect);if(m.v===null)return {q:null,err:m.err||'sin lecturas'};
 return {q:cm2/929.0304*ak*m.v,area:cm2,fpm:m.v,n:m.n,ak,bruta};
}
function levSystem(s){
 const faces=s.caras.map(levFace);const group=g=>{const idx=s.caras.map((c,i)=>i).filter(i=>(s.caras[i].tipo==='boca')===(g==='boca'));if(!idx.length)return null;if(idx.some(i=>faces[i].q===null))return {q:null,err:'cara '+(idx.find(i=>faces[i].q===null)+1)+': '+faces[idx.find(i=>faces[i].q===null)].err};return {q:idx.reduce((t,i)=>t+faces[i].q,0),bruta:idx.some(i=>faces[i].bruta),n:idx.length};};
 const fuentes={terminales:group('terminales'),boca:group('boca'),ducto:levN(s.ductoQ)!==null&&levN(s.ductoQ)>=0?{q:levN(s.ductoQ),bruta:false}:null};
 const sel=fuentes[s.fuente];
 const cross=Object.entries(fuentes).filter(([k,v])=>k!==s.fuente&&v&&v.q!==null&&sel&&sel.q>0).map(([k,v])=>[k,v.q,100*(v.q-sel.q)/sel.q]);
 return {faces,fuentes,sel,cross,elec:levElec(s)};
}
function levUnb(ns){const avg=ns.reduce((a,b)=>a+b,0)/ns.length;return avg>0?100*Math.max(...ns.map(v=>Math.abs(v-avg)))/avg:null;}
function levElec(s){
 const k=s.fases==='1'?1:3,Vs=s.V.slice(0,k),As=s.A.slice(0,k);
 if([...Vs,...As].every(v=>String(v).trim()===''))return null;
 const V=Vs.map(levN),A=As.map(levN);if([...V,...A].some(n=>n===null||n<0))return {err:'Complete '+(k===3?'V12, V23, V31 e I1, I2, I3':'V e I')+' con valores numéricos.'};
 const vm=V.reduce((a,b)=>a+b,0)/k,am=A.reduce((a,b)=>a+b,0)/k,fp=levPos(s.fp),placa=levPos(s.aPlaca);
 return {k,vm,am,vu:k===3?levUnb(V):null,au:k===3&&am>0?levUnb(A):null,p:fp!==null&&fp<=1?(k===3?Math.sqrt(3):1)*vm*am*fp:null,fpErr:String(s.fp).trim()!==''&&(fp===null||fp>1),carga:placa!==null?100*Math.max(...A)/placa:null,parado:am===0};
}
const LEV_FUENTE={terminales:'Filtros / rejillas',boca:'Boca de campana',ducto:'Recorrido en ducto (M01)'};
function levReport(x){
 const L=[],sys=x.sistemas.map(s=>[s,levSystem(s)]);let ext=0,inj=0,extOk=true,injOk=true,est=false,nE=0,nI=0;
 for(const [s,r] of sys){
  const name=(s.tipo==='ext'?'Extracción':'Inyección')+' · '+(s.nombre.trim()||'sin nombre');L.push(name);
  if(s.marca||s.modelo||s.serie)L.push('  Equipo: '+[s.marca,s.modelo,s.serie&&('serie '+s.serie)].filter(Boolean).join(' · '));
  if(s.transmision)L.push('  Transmisión: '+s.transmision+(levPos(s.rpmMotor)?' · motor '+f(levPos(s.rpmMotor),0)+' RPM':'')+(levPos(s.rpmVent)?' · ventilador '+f(levPos(s.rpmVent),0)+' RPM':''));
  r.faces.forEach((c,i)=>{const t=LEV_CARAS.find(([k])=>k===s.caras[i].tipo)[1];L.push('  '+(i+1)+'. '+t+': '+(c.q===null?c.err:f(c.q,0)+' CFM ('+f(c.fpm,0)+' FPM prom. de '+c.n+' lecturas'+(c.bruta?'; estimación con área bruta, sobrestima':'; Ak '+f(c.ak,2))+')'));});
  if(r.sel&&r.sel.q!==null){L.push('  Caudal del sistema ('+LEV_FUENTE[s.fuente]+'): '+f(r.sel.q,0)+' CFM'+(r.sel.bruta?' — ESTIMADO con área bruta':''));if(s.tipo==='ext'){ext+=r.sel.q;nE++;}else{inj+=r.sel.q;nI++;}if(r.sel.bruta)est=true;}
  else{L.push('  Caudal del sistema: sin dato en la fuente elegida ('+LEV_FUENTE[s.fuente]+(r.sel&&r.sel.err?'; '+r.sel.err:'')+').');if(s.tipo==='ext')extOk=false;else injOk=false;}
  for(const [k,q,d] of r.cross)L.push('  Verificación cruzada '+LEV_FUENTE[k]+': '+f(q,0)+' CFM ('+(d>=0?'+':'')+f(d,1)+' %; no se suma)');
  const e=r.elec;if(e){if(e.err)L.push('  Eléctrico: '+e.err);else{L.push('  Eléctrico ('+(e.k===3?'trifásico':'monofásico')+'): V prom. '+f(e.vm,1)+' V · I prom. '+f(e.am,2)+' A'+(e.p!==null?' · P ≈ '+f(e.p/1000,2)+' kW':'')+(e.carga!==null?' · carga '+f(e.carga,0)+' % de placa':''));
   if(e.fpErr)L.push('  FP inválido: use un valor entre 0 y 1.');
   if(e.vu!==null){L.push('  Desbalance de tensión: '+f(e.vu,2)+' %'+(e.vu>5?' — NO OPERAR: supera 5 % (NEMA MG 1)':e.vu>1?' — superior a 1 %: reducir carga según NEMA MG 1 y revisar alimentación':''));}
   if(e.parado)L.push('  Corriente 0 en todas las fases: equipo detenido.');else if(e.au!==null)L.push('  Desbalance de corriente: '+f(e.au,1)+' %'+(e.au>10?' — revisar motor, conexiones y alimentación':''));
   if(e.carga!==null&&e.carga>100)L.push('  Corriente superior a la de placa: revisar carga y protección.');}}
  if(s.notas.trim())L.push('  Notas: '+s.notas.trim());
 }
 L.push('');L.push('Balance (una fuente por sistema; las verificaciones cruzadas no se suman)');
 if(!nE||!nI||!extOk||!injOk)L.push('  Incompleto: '+(!nE||!extOk?'falta caudal de extracción. ':'')+(!nI||!injOk?'falta caudal de inyección.':''));
 if(nE)L.push('  Extracción total: '+f(ext,0)+' CFM'+(!extOk?' (parcial)':''));
 if(nI)L.push('  Inyección total: '+f(inj,0)+' CFM'+(!injOk?' (parcial)':''));
 if(nE&&nI&&extOk&&injOk){L.push('  Balance neto (inyección − extracción): '+f(inj-ext,0)+' CFM');if(ext>0){const rp=100*inj/ext;L.push('  Reposición: '+f(rp,1)+' % de la extracción'+(rp>100?' — presión positiva: el aire de cocina puede migrar a otras áreas':''));}if(est)L.push('  ESTIMADO: incluye caudales con área bruta (sin Ak). No es un balance verificado.');}
 const zs=x.zonas.filter(z=>z.nombre.trim()||String(z.temp).trim()||String(z.hr).trim());
 if(zs.length){L.push('');L.push('Temperaturas por zona');for(const z of zs){const t=levN(z.temp),h=levN(z.hr);L.push('  '+(z.nombre.trim()||'Zona')+': '+(t===null?'—':f(t,1)+' °C')+(h===null?'':' · '+f(h,0)+' % HR')+(String(z.hr).trim()!==''&&(h===null||h<0||h>100)?' (HR inválida)':'')+(z.notas.trim()?' · '+z.notas.trim():''));}}
 if(x.hallazgos.trim()){L.push('');L.push('Hallazgos');L.push('  '+x.hallazgos.trim());}
 if(x.recomendaciones.trim()){L.push('');L.push('Recomendaciones');L.push('  '+x.recomendaciones.trim());}
 return L.join('\n');
}
// ---------- UI ----------
function levEl(tag,props,...kids){const e=document.createElement(tag);Object.assign(e,props||{});for(const k of kids)e.append(k);return e;}
function levField(parent,label,obj,key,opt={}){
 const lab=levEl('label',{});lab.append(document.createTextNode(label));let inp;
 if(opt.options){inp=levEl('select');for(const [v,l] of opt.options)inp.add(new Option(l,v));inp.value=obj[key];inp.onchange=()=>{obj[key]=inp.value;opt.rerender?levRender():levCompute();};}
 else if(opt.area){inp=levEl('textarea',{rows:3,maxLength:LEV_MAX.text});inp.value=obj[key];inp.oninput=()=>{obj[key]=inp.value;levCompute();};}
 else{inp=levEl('input',{type:'text'});if(opt.text){inp.maxLength=opt.max||200;inp.setAttribute('data-texto','1');}else{inp.setAttribute('data-decimal','1');inp.inputMode='decimal';}inp.value=obj[key];inp.oninput=()=>{obj[key]=inp.value;levCompute();};}
 inp.setAttribute('aria-label',label);if(opt.id)inp.id=opt.id;lab.append(inp);parent.append(lab);return inp;
}
function levBtn(parent,text,fn,dis){const b=levEl('button',{type:'button',textContent:text,disabled:!!dis});b.onclick=fn;parent.append(b);return b;}
function levRender(){
 const root=$('levForm');root.replaceChildren();
 for(const tipo of ['ext','inj']){
  const card=levEl('details',{className:'lev-card',open:true});card.append(levEl('summary',{textContent:tipo==='ext'?'1. Extracción':'2. Inyección'}));
  lev.sistemas.forEach((s,si)=>{if(s.tipo!==tipo)return;const box=levEl('fieldset',{className:'lev-sys'});box.append(levEl('legend',{textContent:(tipo==='ext'?'Sistema de extracción ':'Sistema de inyección ')+(lev.sistemas.filter((x,j)=>x.tipo===tipo&&j<=si).length)}));
   const g=levEl('div',{className:'grid'});levField(g,'Nombre / ubicación',s,'nombre',{text:true});levField(g,'Fuente del caudal del sistema',s,'fuente',{options:Object.entries(LEV_FUENTE).filter(([k])=>tipo==='ext'||k!=='boca').map(([k,l])=>[k,tipo==='inj'&&k==='terminales'?'Rejillas / difusores':l])});box.append(g);
   box.append(levEl('p',{},levEl('small',{textContent:'Solo la fuente elegida entra al balance; las demás se muestran como verificación cruzada.'})));
   s.caras.forEach((c,ci)=>{const fc=levEl('div',{className:'lev-face'});fc.append(levEl('strong',{textContent:'Cara '+(ci+1)}));const fg=levEl('div',{className:'grid'});
    levField(fg,'Tipo',c,'tipo',{options:LEV_CARAS.filter(([k])=>tipo==='ext'||!['filtro','boca'].includes(k)),rerender:true});levField(fg,'Forma',c,'forma',{options:[['r','Rectangular'],['c','Circular']],rerender:true});
    levField(fg,c.forma==='c'?'Diámetro (cm)':'Ancho (cm)',c,'ancho');if(c.forma!=='c')levField(fg,'Alto (cm)',c,'alto');levField(fg,'Ak (0–1; vacío = área bruta)',c,'ak');fc.append(fg);
    const lg=levEl('div',{className:'grid'});c.lect.forEach((v,li)=>{const o={v};const inp=levField(lg,(c.tipo==='4vias'?'FPM ':'FPM ')+(li+1),o,'v');inp.oninput=()=>{c.lect[li]=inp.value;levCompute();};});fc.append(lg);
    if(c.tipo==='4vias')fc.append(levEl('p',{},levEl('small',{textContent:'Difusor 4 vías: registre lecturas de todas las vías; se promedian todas (no se suman vías).'})));
    levBtn(fc,'+ lectura',()=>{c.lect.push('');levRender();},c.lect.length>=LEV_MAX.lect);levBtn(fc,'− lectura',()=>{c.lect.pop();levRender();},c.lect.length<=1);
    levBtn(fc,'Quitar cara',()=>{if(confirm('¿Quitar la cara '+(ci+1)+'?')){s.caras.splice(ci,1);levRender();}});
    {const o=levEl('p',{className:'lev-out'});o.setAttribute('data-face',si+'-'+ci);fc.append(o);}box.append(fc);});
   levBtn(box,'+ Agregar filtro / rejilla / boca',()=>{s.caras.push(levNewFace(tipo==='ext'?'filtro':'fija'));levRender();},s.caras.length>=LEV_MAX.caras);
   const dg=levEl('div',{className:'grid'});levField(dg,'Caudal por recorrido en ducto (CFM; desde 01 Caudal)',s,'ductoQ');box.append(dg);
   const eq=levEl('details',{});eq.append(levEl('summary',{textContent:'Equipo, transmisión y electricidad'}));const eg=levEl('div',{className:'grid'});
   levField(eg,'Marca',s,'marca',{text:true});levField(eg,'Modelo (placa)',s,'modelo',{text:true});levField(eg,'Serie',s,'serie',{text:true});
   levField(eg,'Transmisión',s,'transmision',{options:[['','Sin dato'],['directa','Directa'],['correa','Poleas y correas']]});levField(eg,'RPM motor',s,'rpmMotor');levField(eg,'RPM ventilador',s,'rpmVent');
   levField(eg,'Alimentación',s,'fases',{options:[['3','Trifásica'],['1','Monofásica']],rerender:true});eq.append(eg);
   const vg=levEl('div',{className:'grid'});const k=s.fases==='1'?1:3;const vl=k===3?['V12 (V)','V23 (V)','V31 (V)']:['V (V)'],al=k===3?['I1 (A)','I2 (A)','I3 (A)']:['I (A)'];
   for(let j=0;j<k;j++){const o={v:s.V[j]};const inp=levField(vg,vl[j],o,'v');inp.oninput=()=>{s.V[j]=inp.value;levCompute();};}
   for(let j=0;j<k;j++){const o={v:s.A[j]};const inp=levField(vg,al[j],o,'v');inp.oninput=()=>{s.A[j]=inp.value;levCompute();};}
   levField(vg,'Factor de potencia (0–1; opcional)',s,'fp');levField(vg,'Corriente de placa (A; opcional)',s,'aPlaca');eq.append(vg);
   eq.append(levEl('p',{},levEl('small',{textContent:k===3?'Tensiones entre líneas y corrientes de este equipo. No mezcle equipos.':'Tensión y corriente de este equipo.'})));
   box.append(eq);levField(box,'Notas del sistema',s,'notas',{area:true});
   levBtn(box,'Quitar sistema',()=>{if(confirm('¿Quitar este sistema y sus mediciones?')){lev.sistemas.splice(si,1);levRender();}});
   {const o=levEl('pre',{className:'lev-out'});o.setAttribute('data-sys',String(si));box.append(o);}card.append(box);});
  levBtn(card,tipo==='ext'?'+ Agregar sistema de extracción':'+ Agregar sistema de inyección',()=>{lev.sistemas.push(levNewSystem(tipo));levRender();},lev.sistemas.length>=LEV_MAX.sistemas);
  root.append(card);
 }
 const zc=levEl('details',{className:'lev-card',open:true});zc.append(levEl('summary',{textContent:'3. Temperaturas por zona'}));
 lev.zonas.forEach((z,zi)=>{const g=levEl('div',{className:'grid lev-zone'});levField(g,'Zona',z,'nombre',{text:true});levField(g,'Temperatura (°C)',z,'temp');levField(g,'HR (%; opcional)',z,'hr');levField(g,'Notas',z,'notas',{text:true});levBtn(g,'Quitar zona',()=>{lev.zonas.splice(zi,1);levRender();});zc.append(g);});
 levBtn(zc,'+ Agregar zona',()=>{lev.zonas.push({nombre:'',temp:'',hr:'',notas:''});levRender();},lev.zonas.length>=LEV_MAX.zonas);root.append(zc);
 const bc=levEl('details',{className:'lev-card',open:true});bc.append(levEl('summary',{textContent:'4. Balance automático'}),levEl('pre',{id:'levBalance',className:'lev-out'}));root.append(bc);
 const cc=levEl('details',{className:'lev-card',open:true});cc.append(levEl('summary',{textContent:'5. Conclusiones'}));levField(cc,'Hallazgos',lev,'hallazgos',{area:true});levField(cc,'Recomendaciones',lev,'recomendaciones',{area:true});root.append(cc);
 levCompute();
}
function levCompute(){
 const amb=[...$('levForm').querySelectorAll('[data-decimal]')].find(el=>THOUSANDS.test(el.value));
 $('levStatus').textContent=amb?'Revise: '+thousandsMsg(amb.value):'';
 lev.sistemas.forEach((s,si)=>{const r=levSystem(s);r.faces.forEach((c,ci)=>{const out=$('levForm').querySelector('[data-face="'+si+'-'+ci+'"]');if(out)out.textContent=c.q===null?c.err:f(c.q,0)+' CFM · '+f(c.fpm,0)+' FPM promedio'+(c.bruta?' · estimación con área bruta (sobrestima)':'');});});
 const rep=levReport(lev),parts=rep.split('\nBalance (');const bal=$('levBalance');if(bal)bal.textContent='Balance ('+(parts[1]||'').split('\n\n')[0];
 lev.sistemas.forEach((s,si)=>{const out=$('levForm').querySelector('[data-sys="'+si+'"]');if(out){const one=levReport({...lev,sistemas:[s],zonas:[],hallazgos:'',recomendaciones:''}).split('\n\nBalance')[0];out.textContent=one;}});
}
function levLoad(x){lev=JSON.parse(JSON.stringify(x));levRender();$('levAdd').textContent=surveyEditIndex!==null?'Actualizar levantamiento en el informe':'Agregar levantamiento al informe';}
$('levReset').onclick=()=>{if(!confirm('¿Borrar el levantamiento en pantalla? Lo ya agregado al informe no cambia.'))return;lev=levNew();surveyEditIndex=null;levRender();$('levAdd').textContent='Agregar levantamiento al informe';};
$('levAdd').onclick=()=>{
 if(!survey){$('levStatus').textContent='Abra o cree un levantamiento en Registro de campo antes de agregar.';return;}
 if(!levValid(lev)||[...$('levForm').querySelectorAll('[data-decimal]')].some(el=>THOUSANDS.test(el.value))){$('levStatus').textContent='Revise los valores: use números con punto o coma decimal, sin separador de miles.';return;}
 const editing=surveyEditIndex!==null&&survey.items[surveyEditIndex]?.module===100;
 const equipment=prompt('Identificación del levantamiento (ej. Cocina principal)',editing?survey.items[surveyEditIndex].equipment:'Levantamiento modular');if(!equipment||!equipment.trim())return;
 const item={module:100,equipment:equipment.trim(),notes:'',result:levReport(lev),inputs:JSON.parse(JSON.stringify(lev))};
 if(!surveyInputs(item)){$('levStatus').textContent='Datos incompatibles.';return;}
 if(editing){item.phase=survey.items[surveyEditIndex].phase||'Sin etapa';item.notes=survey.items[surveyEditIndex].notes;survey.items[surveyEditIndex]=item;surveyEditIndex=null;}else survey.items.push(item);
 surveyRender();$('levAdd').textContent='Agregar levantamiento al informe';$('levStatus').textContent='Levantamiento agregado al informe. Guarde el borrador para conservarlo.';$('surveyStatus').textContent='Levantamiento modular agregado. Guarde para conservarlo.';
};
levRender();
