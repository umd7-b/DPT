// Chromium CDP QA using Node 24 built-ins only. No package install or mocked results.
import assert from 'node:assert/strict';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
const base='http://127.0.0.1:8765';
const debug='http://127.0.0.1:9224';
const evidence=resolve('app/evidence/minimal_v1');
await mkdir(resolve(evidence,'screenshots'),{recursive:true});
const target=await (await fetch(debug+'/json/new?'+encodeURIComponent(base),{method:'PUT'})).json();
const socket=new WebSocket(target.webSocketDebuggerUrl);
await new Promise((ok,fail)=>{socket.addEventListener('open',ok,{once:true});socket.addEventListener('error',fail,{once:true});});
let sequence=0;const pending=new Map();const errors=[];const requests=[];
socket.addEventListener('message',event=>{
  const message=JSON.parse(event.data);
  if(message.id){const waiter=pending.get(message.id);if(waiter){pending.delete(message.id);clearTimeout(waiter.timeout);message.error?waiter.fail(new Error(JSON.stringify(message.error))):waiter.ok(message.result);}}
  if(message.method==='Runtime.exceptionThrown')errors.push(message.params.exceptionDetails);
  if(message.method==='Network.requestWillBeSent' && message.params.request.url===base+'/api/search')requests.push(message.params.request.postData);
});
function send(method,params={}){return new Promise((ok,fail)=>{const id=++sequence;const timeout=setTimeout(()=>{pending.delete(id);fail(new Error('CDP timeout '+method));},20000);pending.set(id,{ok,fail,timeout});socket.send(JSON.stringify({id,method,params}));});}
async function evaluate(expression){const result=await send('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(result.exceptionDetails)throw new Error(JSON.stringify(result.exceptionDetails));return result.result.value;}
async function wait(expression,timeout=15000){const end=Date.now()+timeout;while(Date.now()<end){if(await evaluate(expression))return;await new Promise(r=>setTimeout(r,100));}throw new Error('DOM condition timed out: '+expression);}
async function click(selector){await evaluate(`document.querySelector(${JSON.stringify(selector)}).click()`);}
async function input(selector,value){await evaluate(`(()=>{const x=document.querySelector(${JSON.stringify(selector)});x.value=${JSON.stringify(value)};x.dispatchEvent(new Event('input',{bubbles:true}));})()`);}
async function imagesReady(){await wait(`Array.from(document.querySelectorAll('#query-image,#results img')).every(i=>i.complete&&i.naturalWidth===256)`);}
async function screenshot(name,full=false){await imagesReady();await evaluate('window.scrollTo(0,0)');const options={format:'png',captureBeyondViewport:full};if(full){const {cssContentSize}=await send('Page.getLayoutMetrics');options.clip={x:0,y:0,width:Math.ceil(cssContentSize.width),height:Math.ceil(cssContentSize.height),scale:1};}const data=await send('Page.captureScreenshot',options);await writeFile(resolve(evidence,'screenshots',name),Buffer.from(data.data,'base64'));}
function withoutUrl(row){const {image_url,...rest}=row;return rest;}

const checks=[];
try {
  await send('Page.enable');await send('Runtime.enable');await send('Network.enable');
  await send('Emulation.setDeviceMetricsOverride',{width:1440,height:900,deviceScaleFactor:1,mobile:false});
  await send('Page.navigate',{url:base});
  await wait("typeof state!=='undefined' && state.overview && state.selected && !state.busy");
  assert.equal(await evaluate("state.result"),null);
  assert.equal(await evaluate("document.querySelector('#results').textContent"),'Chưa có kết quả');
  assert.equal(await evaluate("document.querySelectorAll('.sidebar,.stats,.intro,#detail-dialog,#method-dialog,#distance-panel').length"),0);
  await screenshot('empty.png');
  checks.push('Initial empty state and removal of dashboard/metadata UI');
  const top=await evaluate("document.querySelector('#result-section').getBoundingClientRect().top");
  await click('#search-button');
  await wait("state.result?.status==='ok' && !state.busy");
  const baseline=JSON.parse(await readFile('database/four_feature_v1/queries/cfd_final_00001.json','utf8'));
  const initial=await evaluate('JSON.parse(JSON.stringify(state.result))');
  for(const mode of ['a','b','c1','c2','fusion'])assert.deepEqual(initial.modes[mode].map(withoutUrl),baseline.modes[mode]);
  assert.equal(await evaluate("document.querySelector('#result-section').getBoundingClientRect().top"),top);
  await screenshot('desktop_fusion.png');
  checks.push('Real API rankings and distances match frozen baseline; result position stays stable');
  for(const mode of ['a','b','c1','c2','fusion','compare']){
    await click('[data-mode="'+mode+'"]');
    assert.equal(await evaluate("document.querySelector('#fusion-weights').hidden"),mode!=='fusion');
    assert.equal(await evaluate("document.querySelector('#result-section').getBoundingClientRect().top"),top);
    const modes=mode==='compare'?['a','b','c1','c2','fusion']:[mode];
    for(const kind of modes) {
      assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('[data-result-mode="+kind+"] .result-card')).map(c=>({id:c.dataset.imageId,score:Number(c.dataset.score),text:c.querySelector('.score').textContent}))"),baseline.modes[kind].map(r=>({id:r.image_id,score:r.score,text:Number(r.score).toFixed(6)})));
    }
  }
  await screenshot('compare.png',true);
  checks.push('Six modes, Fusion-only weights, Top-5 in each comparison group, visible distances');
  await click('[data-mode="fusion"]');
  await evaluate("document.querySelector('[data-mode=fusion]').focus()");
  await send('Input.dispatchKeyEvent',{type:'keyDown',key:'ArrowRight',code:'ArrowRight'});
  assert.equal(await evaluate('state.mode'),'compare');
  checks.push('Mode tabs support keyboard arrow navigation');
  await click('[data-mode="fusion"]');
  for(const [kind,value] of Object.entries({a:.1,b:.2,c1:.3,c2:.4}))await input('#weight-'+kind,String(value));
  await click('#search-button');await wait("!state.busy && state.result?.weights.a===0.1");
  assert.deepEqual(JSON.parse(requests.at(-1)).weights,{a:.1,b:.2,c1:.3,c2:.4});
  await input('#weight-a','.9');
  assert.equal(await evaluate("document.querySelector('#search-button').disabled"),true);
  await click('[data-mode="a"]');
  assert.equal(await evaluate("document.querySelector('#weight-error').checkVisibility()"),true);
  await click('[data-mode="fusion"]');await click('#reset-weights');
  assert.deepEqual(await evaluate('currentWeights()'),{a:.25,b:.25,c1:.25,c2:.25});
  checks.push('Exact custom weights forwarded, invalid sums blocked visibly, reset to 0.25');
  await input('#query-input','hf_merged_00209.png');await click('#search-button');
  await wait("!state.busy && state.result?.status==='fusion_unavailable'");
  assert.equal(await evaluate("document.querySelectorAll('.result-card').length"),0);
  await input('#query-input','unknown.png');await click('#search-button');
  await wait("!state.busy && state.result===null");
  assert.equal(await evaluate("document.querySelector('#query-notice').hidden"),false);
  checks.push('Missing features and unknown files clear old results and report errors');
  await click('#change-image');await input('#gallery-filter','hf_merged_00001');
  await wait("document.querySelectorAll('#gallery-grid .gallery-card').length===1");
  await click('#gallery-grid .gallery-card');
  await wait("!state.busy && state.result?.query.image_id==='hf_merged_00001'");
  checks.push('Gallery filter, selection, query preview and search');
  await evaluate("(async()=>{const blob=await (await fetch('/media/cfd_final_00001')).blob();await uploadImage(new File([blob],'portrait-import.png',{type:'image/png'}));})()");
  await wait("externalUI.readyRevision===externalUI.revision && !document.querySelector('#crop-confirm').disabled");
  await screenshot('crop.png');
  await click('#crop-confirm');
  await wait("externalUI.confirmed && !document.querySelector('#crop-dialog').open");
  assert.equal(await evaluate("document.querySelector('#query-filename').textContent"),'portrait-import.png');
  assert.equal(await evaluate("document.querySelector('#query-image').getAttribute('src')"),await evaluate("externalUI.preview.preview_url"));
  assert.equal(await evaluate("document.querySelector('#query-image').hidden"),false);
  await screenshot('import.png');
  checks.push('Real upload, backend crop preview and confirmation update query image and filename');
  if(process.argv.includes('--external-search')){
    await click('#search-button');
    await wait("!state.busy",180000);
    assert.equal(await evaluate("state.result?.status"),'ok',await evaluate("document.querySelector('#query-notice').textContent"));
    assert.equal(await evaluate("document.querySelector('#result-section').getAttribute('aria-busy')"),'false');
    assert.equal(await evaluate("document.querySelectorAll('#results .result-card').length"),5);
    await screenshot('import_results.png');
    checks.push('Real imported-image extraction and search return Top-5 and restore ready controls');
  }
  // Return to gallery for responsive result checks.
  await click('#source-gallery');await click('#search-button');await wait("!state.busy && state.result?.status==='ok'");
  for(const width of [390,768]){
    await send('Emulation.setDeviceMetricsOverride',{width,height:844,deviceScaleFactor:1,mobile:width===390});
    assert.equal(await evaluate('document.documentElement.scrollWidth<=window.innerWidth'),true);
    await screenshot('viewport-'+width+'.png',true);
  }
  checks.push('390px and 768px layouts have no horizontal page overflow');
  assert.deepEqual(errors,[]);
  await writeFile(resolve(evidence,'verification.json'),JSON.stringify({status:'PASS',checks,console_exceptions:errors},null,2));
  console.log(JSON.stringify({status:'PASS',checks:checks.length,screenshots:process.argv.includes('--external-search')?8:7}));
} finally {
  await evaluate("externalUI.job ? externalRequest('discard',{job_id:externalUI.job.job_id}) : null").catch(()=>{});
  socket.close();await fetch(debug+'/json/close/'+target.id);
}
