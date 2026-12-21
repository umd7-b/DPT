"""Patch only cached Word TOC PAGEREF digits to verified PDF heading pages.

This never updates fields, formats paragraphs, edits source headings, or resaves
through an office suite. Other ZIP members and all other document.xml bytes are
preserved. Run --plan first to obtain the audit without producing a DOCX.
"""
from pathlib import Path
import argparse, hashlib, json, re, sys, unicodedata, zipfile, copy

BUILD=Path(__file__).resolve().parent
sys.path.insert(0,str(BUILD/'vendor'))
from lxml import etree as E
import pymupdf as fitz

W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NS={'w':W}
sha=lambda b:hashlib.sha256(b).hexdigest()
def norm(s):
    return re.sub(r'\s+','',unicodedata.normalize('NFC',s).replace('\u00ad',''))

def sync(docx_path,pdf_path,output_path=None,audit_path=None,plan=False):
    docx_path=Path(docx_path).resolve();pdf_path=Path(pdf_path).resolve()
    if not pdf_path.is_file():raise FileNotFoundError('Finished PDF is required: '+str(pdf_path))
    if output_path is not None:
        output_path=Path(output_path).resolve()
        if output_path==docx_path:raise ValueError('Use a new output copy; in-place mutation is prohibited')
        if output_path.exists() and not plan:raise FileExistsError(output_path)
    if not plan and output_path is None:raise ValueError('An output DOCX copy is required unless --plan')
    original=docx_path.read_bytes();pdfbytes=pdf_path.read_bytes()
    with zipfile.ZipFile(docx_path) as z:
        raw=z.read('word/document.xml');root=E.fromstring(raw)
        tocparas=root.xpath('//w:p[w:pPr/w:pStyle[starts-with(@w:val,"TOC")]]',namespaces=NS)
        sections=root.xpath('//w:sectPr',namespaces=NS)
        starts=root.xpath('//w:sectPr/w:pgNumType/@w:start',namespaces=NS)
        if len(sections)!=1 or starts not in ([],['1']):
            raise ValueError('Automatic physical-page mapping requires one section numbered from 1')
        bookmarks={}
        for p in root.xpath('//w:p[w:pPr/w:pStyle[contains(@w:val,"Heading")]]',namespaces=NS):
            title=''.join(p.xpath('.//w:t/text()',namespaces=NS))
            for bookmark in p.xpath('.//w:bookmarkStart/@w:name',namespaces=NS):bookmarks[bookmark]=title
        # Byte spans are located in source XML, never serialized from a DOM.
        para_spans=[m for m in re.finditer(rb'<w:p(?=[\s>])[^>]*>.*?</w:p>',raw,re.S)
                    if re.search(rb'<w:pStyle\b[^>]*w:val="TOC[^\"]*"',m.group())]
        if len(para_spans)!=len(tocparas):raise ValueError('TOC paragraph DOM/byte span count mismatch')
        pdf=fitz.open(pdf_path);outlines=pdf.get_toc();bytitle={}
        for level,title,page in outlines:bytitle.setdefault(norm(title),[]).append((level,title,page))
        pdftexts={};rows=[];patches=[]
        for para,span in zip(tocparas,para_spans):
            textnodes=para.xpath('.//w:t',namespaces=NS)
            instructions=para.xpath('.//w:instrText/text()',namespaces=NS)
            pagefields=[re.search(r'\bPAGEREF\s+(\S+)',t) for t in instructions if 'PAGEREF' in t]
            if len(pagefields)!=1 or pagefields[0] is None:raise ValueError('Expected one PAGEREF per TOC entry')
            bookmark=pagefields[0].group(1);anchor=para.xpath('.//w:hyperlink/@w:anchor',namespaces=NS)
            if anchor!=[bookmark]:raise ValueError('PAGEREF/hyperlink anchor mismatch: '+bookmark)
            if bookmark not in bookmarks:raise ValueError('Missing heading bookmark '+bookmark)
            cached=textnodes[-1].text or '';title=''.join(t.text or '' for t in textnodes[:-1])
            if not cached.isdecimal() or norm(title)!=norm(bookmarks[bookmark]):raise ValueError('TOC label/heading mismatch '+title)
            matches=bytitle.get(norm(title),[])
            pages={x[2] for x in matches}
            if len(pages)!=1:raise ValueError('Missing or ambiguous PDF outline heading '+title)
            newpage=pages.pop()
            if not 1<=newpage<=len(pdf):raise ValueError('Invalid PDF outline page')
            pdftexts.setdefault(newpage,pdf[newpage-1].get_text())
            present=norm(title) in norm(pdftexts[newpage])
            if not present:raise ValueError('PDF outline points to page without its heading text: '+title)
            data=span.group()
            instr=re.search(rb'<w:instrText\b[^>]*>\s*PAGEREF\s+'+re.escape(bookmark.encode())+rb'\s+.*?</w:instrText>',data,re.S)
            if instr is None:raise ValueError('Cannot locate exact PAGEREF instruction bytes')
            separate=re.search(rb'<w:fldChar\b[^>]*w:fldCharType="separate"[^>]*/>',data[instr.end():])
            if separate is None:raise ValueError('PAGEREF result delimiter missing')
            resultstart=instr.end()+separate.end()
            end=re.search(rb'<w:fldChar\b[^>]*w:fldCharType="end"[^>]*/>',data[resultstart:])
            if end is None:raise ValueError('PAGEREF end delimiter missing')
            results=list(re.finditer(rb'<w:t\b[^>]*>([^<]*)</w:t>',data[resultstart:resultstart+end.start()]))
            if len(results)!=1 or results[0].group(1).decode()!=cached:raise ValueError('Unexpected cached field result layout')
            result=results[0];a=span.start()+resultstart+result.start(1);b=span.start()+resultstart+result.end(1)
            row={'title':title,'bookmark':bookmark,'old_page':int(cached),'new_page':newpage,'changed':int(cached)!=newpage,'match_source':'PDF outline exact normalized title + page text confirmation','heading_text_confirmed_on_page':present,'xml_digit_byte_span':[a,b]}
            rows.append(row)
            if row['changed']:patches.append((a,b,str(newpage).encode()))
        patched=raw
        for a,b,replacement in reversed(patches):patched=patched[:a]+replacement+patched[b:]
        # Undo precisely those patches. Equality proves no other XML byte changed.
        offset=0;reverse=[]
        for a,b,replacement in patches:
            aa=a+offset;reverse.append((aa,aa+len(replacement),raw[a:b]));offset+=len(replacement)-(b-a)
        restored=patched
        for a,b,value in reversed(reverse):restored=restored[:a]+value+restored[b:]
        if restored!=raw:raise AssertionError('Non-PAGEREF XML byte changed')
        E.fromstring(patched)
        audit={'input_docx':str(docx_path),'input_docx_sha256':sha(original),'input_pdf':str(pdf_path),'input_pdf_sha256':sha(pdfbytes),'pdf_pages':len(pdf),'pdf_outline_entries':len(outlines),'toc_entries':len(rows),'mismatch_count':len(patches),'changed_fields':sum(r['changed'] for r in rows),'all_entries_resolved':True,'only_cached_toc_pageref_digit_bytes_changed':True,'source_sections':len(sections),'source_page_number_starts':starts,'mappings':rows,'plan_only':plan,'output_docx':None,'other_zip_members_byte_exact':None}
        if not plan:
            output_path.parent.mkdir(parents=True,exist_ok=True)
            with zipfile.ZipFile(output_path,'w') as out:
                out.comment=z.comment
                for info in z.infolist():out.writestr(copy.copy(info),patched if info.filename=='word/document.xml' else z.read(info.filename))
            with zipfile.ZipFile(output_path) as check:
                preserved={info.filename:sha(z.read(info.filename))==sha(check.read(info.filename)) for info in z.infolist() if info.filename!='word/document.xml'}
                if not all(preserved.values()):raise AssertionError('ZIP member payload changed unexpectedly')
            audit.update(output_docx=str(output_path),output_docx_sha256=sha(output_path.read_bytes()),other_zip_members_byte_exact=True,preserved_zip_members=len(preserved),document_xml_sha256_before=sha(raw),document_xml_sha256_after=sha(patched))
        if sha(docx_path.read_bytes())!=sha(original):raise AssertionError('Input DOCX mutated')
        if audit_path:
            Path(audit_path).write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8')
        return audit

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input_docx',type=Path);p.add_argument('input_pdf',type=Path);p.add_argument('output_docx',type=Path,nargs='?')
    p.add_argument('--audit',type=Path,required=True);p.add_argument('--plan',action='store_true')
    args=p.parse_args();result=sync(args.input_docx,args.input_pdf,args.output_docx,args.audit,args.plan)
    print(json.dumps({k:result[k] for k in ['toc_entries','mismatch_count','all_entries_resolved','only_cached_toc_pageref_digit_bytes_changed','plan_only','output_docx']},ensure_ascii=False))
