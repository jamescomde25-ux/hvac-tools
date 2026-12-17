/* F1: pure calculations. No DOM or storage side effects. */
export function number(value) {
  if (typeof value === 'string') {
    const s=value.trim();
    if (!/^[+-]?\d+(?:[.,]\d+)?$/.test(s)) return null;
    value=Number(s.replace(',','.'));
  }
  return typeof value==='number' && Number.isFinite(value) ? value : null;
}
const positive=v=>{const n=number(v);return n!==null&&n>0?n:null;};
export function mean(values) {
  if (!Array.isArray(values)||!values.length) return null;
  const ns=values.map(number);
  return ns.some(n=>n===null||n<0)?null:ns.reduce((a,b)=>a+b,0)/ns.length;
}
export function areaFt2(shape,widthCm,heightCm) {
  const w=positive(widthCm),h=positive(heightCm);
  if(w===null)return null;
  if(shape==='c')return Math.PI*w*w/4/929.0304;
  return shape==='r'&&h!==null?w*h/929.0304:null;
}
// Ak is a dimensionless effective-area factor, not a catalog area in ft².
export function flow({area,ak,readings}) {
  const a=positive(area),k=positive(ak),v=mean(readings);
  return a===null||k===null||k>1||v===null?null:a*k*v;
}
// Each entry is a distinct measured face, never a duplicate traverse.
export function sumFaces(faces) {
  if(!Array.isArray(faces)||!faces.length)return null;
  const q=faces.map(flow);
  return q.some(v=>v===null)?null:q.reduce((a,b)=>a+b,0);
}
export function balance(extraction,injection) {
  const total=systems=>{
    if(!Array.isArray(systems)||!systems.length)return null;
    const ids=new Set();let q=0;
    for(const s of systems){
      if(!s||typeof s.id!=='string'||!s.id.trim()||ids.has(s.id))return null;
      ids.add(s.id);
      if(!['terminales','boca','ducto','equipo'].includes(s.fuenteCaudal))return null;
      const v=number(s.caudales?.[s.fuenteCaudal]);
      if(v===null||v<0)return null;
      q+=v;
    }
    return q;
  };
  const ext=total(extraction),inj=total(injection);
  return {ext,inj,net:ext===null||inj===null?null:inj-ext,replacementPct:ext>0&&inj!==null?100*inj/ext:null};
}
export function unbalance(values) {
  if(!Array.isArray(values)||values.length!==3)return null;
  const avg=mean(values);
  if(avg===null||avg===0)return null;
  return 100*Math.max(...values.map(v=>Math.abs(number(v)-avg)))/avg;
}
export function electrical({phase,volts,amps,pf}) {
  const count=phase===1?1:phase===3?3:0;
  if(!count||volts?.length!==count||amps?.length!==count)return null;
  const v=mean(volts),a=mean(amps),p=positive(pf);
  if(v===null||a===null)return null;
  return {voltageMean:v,currentMean:a,voltageUnbalance:count===3?unbalance(volts):null,currentUnbalance:count===3?unbalance(amps):null,estimatedInputW:p!==null&&p<=1?(count===3?Math.sqrt(3):1)*v*a*p:null};
}
