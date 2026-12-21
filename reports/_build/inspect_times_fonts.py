"""Inspect installed and Windows component-store Times New Roman versions."""
from pathlib import Path
from io import BytesIO
import hashlib
import json
from fontTools.ttLib import TTFont

ROOT=Path(__file__).resolve().parents[2]
paths=list(Path('C:/Windows/Fonts').glob('times*.ttf'))+list(Path('C:/Windows/WinSxS').glob('*timesnewroman*/*.ttf'))
paths+=list(Path('C:/Users/USER/AppData/Local/Microsoft/Windows/Fonts').glob('*imes*'))
result=[]
for p in paths:
    try:
        payload=p.read_bytes();font=TTFont(BytesIO(payload),checkChecksums=2)
        names={}
        for n in font['name'].names:
            if n.nameID in (1,2,3,4,5,6,8,13,14,16,17):
                try:names.setdefault(str(n.nameID),[]).append(n.toUnicode())
                except Exception:pass
        names={k:sorted(set(v)) for k,v in names.items()}
        # Force decompile of every table to reveal malformed sfnt structure.
        errors={}
        for table in font.keys():
            try:font[table]
            except Exception as e:errors[table]=repr(e)
        result.append(dict(path=str(p),bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest(),names=names,
                           fsType=font['OS/2'].fsType,fsSelection=font['OS/2'].fsSelection,
                           headRevision=font['head'].fontRevision,glyphs=len(font.getBestCmap()),
                           tables=list(font.keys()),table_errors=errors))
    except Exception as e:result.append(dict(path=str(p),error=repr(e)))
(ROOT/'reports/_build/times_font_inspection.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
for r in result:
    print(json.dumps({k:v for k,v in r.items() if k not in ('names','tables')},ensure_ascii=False))
    if 'names' in r:print('NAMES',json.dumps({k:v for k,v in r['names'].items() if k in ('1','2','4','5','6')},ensure_ascii=False))
