const LEV_MAX={sistemas:20,caras:40,lect:50,zonas:30,text:2000};
const LEV_CARAS=[['filtro','Filtro de campana'],['boca','Boca / collar de campana'],['fija','Rejilla fija'],['regulable','Rejilla regulable'],['4vias','Difusor 4 vías'],['salida','Salida / descarga']];
// ---------- validation (storage) ----------
const levStr=x=>typeof x==='string'&&x.length<=LEV_MAX.text;
const levNum=x=>surveyNumeric(x);
function levValid(x){
 const o=surveyObj,keys=(y,ks)=>o(y)&&Object.keys(y).every(k=>ks.includes(k));
 if(!keys(x,['v','sistemas','zonas','hallazgos','recomendaciones'])||x.v!==1||!levStr(x.hallazgos)||!levStr(x.recomendaciones))return false;
 if(!Array.isArray(x.sistemas)||x.sistemas.length>LEV_MAX.sistemas||!Array.isArray(x.zonas)||x.zonas.length>LEV_MAX.zonas)return false;
 const face=c=>keys(c,['tipo','forma','ancho','alto','ak','lect'])&&LEV_CARAS.some(([t])=>t===c.tipo)&&['r','c'].includes(c.forma)&&['ancho','alto','ak'].every(k=>levNum(c[k]))&&Array.isArray(c.lect)&&c.lect.length<=LEV_MAX.lect&&c.lect.every(levNum);
 const sys=s=>keys(s,['tipo','nombre','fuente','ductoQ','caras','marca','modelo','serie','transmision','rpmMotor','rpmVent','fases','V','A','fp','aPlaca','notas'])&&['ext','inj'].includes(s.tipo)&&['terminales','boca','ducto'].includes(s.fuente)&&!(s.tipo==='inj'&&(s.fuente==='boca'||s.caras.some(c=>['filtro','boca'].includes(c.tipo))))&&['','directa','correa'].includes(s.transmision)&&['1','3'].includes(s.fases)&&['nombre','marca','modelo','serie','notas'].every(k=>levStr(s[k]))&&['ductoQ','rpmMotor','rpmVent','fp','aPlaca'].every(k=>levNum(s[k]))&&Array.isArray(s.caras)&&s.caras.length<=LEV_MAX.caras&&s.caras.every(face)&&['V','A'].every(k=>Array.isArray(s[k])&&s[k].length===3&&s[k].every(levNum));
 const zone=z=>keys(z,['nombre','temp','hr','notas'])&&['nombre','notas'].every(k=>levStr(z[k]))&&['temp','hr'].every(k=>levNum(z[k]));
 return x.sistemas.every(sys)&&x.zonas.every(zone)&&(x.sistemas.length+x.zonas.length>0);
}
