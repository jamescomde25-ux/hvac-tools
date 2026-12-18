// H-04: verifica que el script completo se ejecuta en jsdom (diagnóstico e importador presentes). Uso: node jsdom_check.js index.html (requiere npm i jsdom)
const {JSDOM}=require('jsdom');const fs=require('fs');
const dom=new JSDOM(fs.readFileSync(process.argv[2],'utf8'),{runScripts:'dangerously',url:'https://localhost/'});
const w=dom.window;let errs=[];w.addEventListener('error',e=>errs.push(e.message));
setTimeout(()=>{console.log(JSON.stringify({errors:errs,diagInputs:w.document.querySelectorAll('#diagFields input').length,importer:!!w.document.getElementById('importHistory'),historyApi:typeof w.history.pushState}));},200);
