'use strict';
const $ = id => document.getElementById(id);
const kinds = ['a', 'b', 'c1', 'c2'];
const modeInfo = {a:['A','Euclid'], b:['B','Euclid'], c1:['C1','Chi-square'], c2:['C2','Euclid'], fusion:['Fusion','Distance D']};
const state = {overview:null, mode:'fusion', selected:null, result:null, busy:false, inputMode:'gallery',galleryOffset:0, galleryTotal:0, gallerySerial:0};
function element(tag, className, text) { const el=document.createElement(tag); if(className) el.className=className; if(text!==undefined) el.textContent=text; return el; }
function message(id, text, error=false) { const el=$(id); el.textContent=text||''; el.hidden=!text; if(id==='query-notice') el.className='notice '+(error?'error':'info'); }
function format(value, digits=6) { return value===null||value===undefined?'—':Number(value).toFixed(digits); }
function imageFor(item, className='') { const image=element('img',className); image.src=item.image_url; image.alt=item.filename; image.addEventListener('error',()=>{const failed=element('div','image-failed','Không đọc được ảnh nguồn. Kiểm tra catalog và file ảnh.'); failed.dataset.imageError=item.image_id; image.replaceWith(failed);}); return image; }
async function request(path, options={}) { const response=await fetch(path, {cache:'no-store',...options}); let data; try { data=await response.json(); } catch {throw new Error('Server không trả về JSON hợp lệ.');} if(!response.ok) throw new Error(data.error?.message||'Không thực hiện được yêu cầu.'); return data; }
function currentWeights() { return Object.fromEntries(kinds.map(k=>[k,Number($('weight-'+k).value)])); }
function validate() {
  const weights=currentWeights(); const values=Object.values(weights); const sum=values.reduce((a,b)=>a+b,0);
  const valid=kinds.every(k=>$('weight-'+k).value.trim()!=='') && values.every(v=>Number.isFinite(v)&&v>=0) && Math.abs(sum-1)<=1e-12;
  $('weight-total').textContent='Tổng trọng số: '+(Number.isFinite(sum)?sum.toLocaleString('vi-VN',{maximumFractionDigits:12}):'không hợp lệ');
  message('weight-error',valid?'':'Trọng số phải là số không âm, tổng bằng 1.');
  $('search-button').disabled=state.busy||!valid||!state.overview||(state.inputMode==='import'&&!externalUI.confirmed);
  return valid;
}
function paintQuery(item) {
  if(item.image_id)state.gallerySelection=item;
  state.selected=item; const image=$('query-image'); image.src=item.image_url; image.alt=item.filename; image.hidden=false; $('query-placeholder').hidden=true;
  $('query-filename').textContent=item.filename;
}
async function choose(item, run=true) { if(state.inputMode==='import')sourceMode('gallery');paintQuery(item); $('query-input').value=item.filename; if($('gallery-dialog').open) $('gallery-dialog').close(); if(run) await search(); }
function setMode(mode) {
  state.mode=mode;
  for(const tab of document.querySelectorAll('[data-mode]')) { const selected=tab.dataset.mode===mode; tab.classList.toggle('selected',selected); tab.setAttribute('aria-selected',String(selected)); tab.tabIndex=selected?0:-1; }
  $('fusion-weights').hidden=mode!=='fusion';
  $('weights-fieldset').disabled=state.busy||mode!=='fusion';
  $('result-section').setAttribute('aria-labelledby','mode-'+mode);
  if(state.result) paintResults();
}
function resultCard(row) {
  const card=element('article','result-card'); card.dataset.imageId=row.image_id; card.dataset.score=String(row.score); card.setAttribute('aria-label','Hạng '+row.rank+', '+row.filename+', khoảng cách '+row.score);
  const photo=element('div','card-photo'); photo.append(imageFor(row),element('span','rank','#'+row.rank));
  const copy=element('div','card-copy'); const name=element('strong','',row.filename); name.title=row.filename;
  const score=element('span','score',format(row.score)); score.title=String(row.score);
  const scoreLine=element('div','score-line');scoreLine.append(element('span','score-label',row.mode==='fusion'?'Distance D':'Distance'),score);copy.append(name,scoreLine);
  card.append(photo,copy); return card;
}
function paintResults() {
  const result=state.result; const root=$('results'); root.replaceChildren();
  $('result-title').textContent=state.mode==='compare'?'Kết quả · So sánh':('Kết quả · '+modeInfo[state.mode][0]);
  if(result.status!=='ok') { root.append(element('div','empty-state','Ảnh truy vấn chưa đủ đặc trưng để tìm kiếm.')); return; }
  const modes=state.mode==='compare'?['a','b','c1','c2','fusion']:[state.mode];
  for(const mode of modes) { const group=element('section','result-group'); group.dataset.resultMode=mode;
    if(state.mode==='compare') { const heading=element('div','group-heading'); heading.append(element('h3','',modeInfo[mode][0]),element('span','',modeInfo[mode][1])); group.append(heading); }
    const grid=element('div','result-grid'); for(const row of result.modes[mode]) grid.append(resultCard(row)); group.append(grid); root.append(group);
  }
}
async function search() {
  if(!validate()||state.busy) return;
  if(state.inputMode==='import')return externalUI.search();
  clearResults('Đang tìm kiếm…');
  state.busy=true; validate(); $('result-section').setAttribute('aria-busy','true'); $('search-button').textContent='Đang tìm…'; message('global-error','');message('query-notice','');
  try {
    const result=await request('/api/search',{method:'POST',headers:{'Content-Type':'application/json','X-Application-Token':state.overview.csrf_token},body:JSON.stringify({image:$('query-input').value.trim(),mode:state.mode,weights:currentWeights(),top_k:5})});
    state.result=result; paintQuery(result.query); paintResults();
    if(result.status!=='ok') message('query-notice','Không thể tìm kiếm: '+result.missing_reason,true);
  } catch(error) { clearResults();message('query-notice',error.message,true); }
  finally {state.busy=false;validate();$('result-section').setAttribute('aria-busy','false');$('search-button').textContent='Tìm kiếm';}
}
async function galleryPage(reset=false) {
  const serial=++state.gallerySerial;
  if(reset) {state.galleryOffset=0;$('gallery-grid').replaceChildren();} message('gallery-error','');$('gallery-more').disabled=true;
  try { const args=new URLSearchParams({q:$('gallery-filter').value.trim(),source:$('gallery-source').value,offset:state.galleryOffset,limit:24});
    const result=await request('/api/gallery?'+args); if(serial!==state.gallerySerial) return;
    state.galleryTotal=result.total;state.galleryOffset+=result.items.length;
    for(const item of result.items) { const card=element('button','gallery-card');card.dataset.imageId=item.image_id;card.title=item.filename;card.append(imageFor(item),element('strong','',item.filename));card.addEventListener('click',()=>choose(item));$('gallery-grid').append(card); }
    if(result.total===0) $('gallery-grid').append(element('p','','Không có ảnh khớp bộ lọc.'));$('gallery-more').hidden=state.galleryOffset>=result.total;
  } catch(error) {message('gallery-error',error.message,true);} finally {if(serial===state.gallerySerial) $('gallery-more').disabled=false;}
}
function openGallery() { $('gallery-dialog').showModal(); galleryPage(true); }
function debounce(fn,delay=200) {let handle;return (...args)=>{clearTimeout(handle);handle=setTimeout(()=>fn(...args),delay);};}
const modeTabs=Array.from(document.querySelectorAll('[data-mode]'));
for(const button of modeTabs) {
  button.addEventListener('click',()=>setMode(button.dataset.mode));
  button.addEventListener('keydown',event=>{
    if(!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;
    event.preventDefault();
    const index=modeTabs.indexOf(button);
    const next=event.key==='Home'?0:event.key==='End'?modeTabs.length-1:(index+(event.key==='ArrowRight'?1:-1)+modeTabs.length)%modeTabs.length;
    setMode(modeTabs[next].dataset.mode);modeTabs[next].focus();
  });
}
for(const input of document.querySelectorAll('[data-weight]')) input.addEventListener('input',()=>{validate();if(state.result?.status==='ok') message('query-notice','Nhấn Tìm kiếm để áp dụng trọng số mới.');});
$('reset-weights').addEventListener('click',()=>{for(const k of kinds) $('weight-'+k).value='.25';validate();if(state.result) message('query-notice','Đã đặt lại trọng số 0,25 mỗi bộ. Nhấn Tìm kiếm để áp dụng.');});
$('search-button').addEventListener('click',search);$('query-input').addEventListener('keydown',event=>{if(event.key==='Enter'){event.preventDefault();search();}});
$('query-input').addEventListener('input',debounce(async()=>{try{const result=await request('/api/gallery?'+new URLSearchParams({q:$('query-input').value.trim(),limit:20}));$('query-suggestions').replaceChildren(...result.items.map(item=>{const option=element('option');option.value=item.filename;return option;}));}catch(error){message('global-error',error.message,true);}}));
$('change-image').addEventListener('click',openGallery);
for(const close of document.querySelectorAll('.close-dialog')) close.addEventListener('click',()=>close.closest('dialog').close());
for(const dialog of document.querySelectorAll('dialog')) dialog.addEventListener('click',event=>{if(event.target===dialog){const r=dialog.getBoundingClientRect();if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)dialog.close();}});
$('gallery-filter').addEventListener('input',debounce(()=>galleryPage(true)));$('gallery-source').addEventListener('change',()=>galleryPage(true));$('gallery-more').addEventListener('click',()=>galleryPage(false));
$('query-image').addEventListener('error',()=>{message('query-notice','Không đọc được ảnh query. Ảnh có thể thiếu hoặc không còn khớp hash catalog.',true);});
async function init() {
  validate();
  try { state.overview=await request('/api/overview');
    const data=await request('/api/images/cfd_final_00001');await choose(data,false);
  }catch(error){message('global-error',error.message,true);$('query-placeholder').textContent='Không đọc được gallery';}finally{validate();}
}
init();
