"""Read-only inspection of DOCX content that may affect Word PDF export."""
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as E
from collections import Counter
import json
import sys

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'reports/_build'
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
result=[]
for p in [* (ROOT/'report').glob('*.docx'),*(ROOT/'reports').glob('*.docx')]:
    if p.name.startswith('~$'):continue
    z=ZipFile(p)
    doc=E.fromstring(z.read('word/document.xml'))
    rels=[]
    for name in z.namelist():
        if name.endswith('.rels'):
            root=E.fromstring(z.read(name))
            rels.extend([dict(part=name,**r.attrib) for r in root if r.attrib.get('TargetMode')=='External'])
    fields=[''.join(el.itertext()) for el in doc.iter(W+'instrText')]
    equations=list(doc.iter('{http://schemas.openxmlformats.org/officeDocument/2006/math}oMath'))
    row=dict(path=str(p.relative_to(ROOT)),parts=len(z.namelist()),media=[(i.filename,i.file_size) for i in z.infolist() if i.filename.startswith('word/media/')],
             other_large=[(i.filename,i.file_size) for i in z.infolist() if i.file_size>100000 and not i.filename.startswith('word/media/')],
             external_relationships=rels,fields=fields,equations=len(equations),settings=z.read('word/settings.xml').decode(),font_table=z.read('word/fontTable.xml').decode(),
             sectPr=[E.tostring(el,encoding='unicode') for el in doc.iter(W+'sectPr')],
             fonts=dict(Counter(a for el in doc.iter(W+'rFonts') for k,a in el.attrib.items())),
             objects=[E.tostring(el,encoding='unicode')[:1000] for el in doc.iter(W+'object')])
    result.append(row)
(OUT/'word_export_inspection.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
for r in result:
    print(json.dumps({k:v for k,v in r.items() if k not in ('settings','font_table','fonts','sectPr')},ensure_ascii=False)[:12000])
    print('SETTINGS',r['settings'][:10000]);print('FONTTABLE',r['font_table'][:4000]);print('FONTS',r['fonts']);print('SECTIONS',r['sectPr'])
sys.path.insert(0,str(OUT/'vendor'))
import pymupdf
for p in OUT.glob('*.pdf'):
    try:
        d=pymupdf.open(p);print('PDF',str(p),d.page_count,p.stat().st_size,repr(d[0].get_text()[:100]))
    except Exception as error:print('PDFERROR',str(p),repr(error))
