'use strict';
const externalUI={job:null,confirmed:false,pan:false,image:null,crop:null,view:null,revision:0,readyRevision:0,timer:null,drag:null};
function clearResults(label='Chưa có kết quả') {state.result=null;$('results').replaceChildren(element('div','empty-state',label));$('result-title').textContent='Kết quả tìm kiếm';}
function externalPhase(text) {$('external-state').textContent=text;}
function externalRequest(route,data) {return request('/api/external/'+route,{method:'POST',headers:{'Content-Type':'application/json','X-Application-Token':state.overview.csrf_token},body:JSON.stringify(data)});}
function sourceMode(mode) {
  if(state.busy)return;state.inputMode=mode;
  $('source-gallery').classList.toggle('selected',mode==='gallery');$('source-import').classList.toggle('selected',mode==='import');$('source-gallery').setAttribute('aria-pressed',String(mode==='gallery'));$('source-import').setAttribute('aria-pressed',String(mode==='import'));
  $('import-controls').hidden=mode!=='import';$('gallery-input-controls').hidden=mode!=='gallery';$('change-image').hidden=mode!=='gallery';
  clearResults();message('query-notice','');
  if(mode==='import'){ $('query-image').hidden=true;$('query-placeholder').hidden=false;$('query-placeholder').textContent=externalUI.confirmed?'Ảnh crop đã xác nhận':'Chọn ảnh để import';$('query-filename').textContent='Ảnh import tạm';if(externalUI.confirmed)paintExternalQuery();}
  else{$('query-placeholder').hidden=true;if(state.gallerySelection){paintQuery(state.gallerySelection);$('query-input').value=state.gallerySelection.filename;}}
  validate();
}
async function uploadImage(file) {
  if(!file||state.busy)return;
  if(!state.overview){message('query-notice','Ứng dụng chưa sẵn sàng. Chờ gallery tải xong.',true);return;}
  sourceMode('import');clearResults('Đang tải ảnh…');state.busy=true;validate();externalPhase('Đang tải ảnh…');
  try {
    if(file.size>state.overview.external_upload.max_bytes)throw new Error('Ảnh vượt giới hạn 10 MiB.');
    const previous=externalUI.job?.job_id;
    const response=await fetch('/api/external/upload',{method:'POST',headers:{'Content-Type':file.type||'application/octet-stream','X-Application-Token':state.overview.csrf_token,'X-File-Name':encodeURIComponent(file.name)},body:file});
    const data=await response.json();if(!response.ok)throw new Error(data.error?.message||'Upload thất bại.');
    if(previous)externalRequest('discard',{job_id:previous}).catch(()=>{});
    externalUI.job=data;externalUI.confirmed=false;externalUI.revision=0;externalUI.readyRevision=0;
    $('original-preview').hidden=false;
    externalUI.image=new Image();externalUI.image.src=data.source_url;await externalUI.image.decode();
    $('crop-dialog').showModal();resetCrop();externalPhase('Chọn vùng cắt và xác nhận ảnh.');
  }catch(error){externalUI.confirmed=false;externalPhase('Failed · '+error.message);message('query-notice',error.message,true);}
  finally{state.busy=false;validate();$('upload-input').value='';}
}
function resetCrop(){const image=externalUI.image;const size=Math.min(image.naturalWidth,image.naturalHeight);externalUI.crop={x:Math.floor((image.naturalWidth-size)/2),y:Math.floor((image.naturalHeight-size)/2),size};const canvas=$('crop-canvas');const scale=Math.min(canvas.width/image.naturalWidth,canvas.height/image.naturalHeight)*.85;externalUI.view={scale,x:(canvas.width-image.naturalWidth*scale)/2,y:(canvas.height-image.naturalHeight*scale)/2};externalUI.pan=false;$('crop-pan').setAttribute('aria-pressed','false');cropChanged();}
function drawCrop(){const canvas=$('crop-canvas'),ctx=canvas.getContext('2d'),{scale,x,y}=externalUI.view,crop=externalUI.crop;ctx.clearRect(0,0,canvas.width,canvas.height);ctx.fillStyle='#e6e8f1';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(externalUI.image,x,y,externalUI.image.naturalWidth*scale,externalUI.image.naturalHeight*scale);ctx.fillStyle='rgba(17,22,42,.5)';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.save();ctx.beginPath();ctx.rect(x+crop.x*scale,y+crop.y*scale,crop.size*scale,crop.size*scale);ctx.clip();ctx.drawImage(externalUI.image,x,y,externalUI.image.naturalWidth*scale,externalUI.image.naturalHeight*scale);ctx.restore();ctx.strokeStyle='#4c657a';ctx.lineWidth=3;ctx.strokeRect(x+crop.x*scale,y+crop.y*scale,crop.size*scale,crop.size*scale);for(const [a,b] of [[0,0],[1,0],[0,1],[1,1]]){ctx.fillStyle='white';ctx.fillRect(x+(crop.x+a*crop.size)*scale-6,y+(crop.y+b*crop.size)*scale-6,12,12);} }
function cropChanged(){if(state.result)clearResults('Vùng crop đã đổi. Cần xác nhận và trích xuất query mới.');const c=externalUI.crop;for(const k of ['x','y','size'])$('crop-'+k).value=c[k];$('crop-source-info').textContent='Ảnh gốc sau EXIF: '+externalUI.job.width+' × '+externalUI.job.height+' · tọa độ pixel gốc';drawCrop();externalUI.confirmed=false;externalUI.revision++;$('crop-confirm').disabled=true;$('crop-preview-status').textContent='Đang tạo preview pixel thực…';clearTimeout(externalUI.timer);const revision=externalUI.revision;externalUI.timer=setTimeout(()=>previewCrop(revision),120);}
async function previewCrop(revision){const key=externalUI.job.job_id;try{const data=await externalRequest('crop',{job_id:key,...externalUI.crop,revision});if(key!==externalUI.job.job_id||revision!==externalUI.revision)return;externalUI.preview=data;const image=$('crop-preview');image.onload=()=>{if(key===externalUI.job.job_id&&revision===externalUI.revision&&image.naturalWidth===256){externalUI.readyRevision=revision;$('crop-confirm').disabled=false;$('crop-preview-status').textContent='256 × 256 · PNG backend, sẵn sàng xác nhận';}};image.src=data.preview_url;message('crop-error','');}catch(error){if(key===externalUI.job.job_id&&revision===externalUI.revision)message('crop-error',error.message,true);}}
function zoom(factor){if(!externalUI.view)return;const canvas=$('crop-canvas'),v=externalUI.view;const next=Math.max(.01,Math.min(50,v.scale*factor)),ratio=next/v.scale;v.x=canvas.width/2-(canvas.width/2-v.x)*ratio;v.y=canvas.height/2-(canvas.height/2-v.y)*ratio;v.scale=next;drawCrop();}
function canvasPoint(event){const r=$('crop-canvas').getBoundingClientRect();return{x:(event.clientX-r.left)*$('crop-canvas').width/r.width,y:(event.clientY-r.top)*$('crop-canvas').height/r.height};}
$('crop-canvas').addEventListener('pointerdown',event=>{if(!externalUI.view)return;const point=canvasPoint(event),v=externalUI.view,c=externalUI.crop;let kind=externalUI.pan||event.altKey?'pan':'move';const corners=[[0,0],[1,0],[0,1],[1,1]];for(let i=0;i<4&&!externalUI.pan;i++){const [a,b]=corners[i];if(Math.hypot(point.x-(v.x+(c.x+a*c.size)*v.scale),point.y-(v.y+(c.y+b*c.size)*v.scale))<17)kind='corner'+i;}externalUI.drag={point,kind,crop:{...c},view:{...v}};$('crop-canvas').setPointerCapture(event.pointerId);});
$('crop-canvas').addEventListener('pointermove',event=>{const drag=externalUI.drag;if(!drag)return;const point=canvasPoint(event),dx=(point.x-drag.point.x)/drag.view.scale,dy=(point.y-drag.point.y)/drag.view.scale;const w=externalUI.job.width,h=externalUI.job.height;if(drag.kind==='pan'){externalUI.view.x=drag.view.x+point.x-drag.point.x;externalUI.view.y=drag.view.y+point.y-drag.point.y;drawCrop();return;}if(drag.kind==='move'){externalUI.crop={...drag.crop,x:Math.max(0,Math.min(w-drag.crop.size,Math.round(drag.crop.x+dx))),y:Math.max(0,Math.min(h-drag.crop.size,Math.round(drag.crop.y+dy)))};}else{const index=Number(drag.kind.slice(6)),left=index%2===0,top=index<2;const anchorX=drag.crop.x+(left?drag.crop.size:0),anchorY=drag.crop.y+(top?drag.crop.size:0);const proposed=drag.crop.size+((left?-dx:dx)+(top?-dy:dy))/2;const max=Math.min(left?anchorX:w-anchorX,top?anchorY:h-anchorY);const size=Math.max(1,Math.min(max,Math.round(proposed)));externalUI.crop={x:left?anchorX-size:anchorX,y:top?anchorY-size:anchorY,size};}cropChanged();});
for(const name of ['pointerup','pointercancel'])$('crop-canvas').addEventListener(name,()=>{externalUI.drag=null;});
for(const key of ['x','y','size'])$('crop-'+key).addEventListener('change',()=>{const c=Object.fromEntries(['x','y','size'].map(k=>[k,Number($('crop-'+k).value)]));if(Object.values(c).some(v=>!Number.isInteger(v))||c.size<1||c.x<0||c.y<0||c.x+c.size>externalUI.job.width||c.y+c.size>externalUI.job.height){message('crop-error','Crop phải nằm trong ảnh gốc và có cạnh nguyên dương.',true);return;}externalUI.crop=c;cropChanged();});
$('crop-zoom-in').addEventListener('click',()=>zoom(1.2));$('crop-zoom-out').addEventListener('click',()=>zoom(1/1.2));$('crop-pan').addEventListener('click',()=>{externalUI.pan=!externalUI.pan;$('crop-pan').setAttribute('aria-pressed',String(externalUI.pan));});$('crop-reset').addEventListener('click',resetCrop);
$('crop-other').addEventListener('click',()=>{$('crop-dialog').close();$('upload-input').click();});
function paintExternalQuery(features=[]){paintQuery({image_id:null,filename:externalUI.job.filename,source:'external',image_url:externalUI.preview.preview_url,features});}
$('crop-confirm').addEventListener('click',async()=>{if(externalUI.readyRevision!==externalUI.revision)return;try{await externalRequest('confirm',{job_id:externalUI.job.job_id,revision:externalUI.revision});externalUI.confirmed=true;$('crop-dialog').close();paintExternalQuery();externalPhase('Ảnh đã sẵn sàng tìm kiếm.');validate();}catch(error){message('crop-error',error.message,true);}});
externalUI.search=async()=>{
  if(!externalUI.confirmed){message('query-notice','Cần import và xác nhận ảnh trước khi tìm kiếm.',true);return;}
  state.busy=true;clearResults('Đang tìm kiếm…');validate();$('weights-fieldset').disabled=true;
  $('result-section').setAttribute('aria-busy','true');$('search-button').textContent='Đang tìm…';message('query-notice','');
  try{
    let job=await externalRequest('search',{job_id:externalUI.job.job_id,mode:state.mode,weights:currentWeights(),top_k:5});
    while(job.busy){externalPhase(job.status==='searching'?'Đang tìm kiếm…':'Đang xử lý ảnh…');await new Promise(r=>setTimeout(r,300));job=await request('/api/external/jobs/'+externalUI.job.job_id);}
    const features=kinds.filter(k=>job.features[k]).map(k=>({feature_name:k.toUpperCase(),status:job.features[k].status.startsWith('valid')?'valid':'missing'}));paintExternalQuery(features);
    if(job.status==='failed')throw new Error(job.error||'Không trích xuất được đặc trưng.');
    state.result=job.result;paintResults();externalPhase(job.status==='completed'?'Đã tìm kiếm xong.':'Ảnh thiếu đặc trưng.');
    if(job.result.status!=='ok')message('query-notice','Không thể tìm kiếm: '+job.result.missing_reason,true);
  }catch(error){clearResults();externalPhase('Không thể tìm kiếm ảnh.');message('query-notice',error.message,true);}
  finally{state.busy=false;setMode(state.mode);validate();$('result-section').setAttribute('aria-busy','false');$('search-button').textContent='Tìm kiếm';}
};
$('source-gallery').addEventListener('click',()=>sourceMode('gallery'));$('source-import').addEventListener('click',()=>sourceMode('import'));
$('upload-zone').addEventListener('click',()=>$('upload-input').click());$('upload-input').addEventListener('change',event=>uploadImage(event.target.files[0]));
for(const type of ['dragenter','dragover'])$('upload-zone').addEventListener(type,event=>{event.preventDefault();$('upload-zone').classList.add('dragover');});
for(const type of ['dragleave','drop'])$('upload-zone').addEventListener(type,event=>{event.preventDefault();$('upload-zone').classList.remove('dragover');if(type==='drop')uploadImage(event.dataTransfer.files[0]);});
$('edit-crop').addEventListener('click',()=>{if(externalUI.job){$('crop-dialog').showModal();drawCrop();}});
