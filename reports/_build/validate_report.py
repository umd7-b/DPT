"""Independent content preservation and PDF layout inventory."""
from pathlib import Path
import sys,json,zipfile,hashlib,re,collections
ROOT=Path(__file__).resolve().parents[2];BUILD=ROOT/'reports/_build'
sys.path.insert(0,str(BUILD/'vendor'))
from lxml import etree as E
import pymupdf as fitz
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
def sha(data):return hashlib.sha256(data).hexdigest()
src=next((ROOT/'report').glob('*.docx'))
target=ROOT/'reports/BAO_CAO_BTL_HE_CSDL_DA_PHUONG_TIEN_FULL.docx'
def text(e):return ''.join(e.xpath('.//w:t/text()|.//m:t/text()',namespaces=NS))
def chapter(e,n):return e.tag.endswith('}p') and re.match(rf'^PHẦN {n}:',text(e)) and 'TOC' not in ''.join(e.xpath('w:pPr/w:pStyle/@w:val',namespaces=NS))
with zipfile.ZipFile(src) as a,zipfile.ZipFile(target) as b:
    aa=E.fromstring(a.read('word/document.xml'));bb=E.fromstring(b.read('word/document.xml'))
    ae=list(aa.find('w:body',NS));be=list(bb.find('w:body',NS))
    ai=next(i for i,e in enumerate(ae) if chapter(e,1))
    bi=next(i for i,e in enumerate(be) if chapter(e,1));bj=next(i for i,e in enumerate(be) if chapter(e,3))
    old=[(e.tag,text(e)) for e in ae[ai:] if text(e)]
    new=[(e.tag,text(e)) for e in be[bi:bj] if text(e)]
    original_media={n:sha(a.read(n)) for n in a.namelist() if n.startswith('word/media/')}
    final_media={sha(b.read(n)) for n in b.namelist() if n.startswith('word/media/')}
    identity=[s for s in ['Trần Nguyễn Nhật Quang','B23DCCN694','Vũ Văn Huy','B23DCCN413','Phạm Anh Tú','B23DCCN875','Nguyễn Đình Hoá'] if s not in text(bb)]
    checks={'source_docx_sha256':sha(src.read_bytes()),'baseline_pdf_sha256':sha(Path('C:/Users/USER/Downloads/csdldpt.pdf').read_bytes()),'technical_nonempty_blocks_original':len(old),'technical_nonempty_blocks_final':len(new),'technical_text_table_sequence_equal':old==new,'technical_sequence_differences':[(i,x,y) for i,(x,y) in enumerate(zip(old,new)) if x!=y], 'original_images':original_media,'all_original_image_hashes_present':all(v in final_media for v in original_media.values()),'missing_cover_identity_strings':identity,'final_docx':str(target.relative_to(ROOT)),'new_native_math_count':len(bb.xpath('.//m:oMath',namespaces=NS))}
    assert old==new,'Original technical paragraphs/table text changed'
    assert checks['all_original_image_hashes_present']
    assert not identity
    # All report headings exist separately from the generated TOC cache.
    required=[f'3.{i}.' for i in range(1,11)]+[f'4.{i}.' for i in range(1,10)]+[f'4.8.{i}.' for i in range(1,7)]
    headings=[text(e) for e in be if e.tag.endswith('}p') and any('Heading' in v for v in e.xpath('w:pPr/w:pStyle/@w:val',namespaces=NS))]
    checks['missing_required_headings']=[x for x in required if not any(t.startswith(x) for t in headings)]
    assert not checks['missing_required_headings']
    (BUILD/'final_docx_text.txt').write_text('\n'.join(text(e) for e in be),encoding='utf-8')
    checks['heading_count']=len(headings)
(BUILD/'preservation_check.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
pdfpath=target.with_suffix('.pdf')
if pdfpath.exists():
    pdf=fitz.open(pdfpath)
    render=BUILD/'rendered_pages';render.mkdir(exist_ok=True)
    pages=[];fonts=collections.Counter()
    for i,page in enumerate(pdf):
        words=page.get_text('words');txt=page.get_text()
        for f in page.get_fonts(full=True):fonts[f[3]]+=1
        # Ignore the deliberate cover border painting near A4 edges.
        outside=[list(w[:5]) for w in words if w[0]<20 or w[2]>page.rect.width-18 or w[1]<12 or w[3]>page.rect.height-10]
        d=page.get_text('dict')
        images=[x for x in d['blocks'] if x['type']==1]
        pages.append({'page':i+1,'size':list(page.rect),'chars':len(txt.strip()),'words':len(words),'images':len(images),'outside_page_margin':outside,'text':txt})
        page.get_pixmap(matrix=fitz.Matrix(1.15,1.15),alpha=False).save(render/f'page_{i+1:03d}.png')
    result={'page_count':len(pdf),'fonts':dict(fonts),'pages':pages,'blank_pages':[x['page'] for x in pages if x['chars']<5 and not x['images']],'outside_pages':[x['page'] for x in pages if x['outside_page_margin']]}
    (BUILD/'pdf_layout_check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    (BUILD/'final_pdf_text.txt').write_text('\n\n'.join(f"PAGE {p['page']}\n{p['text']}" for p in pages),encoding='utf-8')
    print('PDF',len(pdf),'pages; blank:',result['blank_pages'],'outside:',result['outside_pages'])
print('Preserved technical blocks:',len(old),'original images:',len(original_media))
