async () => {
const E = s => (0,eval)(s);
const out = {};
out.history_is_fn = typeof window.history === 'function';
out.diag_rendered = document.querySelectorAll('#diagFields input').length;
out.importer_present = !!document.getElementById('importHistory');
out.m1_rect = E(`calc({shape:'r',w:'60',h:'40',d:'',n:4,v:['500','520','480','500','','','','','']})`);
out.m1_circ = E(`calc({shape:'c',w:'',h:'',d:'30',n:1,v:['800','','','','','','','','']})`);
out.m1_9pt  = E(`calc({shape:'r',w:'100',h:'50',d:'',n:9,v:['400','450','500','420','480','510','390','440','470']})`);
out.m1_neg  = E(`calc({shape:'r',w:'60',h:'40',d:'',n:4,v:['-500','520','480','500','','','','','']})`);
out.m1_points_c9 = E(`points({shape:'c',n:9})`).slice(0,3);
out.m1_points_c4 = E(`points({shape:'c',n:4})`).slice(0,1);
out.m6 = E(`pressure({shape:'c',q:'1000',d:'30',l:'10',rough:'0.15',rho:'1.2',n90:'2',k90:'0.75',n45:'0',k45:'0.35',kother:'0',filter:'0',grille:'0',other:'0'})`);
out.m6_rect = E(`pressure({shape:'r',q:'3000',w:'60',h:'40',l:'25',rough:'0.09',rho:'0.9',n90:'3',k90:'0.3',n45:'1',k45:'0.2',kother:'0.5',filter:'80',grille:'20',other:'0'})`);
out.m6_lam = E(`pressure({shape:'c',q:'1',d:'30',l:'10',rough:'0.15',rho:'1.2',n90:'0',k90:'0',n45:'0',k45:'0',kother:'0',filter:'0',grille:'0',other:'0'})`);
out.m7 = E(`affinity(1000,1200,2000,250,1.5)`);
out.m8 = E(`ach(10,8,3,1000,10)`);
out.m9 = E(`thermal({people:'50',ps:'75',pl:'55',light:'2000',equipment:'5000',factor:'50',kitchen:'3000',kl:'1000',wall:'100',uw:'2',dw:'8',roof:'200',ur:'1',dr:'15',solar:'1500',air:'1000',dt:'8',dh:'5',margin:'10'})`);
out.m10 = E(`energy({pa:'2',na:'1',ha:'12',fa:'100',pb:'1.5',nb:'1',hb:'12',fb:'100',days:'30',months:'12',rate:'800',investment:'1000000',cool:'24000'})`);
function runModule(i, vals) {
  E(`switchModule(${i})`);
  for (const [k, v] of Object.entries(vals)) {
    const el = document.getElementById('m_' + k);
    el.value = v; el.dispatchEvent(new Event('input'));
  }
  return document.getElementById('mresult').innerText.replace(/\n+/g,' | ');
}
out.ui_m2 = runModule(1, { q: '1000', shape: 'r', w: '30', h: '30' });
out.ui_m3_r = runModule(2, { q: '2000', v: '1000', ratio: '2' });
const sel=document.getElementById('m_shape'); sel.value='c'; sel.dispatchEvent(new Event('input')); sel.dispatchEvent(new Event('change'));
out.ui_m3_c = document.getElementById('mresult').innerText.replace(/\n+/g,' | ');
out.ui_m4 = runModule(3, { e: '1000', i: '900' });
out.ui_m4_eq = runModule(3, { e: '1000', i: '999.9' });
out.ui_m5 = runModule(4, { rpm: '1750', dm: '10', df: '20', target: '1000' });
out.ui_m6 = runModule(5, { shape:'c', q: '1000', d: '30', l: '10', n90:'2' });
out.ui_m7 = runModule(6, { n1:'1000', n2:'1200', q:'2000', p:'250', kw:'1.5' });
out.ui_m8 = runModule(7, { l:'10', w:'8', h:'3', q:'1000', target:'10' });
out.ui_m9_default = runModule(8, {});
out.ui_m10_inv0 = runModule(9, { investment: '0', cool: '24000' });
out.ui_m10_neg = runModule(9, { pb: '3', investment: '500000' });
out.val_m2_zero_dim = runModule(1, { q: '1000', shape:'r', w: '0', h: '30' });
out.val_m7_huge = runModule(6, { n1:'1', n2:'1e200', q:'2000', p:'250', kw:'1.5' });
// número con coma decimal en input type=number
const t=document.getElementById('m_q'); E('switchModule(1)'); const q=document.getElementById('m_q'); q.value='1000,5'; out.comma_value_accepted = JSON.stringify(q.value);
// Módulo 1
E(`data=Array.from({length:10},fresh);num=2;active=0;switchModule(0);render()`);
E(`Object.assign(data[0],{shape:'r',w:'60',h:'40',n:4,v:['500','520','480','500','','','','','']});Object.assign(data[1],{shape:'c',d:'30',n:1,v:['800','','','','','','','','']});refresh()`);
out.ui_total = document.getElementById('total').innerText.replace(/\n+/g,' | ');
out.ui_summary = document.getElementById('summary').innerText.replace(/\n+/g,' | ').replace(/\t/g,' ');
document.getElementById('destination').value = '7';
document.getElementById('transfer').click();
out.transfer_state7_q = E(`state[7].q`);
out.transfer_ui = document.getElementById('mresult').innerText.replace(/\n+/g,' | ');
// XSS
window.__pwned = false;
const evil = E(`({meta:{pdv:'X1',site:'',city:'',tech:'',date:'2026-12-15',phase:'Antes',notes:''},module:0,data:Array.from({length:10},fresh),num:1,state:{},q:null,result:''})`);
evil.data[0].w = '"><img src=x onerror="window.__pwned=true">';
out.xss_passes_validRecord = E('validRecord')(JSON.parse(JSON.stringify(evil)));
E('records').length=0; E('records').push(JSON.parse(JSON.stringify(evil))); E('typeof renderHistory==="function"?renderHistory:history')();
[...document.querySelectorAll('#history button')].find(b => b.textContent === 'Abrir').click();
await new Promise(r=>setTimeout(r,500));
out.xss_img_injected = !!document.querySelector('#editor img');
out.xss_executed = window.__pwned;
out.state_keys_after_open = E('Object.keys(state)');
E('switchModule(5)'); out.m6_after_open_rho = document.getElementById('m_rho').value;
return out;
}
