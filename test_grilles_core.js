const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(process.argv[2]||'index.html','utf8');
const core=html.slice(html.indexOf('// M01 · Caudal rápido de rejillas'),html.indexOf('let grData=[grBlank()]'));
const ctx=vm.createContext({assert,console});
vm.runInContext('const THOUSANDS=/^\\d{1,3}(?:\\.\\d{3})+$/;'+core+`
let passed=0;
function check(name,fn){fn();passed++;console.log('PASS '+name);}
function near(a,b){assert.ok(Math.abs(a-b)<1e-7,a+' != '+b);}
const row=(w,h,v)=>({...grBlank(),w:String(w),h:String(h),v:[String(v)]});
const x=[row(30,30,530),row(20,35,600),row(30,30,630),row(30,30,930),row(20,35,650)];
check('James five grilles individually',()=>{const t=grTotals(x);assert.ok(t.complete&&t.estimated);[513.4385268770537,452.08423750180833,610.3137206274413,900.9393018786037,489.7579239602924].forEach((q,i)=>near(t.rs[i].q,q));near(t.q,2966.5337108451995);});
check('four readings averaged',()=>{const g={...row(30,30,530),n:4,v:['400','500','600','620']};near(grCalculate(g).avg,530);near(grCalculate(g).q,grCalculate(x[0]).q);});
check('zero velocity is valid',()=>{assert.equal(grCalculate(row(30,30,0)).q,0);});
check('missing and invalid data',()=>{for(const g of [grBlank(),row(0,30,530),row(30,30,-1),row(30,30,'1.530'),row(30,30,'NaN'),row(30,30,'')])assert.equal(grCalculate(g).ok,false);});
check('partial totals not complete',()=>{const r=grTotals([x[0],grBlank()]);assert.ok(!r.complete);near(r.q,grCalculate(x[0]).q);});
check('documented factor',()=>{const g={...x[0],basis:'factor',ak:'0.7'};near(grCalculate(g).q,grCalculate(x[0]).q*.7);assert.equal(grCalculate(g).estimated,false);for(const ak of ['0','1.1','','-0.7'])assert.equal(grCalculate({...g,ak}).ok,false);});
check('documented effective area',()=>{const g={...x[0],basis:'effective',ae:'630'};near(grCalculate(g).q,grCalculate(x[0]).q*.7);assert.equal(grCalculate({...g,ae:'901'}).ok,false);});
check('draft shape',()=>{assert.ok(grValid(x));assert.ok(!grValid([]));assert.ok(!grValid([{...x[0],n:4}]));assert.ok(!grValid(Array.from({length:51},()=>x[0])));});
console.log(passed+' tests passed');`,ctx);
