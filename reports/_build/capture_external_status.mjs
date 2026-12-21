import {writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
const base='http://127.0.0.1:8768', debug='http://127.0.0.1:9228';
const target=await(await fetch(debug+'/json/new?'+encodeURIComponent(base),{method:'PUT'})).json();
const socket=new WebSocket(target.webSocketDebuggerUrl);
await new Promise((ok,fail)=>{socket.addEventListener('open',ok,{once:true});socket.addEventListener('error',fail,{once:true});});
let sequence=0;const pending=new Map();
socket.addEventListener('message',event=>{const m=JSON.parse(event.data);if(m.id){const p=pending.get(m.id);if(p){pending.delete(m.id);clearTimeout(p.timer);m.error?p.fail(new Error(JSON.stringify(m.error))):p.ok(m.result);}}});
function send(method,params={}){return new Promise((ok,fail)=>{const id=++sequence;const timer=setTimeout(()=>fail(new Error('CDP timeout '+method)),20000);pending.set(id,{ok,fail,timer});socket.send(JSON.stringify({id,method,params}));});}
async function evaluate(expression){const r=await send('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw new Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
async function wait(expression){for(let i=0;i<900;i++){if(await evaluate(expression))return;await new Promise(r=>setTimeout(r,100));}throw new Error('DOM timed out: '+expression);}
async function click(selector){await evaluate(`document.querySelector(${JSON.stringify(selector)}).click()`);}
async function screenshot(name){await evaluate('window.scrollTo(0,0)');const r=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await writeFile(resolve('reports/assets',name),Buffer.from(r.data,'base64'));}
try{
 await send('Page.enable');await send('Runtime.enable');
 await send('Emulation.setDeviceMetricsOverride',{width:1600,height:1100,deviceScaleFactor:1,mobile:false});
 await send('Page.navigate',{url:base});await wait(`typeof state!=='undefined'&&state.result?.status==='ok'&&!state.busy`);
 await click('#source-import');await screenshot('web_import_ready.png');
 const doc=await send('DOM.getDocument');const node=await send('DOM.querySelector',{nodeId:doc.root.nodeId,selector:'#upload-input'});
 await send('DOM.setFileInputFiles',{nodeId:node.nodeId,files:[resolve('app/evidence/external_v1/fixtures/reencoded.png')]});
 await wait(`externalUI.readyRevision===externalUI.revision&&!$('crop-confirm').disabled`);
 await click('#crop-confirm');await wait(`externalUI.confirmed&&!$('crop-dialog').open`);
 await click('#search-button');await wait(`state.busy&&$('external-state').textContent.includes('Extracting')`);
 const observed=await evaluate(`({busy:state.busy,label:$('external-state').textContent,results:document.querySelectorAll('#results .result-card').length,job_id:externalUI.job.job_id})`);
 await screenshot('web_extracting_real.png');
 await wait(`!state.busy&&state.result?.status==='ok'`);
 const finished=await evaluate('JSON.parse(JSON.stringify(state.result))');
 await writeFile(resolve('reports/_build/captured_external_state.json'),JSON.stringify({observed,completed:true,result:finished},null,2));
 console.log(JSON.stringify({observed,completed:true,top1:finished.modes.fusion[0].image_id}));
 await evaluate(`externalRequest('discard',{job_id:externalUI.job.job_id})`);
}finally{await fetch(debug+'/json/close/'+target.id);socket.close();}
