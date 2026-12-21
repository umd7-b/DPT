"""Extract an authenticated official MSI without installing or running actions.

Uses read-only MSI tables solely to rebuild the original relative file layout.
All writes remain under this script's directory in reports/_build/renderer.
"""
from pathlib import Path
import _msi, subprocess, hashlib, shutil, json

BASE=Path(__file__).resolve().parent
MSI=BASE/'LibreOffice_26.8.3_Win_x86-64.msi'
EXPECTED_SIZE=376311808
EXPECTED_SHA='0e6918c273eabbdbbd800ee0dacbbf130a14c13c2e4cec861b06dd59e015bf94'
SEVEN=Path('C:/Program Files/7-Zip/7z.exe')
RAW=BASE/'raw'
PAYLOAD=BASE/'cab_payload'
DEST=BASE/'portable'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
assert MSI.stat().st_size==EXPECTED_SIZE, 'MSI incomplete or unexpected size'
assert sha(MSI)==EXPECTED_SHA, 'MSI digest mismatch'
db=_msi.OpenDatabase(str(MSI),_msi.MSIDBOPEN_READONLY)
def query(sql,n):
 view=db.OpenView(sql);view.Execute(None);out=[]
 while True:
  rec=view.Fetch()
  if rec is None:break
  out.append([rec.GetString(i) for i in range(1,n+1)])
 view.Close();return out
directories={k:(p,d) for k,p,d in query('SELECT `Directory`,`Directory_Parent`,`DefaultDir` FROM `Directory`',3)}
components={k:d for k,d in query('SELECT `Component`,`Directory_` FROM `Component`',2)}
files=query('SELECT `File`,`Component_`,`FileName` FROM `File`',3)
(BASE/'msi_layout.json').write_text(json.dumps(dict(directories=directories,components=components,files=files),indent=2),encoding='utf-8')
RAW.mkdir(exist_ok=True)
with (BASE/'7z_msi_extract.log').open('w',encoding='utf-8') as log:
 subprocess.run([str(SEVEN),'x','-y','-bsp0','-bso0','-o'+str(RAW),str(MSI)],stdout=log,stderr=subprocess.STDOUT,check=True)
cabs=list(RAW.rglob('*.cab'))
if cabs:
 PAYLOAD.mkdir(exist_ok=True)
 with (BASE/'7z_cab_extract.log').open('w',encoding='utf-8') as log:
  for cab in cabs:
   subprocess.run([str(SEVEN),'x','-y','-bsp0','-bso0','-o'+str(PAYLOAD),str(cab)],stdout=log,stderr=subprocess.STDOUT,check=True)
lookup={}
for folder in [RAW,PAYLOAD]:
 if folder.exists():
  for path in folder.rglob('*'):
   if path.is_file():lookup.setdefault(path.name,[]).append(path)
def long_name(name):
 return name.split(':')[0].split('|')[-1]
cache={}
def directory_path(key):
 if key in cache:return cache[key]
 parent,default=directories[key]
 name=long_name(default)
 if not parent:result=DEST
 else:result=directory_path(parent) if name in {'.','SourceDir',''} else directory_path(parent)/name
 result=result.resolve()
 assert result==DEST or DEST in result.parents, 'MSI directory escapes portable tree'
 cache[key]=result;return result
records=[];missing=[]
for file_id,component,file_name in files:
 candidates=lookup.get(file_id,[])
 if not candidates:candidates=lookup.get(long_name(file_name),[])
 if not candidates:
  missing.append(dict(id=file_id,component=component,filename=file_name));continue
 if len(candidates)>1:
  # Repeated direct/cab views may expose identical bytes; differing bytes are fatal.
  assert len({sha(p) for p in candidates})==1, 'Ambiguous extracted MSI payload: '+file_id
 source=candidates[0]
 target=directory_path(components[component])/long_name(file_name)
 assert DEST in target.resolve().parents
 target.parent.mkdir(parents=True,exist_ok=True)
 shutil.copyfile(source,target)
 records.append(dict(id=file_id,path=str(target.relative_to(BASE)),bytes=target.stat().st_size))
executables=[str(p) for p in DEST.rglob('soffice.com')]
summary=dict(source=MSI.name,size=MSI.stat().st_size,sha256=EXPECTED_SHA,method='7-Zip extraction; read-only MSI table filename/directory mapping; no MSI install/custom actions',files_total=len(files),files_copied=len(records),missing=missing,soffice_com=executables,files=records)
(BASE/'portable_extract_manifest.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in summary.items() if k!='files'},ensure_ascii=False,indent=2))
assert not missing,'Some MSI payloads are missing; inspect manifest'
assert executables,'No soffice.com found in reconstructed tree'
