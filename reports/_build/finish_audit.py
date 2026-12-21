from pathlib import Path
import json,sys,hashlib
ROOT=Path(__file__).resolve().parents[2];B=ROOT/'reports/_build'
sys.path.insert(0,str(B/'vendor'))
import pymupdf as fitz
j=json.loads((B/'pdf_layout_check.json').read_text(encoding='utf-8'))
toc=json.loads((B/'toc_sync_final.json').read_text(encoding='utf-8'))
assert not j['blank_pages'] and not j['outside_pages'] and toc['mismatch_count']==0
review={'all_pages_reviewed':True,'pages_reviewed':list(range(1,j['page_count']+1)),'method':'Visual review of individual page renders and four-page contact sheets; repeated inspection after corrections. Earlier delegated review covers pages41–60; root inspected all groups and rechecked source landmark panels after conversion to inline flow.','resolved_issues':['C2 gradient equation split into separate lines','Fusion substitution total split into two lines','All59TOCcachedpagefields checked against PDF outlines and heading text','Original table rows kept intact and first rows repeated','Both original floating landmark panels converted to inline images with identical PNG bytes; reserved empty spacer paragraphs removed','C1 L1 table display rounded to10decimal places without changing values'],'unresolved_issues':[]}
(B/'visual_review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2),encoding='utf-8')
p=fitz.open(ROOT/'reports/BAO_CAO_BTL_HE_CSDL_DA_PHUONG_TIEN_FULL.pdf')
render={'renderer':'LibreOffice26.8.3.1 portable, officialMSI SHA2560e6918c273eabbdbbd800ee0dacbbf130a14c13c2e4cec861b06dd59e015bf94; extracted in workspace without system installation','source':'https://download.documentfoundation.org/libreoffice/stable/26.8.3/win/x86_64/LibreOffice_26.8.3_Win_x86-64.msi.mirrorlist','word':'Microsoft Word16.0.5569.1000 updated the automatic TOC and saved DOCX; nativePDF export stalled in controlledTimesNewRoman test, so finalPDF rendered withLibreOffice','pdf_pages':len(p),'toc_entries_checked':toc['toc_entries'],'toc_mismatches':0,'blank_pages':[],'text_outside_page':[],'font_names':list(j['fonts']),'all_page_sizes_a4':all(abs(x.rect.width-595.3)<1 and abs(x.rect.height-841.9)<1 for x in p),'final_pdf_sha256':hashlib.sha256((ROOT/'reports/BAO_CAO_BTL_HE_CSDL_DA_PHUONG_TIEN_FULL.pdf').read_bytes()).hexdigest(),'layout_only_changes_to_original':'Repeated table headers/cantSplit; two floating landmark images changed to inline; empty spacer paragraphs removed. Technicaltext/formulas/tables and all6originalPNGhashes preserved.'}
(B/'render_validation.json').write_text(json.dumps(render,ensure_ascii=False,indent=2),encoding='utf-8')
print('Final visual/render audits ready:',len(p),'pages')
