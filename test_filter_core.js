const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),html=fs.readFileSync(process.argv[2]||'index.html','utf8');
const src=html.slice(html.indexOf('// M01 · Caudal rápido de rejillas'),html.indexOf('let grData=[grBlank()]'))+html.slice(html.indexOf('// M01 · Caudal por ranuras'),html.indexOf('let ftData=ftDraft()'));
vm.runInContext('const THOUSANDS=/^\\d{1,3}(?:\\.\\d{3})+$/;'+src+`
let k=0;const chk=(n,fn)=>{fn();k++;console.log('PASS '+n);};const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-7,a+' != '+b);
const d=ftDraft();d.common={slots:'4',width:'3.5',length:'103'};d.filters=Array.from({length:6},ftBlank);
chk('James 6 filters area no FPM',()=>{const t=ftTotals(d);near(t.a,8652);near(t.a/929.0304,9.312935292537253);assert.equal(t.areas,6);assert.equal(t.done,0);assert.ok(!t.complete);near(t.rs[0].area.cm2,1442);near(t.rs[0].area.one,360.5);});
chk('per-filter averages and totals',()=>{[500,550,600,650,700,750].forEach((v,i)=>{d.filters[i].mean=[String(v)]});const t=ftTotals(d);near(t.q,5820.584557835783);assert.ok(t.complete);});
chk('individual slot readings average equal areas',()=>{const g={...ftBlank(),method:'slot',n:'1',slots:[['500'],['550'],['600'],['550']]};const r=ftCalculate(g,d.common);near(r.avg,550);near(r.q,853.6857351492481);});
chk('four readings per slot and missing reading',()=>{const g={...ftBlank(),method:'slot',n:'4',slots:Array.from({length:4},()=>['500','550','600','550'])};near(ftCalculate(g,d.common).avg,550);g.slots[3][0]='';assert.equal(ftCalculate(g,d.common).q,null);assert.equal(ftCalculate(g,d.common).area.cm2,1442);});
chk('different filter geometry',()=>{const x=ftDraft();x.mode='different';x.filters=[{...ftBlank(),geom:{slots:'4',width:'3.5',length:'103'},mean:['500']},{...ftBlank(),geom:{slots:'2',width:'3',length:'100'},mean:['600']}];const t=ftTotals(x);near(t.a,2042);near(t.q,(1442*500+600*600)/929.0304);});
chk('incomplete/invalid fields',()=>{for(const slots of ['0','1.5','51',''])assert.equal(ftArea({...d.common,slots}),null);assert.equal(ftArea({...d.common,width:'0'}),null);assert.equal(ftCalculate({...ftBlank(),mean:['-30']},d.common).q,null);assert.equal(ftCalculate({...ftBlank(),mean:['0']},d.common).q,0);});
chk('schema round trip',()=>{assert.ok(ftValid(JSON.parse(JSON.stringify(d))));assert.ok(!ftValid({...d,filters:[]}));assert.ok(!ftValid({...d,mode:'other'}));});
console.log(k+' tests passed');`,vm.createContext({assert,console}));
