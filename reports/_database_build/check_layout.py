from pathlib import Path
import sys,json,re,unicodedata,hashlib
ROOT=Path(__file__).resolve().parents[2];BUILD=ROOT/'reports/_database_build'
sys.path.append(str(ROOT/'reports/_build/vendor'))
import fitz
from PIL import Image,ImageDraw
doc=fitz.open(ROOT/'reports/DATABASE_REPORT.pdf')
pages=BUILD/'pages';pages.mkdir(exist_ok=True)
review=BUILD/'review';review.mkdir(exist_ok=True)
for folder,pattern in [(pages,'page_*.png'),(review,'pages_*.png')]:
    assert BUILD.resolve() in folder.resolve().parents
    for old in folder.glob(pattern):old.unlink()
blocks=json.loads((BUILD/'chapter_blocks.json').read_text('utf8'))
text='\n'.join(p.get_text() for p in doc)
(BUILD/'pdf_text.txt').write_text(text,encoding='utf8')
def norm(t):return re.sub(r'\s+','',unicodedata.normalize('NFC',t).replace('\u200b','').replace('\xad','').replace('\ufeff',''))
bodytext='\n'.join(p.get_text(clip=fitz.Rect(0,45,p.rect.width,p.rect.height-42)) for p in doc)
alltext=norm(bodytext);missing=[]
for j,b in enumerate(blocks):
    if b['kind'] in ('p','h','code','equation'):
        if norm(b['text']) not in alltext:missing.append(dict(block=j,kind=b['kind'],text=b['text']))
    elif b['kind'] in ('table','figure'):
        if norm(b['caption']) not in alltext:missing.append(dict(block=j,kind='caption',text=b['caption']))
        if b['kind']=='table':
            for row in [b['heads']]+b['rows']:
                for cell in row:
                    if norm(str(cell)) not in alltext:missing.append(dict(block=j,kind='cell',text=str(cell)))
details=[];out_of_bounds=[];images=0
for i,page in enumerate(doc):
    words=page.get_text('words');body=[]
    for w in words:
        x0,y0,x1,y1,*_=w
        if 40<y0<page.rect.height-40:
            body.append(w)
            if x0<82 or x1>page.rect.width-52:out_of_bounds.append(dict(page=i+1,text=w[4],bbox=list(w[:4])))
    page_images=page.get_image_info(xrefs=True);images+=len(page_images)
    details.append(dict(page=i+1,words=len(words),images=len(page_images),body_bbox=[min((w[0] for w in body),default=0),min((w[1] for w in body),default=0),max((w[2] for w in body),default=0),max((w[3] for w in body),default=0)]))
    page.get_pixmap(dpi=115,alpha=False).save(pages/f'page_{i+1:02d}.png')
for start in range(0,len(doc),6):
    canvas=Image.new('RGB',(1920,1845),'#cfd5d9');draw=ImageDraw.Draw(canvas)
    for offset in range(6):
        i=start+offset
        if i>=len(doc):break
        im=Image.open(pages/f'page_{i+1:02d}.png').convert('RGB');im.thumbnail((620,875))
        x=(offset%3)*640+(640-im.width)//2;y=(offset//3)*922+30
        canvas.paste(im,(x,y));draw.text((x,y-22),f'PAGE {i+1}',fill='black')
    canvas.save(review/f'pages_{start+1:02d}_{min(start+6,len(doc)):02d}.png')
result=dict(pages=len(doc),a4_all=all(abs(p.rect.width-595.276)<1 and abs(p.rect.height-841.89)<1 for p in doc),
    rendered_pages=len(doc),figure_image_occurrences=images,missing_content=missing,
    missing_content_count=len(missing),horizontal_margin_violations=out_of_bounds,word_count=len(text.split()),
    blank_pages=[d['page'] for d in details if d['words']<10 and not d['images']],page_details=details,
    source='DOCX converted to PDF by LibreOffice 26.8.3; PyMuPDF render at 115 dpi',visual_review='pending')
(BUILD/'layout_validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({k:v for k,v in result.items() if k not in ('page_details','missing_content','horizontal_margin_violations')},ensure_ascii=False,indent=2))
print('MISSING',[(m['kind'],m['text'][:150]) for m in missing][:20])
print('HORIZONTAL MARGINS',out_of_bounds[:15])
