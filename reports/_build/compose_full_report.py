"""Extend the actual original DOCX without rewriting its technical chapters."""
from pathlib import Path
import sys, json, hashlib, zipfile, re, copy
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'reports/_build/vendor'))
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image

BUILD=ROOT/'reports/_build'; OUT=ROOT/'reports'
SOURCE=next((ROOT/'report').glob('*.docx'))
TARGET=OUT/'BAO_CAO_BTL_HE_CSDL_DA_PHUONG_TIEN_FULL.docx'
doc=Document(SOURCE)
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
original_body=list(doc.element.body)
original_technical=[copy.deepcopy(e) for e in original_body[27:181]]

def font(run,size=13,bold=None,italic=None,name='Times New Roman'):
    run.font.name=name;run.font.size=Pt(size)
    if bold is not None:run.bold=bold
    if italic is not None:run.italic=italic
    rpr=run._element.get_or_add_rPr();rf=rpr.find(qn('w:rFonts'))
    if rf is None:rf=OxmlElement('w:rFonts');rpr.insert(0,rf)
    for k in ('ascii','hAnsi','eastAsia','cs'):rf.set(qn('w:'+k),name)

def new_style(name,size=13):
    s=doc.styles[name] if name in doc.styles else doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
    s.font.name='Times New Roman';s.font.size=Pt(size)
    s.paragraph_format.space_after=Pt(6)
    s.paragraph_format.line_spacing=1.15
    s.paragraph_format.widow_control=True
    return s

new_style('Report Body')
new_style('Report Caption',11)
new_style('Report Code',9.5)
new_style('Report TOC Title',16)
new_style('Report Source',10.5)

def p(text,style='Report Body'):
    para=doc.add_paragraph(style=style)
    para.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    font(para.add_run(text),10.5 if style=='Report Source' else 13)
    return para

def heading(text,level=2):
    para=doc.add_paragraph(style=f'Heading {level}')
    para.paragraph_format.keep_with_next=True
    para.paragraph_format.space_before=Pt(12)
    para.paragraph_format.space_after=Pt(7)
    para.paragraph_format.line_spacing=1.1
    if level==1:para.paragraph_format.page_break_before=True
    font(para.add_run(text),16 if level==1 else 14 if level==2 else 13,True)
    return para

def caption(text,above=False):
    para=doc.add_paragraph(style='Report Caption')
    para.alignment=WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.keep_with_next=above
    para.paragraph_format.line_spacing=1.05
    para.paragraph_format.space_after=Pt(7)
    font(para.add_run(text),11,italic=True)
    return para

def table(block):
    caption(block['caption'],True)
    headers=block['headers'];rows=block['rows'];n=len(headers)
    tbl=doc.add_table(rows=1, cols=n)
    tbl.autofit=False
    widths=block.get('widths')
    if widths:
        widths=[float(w)/sum(widths)*6.22 for w in widths]
    elif n==7:widths=[.43,1.29,.90,.90,.90,.90,.90]
    elif n==6 and 'Tâm Nr' in headers:widths=[1.32,.70,1.05,1.05,1.05,1.05]
    elif n==6:widths=[.51,.57,1.0,.8,1.0,2.34]
    elif n==5 and headers[0]=='Module':widths=[1.0,1.1,1.2,1.2,1.72]
    elif n==5 and headers[0]=='Bộ':widths=[.4,1.45,1.48,1.44,1.45]
    elif n==5:widths=[1.0,1.6,.75,.75,2.12]
    elif n==4:widths=[1.1,1.15,1.7,2.27]
    else:widths=[6.22/n]*n
    for col,w in zip(tbl.columns,widths):col.width=Inches(w)
    all_rows=[headers]+rows
    for ri,vals in enumerate(all_rows):
        cells=tbl.rows[0].cells if ri==0 else tbl.add_row().cells
        for j,(cell,value) in enumerate(zip(cells,vals)):
            if ri>0 and headers[j]=='Tổng L1':value=f'{float(value):.10f}'
            cell.width=Inches(widths[j]);cell.vertical_alignment=1
            cp=cell.paragraphs[0];cp.paragraph_format.space_after=Pt(3)
            cp.paragraph_format.space_before=Pt(3);cp.paragraph_format.line_spacing=1.05
            cp.paragraph_format.keep_with_next=False
            font(cp.add_run(str(value)),9.2 if n==7 else 10 if n>=6 else 10.5,ri==0)
            if ri==0:
                shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E9EFF4');cell._tc.get_or_add_tcPr().append(shade)
        trpr=tbl.rows[ri]._tr.get_or_add_trPr()
        cs=OxmlElement('w:cantSplit');trpr.append(cs)
        if ri==0:
            repeat=OxmlElement('w:tblHeader');trpr.append(repeat)
    pr=tbl._tbl.tblPr
    borders=OxmlElement('w:tblBorders')
    for edge in ('top','left','bottom','right','insideH','insideV'):
        e=OxmlElement('w:'+edge);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'A8B3BE');borders.append(e)
    pr.append(borders)
    gap=doc.add_paragraph();gap.paragraph_format.space_after=Pt(1);gap.paragraph_format.line_spacing=1
    font(gap.add_run(''),1)

def figure(block):
    path=ROOT/block['path'];assert path.is_file(),path
    with Image.open(path) as im:w,h=im.size
    width=min(float(block.get('width_inches',6.15)),6.15)
    height=h/w*width
    if height>8.0:width*=8.0/height
    para=doc.add_paragraph()
    para.alignment=WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.keep_with_next=True
    para.paragraph_format.space_after=Pt(2);para.paragraph_format.line_spacing=1
    para.add_run().add_picture(str(path),width=Inches(width))
    caption(block['caption'])

def add(block):
    kind=block['type']
    if kind=='heading':heading(block['text'],block.get('level',2))
    elif kind in ('p','paragraph'):p(block['text'])
    elif kind=='table':table(block)
    elif kind=='figure':figure(block)
    elif kind=='code':
        para=doc.add_paragraph(style='Report Code')
        para.paragraph_format.line_spacing=1.0
        para.paragraph_format.keep_together=True
        font(para.add_run(block['text']),9.5,name='Consolas')
    elif kind=='equation':
        text=block['text']
        lines=re.split(r';\s+',text) if ';' in text else [text]
        if len(text)>80 and ' = ' in text and ';' not in text:
            left,right=text.rsplit(' = ',1);lines=[left,'= '+right]
        for line in lines:
            para=doc.add_paragraph(style='Report Body');para.alignment=WD_ALIGN_PARAGRAPH.CENTER
            para.paragraph_format.keep_together=True
            om=OxmlElement('m:oMathPara');omath=OxmlElement('m:oMath');mr=OxmlElement('m:r')
            rp=OxmlElement('w:rPr');rf=OxmlElement('w:rFonts');rf.set(qn('w:ascii'),'Cambria Math');rf.set(qn('w:hAnsi'),'Cambria Math')
            sz=OxmlElement('w:sz');sz.set(qn('w:val'),'22');rp.append(rf);rp.append(sz);mr.append(rp)
            mt=OxmlElement('m:t');mt.text=line;mr.append(mt);omath.append(mr);om.append(omath);para._p.append(om)
    elif kind=='pagebreak':doc.add_page_break()
    else:raise ValueError(kind)

# Only cover scope, requirements scope and TOC change before preserved chapters.
from docx.text.paragraph import Paragraph
scope=Paragraph(original_body[10],doc._body)
for t in scope._p.xpath('.//w:t'):t.text=''
scope._p.xpath('.//w:t')[0].text='NỘI DUNG 1, 2, 3 VÀ 4'
intro=Paragraph(original_body[23],doc._body)
for t in intro._p.xpath('.//w:t'):t.text=''
intro._p.xpath('.//w:t')[0].text='Xây dựng hệ CSDL lưu trữ và tìm kiếm ảnh chân dung phụ nữ. Báo cáo trình bày đầy đủ bốn nội dung của đề bài:'
anchor=original_body[25]
for text in [
    '3. Trích xuất các bộ thuộc tính đã xây dựng cho toàn bộ tập dữ liệu; xây dựng cơ sở dữ liệu để lưu trữ, quản trị và truy xuất đặc trưng của các ảnh.',
    '4. Xây dựng hệ thống nhận một ảnh chân dung phụ nữ và trả về năm ảnh tương đồng nhất. (a) Vẽ sơ đồ khối, mô tả chức năng và dữ liệu vào/ra từng module; (b) minh họa quá trình xử lý và các giá trị tính toán trung gian; (c) đánh giá kết quả tìm kiếm và các giới hạn.']:
    para=p(text);anchor.addnext(para._p);anchor=para._p
toc_title=Paragraph(original_body[19],doc._body)
toc_title.style=doc.styles['Report TOC Title']
toc_title.paragraph_format.page_break_before=True
for r in toc_title.runs:font(r,16,True)
old_toc=original_body[21]
toc=OxmlElement('w:p');fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'TOC \\o "1-3" \\h \\z \\u')
rr=OxmlElement('w:r');tt=OxmlElement('w:t');tt.text='Mục lục tự động';rr.append(tt);fld.append(rr);toc.append(fld)
old_toc.addprevious(toc);old_toc.getparent().remove(old_toc)
# A new-page start for requirements prevents its title being stranded after TOC.
Paragraph(original_body[22],doc._body).paragraph_format.page_break_before=True

chapter3='PHẦN 3: TRIỂN KHAI TRÍCH XUẤT ĐẶC TRƯNG VÀ XÂY DỰNG CƠ SỞ DỮ LIỆU'
chapter4='PHẦN 4: XÂY DỰNG HỆ THỐNG TÌM KIẾM ẢNH TƯƠNG ĐỒNG VÀ ĐÁNH GIÁ KẾT QUẢ'
files=['features_blocks','database_blocks','web_intro_blocks','fusion_blocks','web_evaluation_blocks']
manifest=[]
heading(chapter3,1)
for name in files:
    if name=='web_intro_blocks':heading(chapter4,1)
    blocks=json.loads((BUILD/(name+'.json')).read_text(encoding='utf-8'))
    if name=='features_blocks':
        for i,b in enumerate(blocks):
            if b['type']=='heading' and b['text'].startswith('3.3.'):
                blocks.insert(i,{'type':'figure','path':'reports/assets/extraction_architecture.png','caption':'Hình 3.1. Sơ đồ nguyên lý trích xuất và nhập kho từ các module A_geometry, B_color, C1_lbp, C2_hog và database/four_feature.py. Calibration được tính từ artifact rồi nhập SQLite.','width_inches':6.15});break
    for block in blocks:add(block)
    manifest.extend(blocks)
refs=BUILD/'references_blocks.json'
if refs.exists():
    for b in json.loads(refs.read_text(encoding='utf-8')):add(b);manifest.append(b)
else:
    heading('TÀI LIỆU THAM KHẢO',1)
    p('Tài liệu nền tảng: báo cáo nhóm csdldpt.pdf; bản Word Báo Cáo.docx. Các đường dẫn dưới đây là đường dẫn tương đối trong repository, không phải địa chỉ công khai.')
    for i,path in enumerate(['docs/audits/AB_V2_IMPLEMENTATION_REPORT.md','docs/C1_FULL_IMPLEMENTATION_REPORT.md','docs/C2_FULL_IMPLEMENTATION_REPORT.md','docs/FUSION_AB_C1_C2_IMPLEMENTATION_REPORT.md','database/FOUR_FEATURE_INTEGRATION_REPORT.md','docs/EXTERNAL_IMAGE_SEARCH_IMPLEMENTATION_REPORT.md'],1):p(f'[{i}] {path}')

# Body remains the original A4 geometry. Add PAGE fields, with cover left unnumbered.
sec=doc.sections[0];sec.different_first_page_header_footer=True
foot=sec.footer.paragraphs[0];foot.alignment=WD_ALIGN_PARAGRAPH.CENTER
run=foot.add_run();font(run,11)
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');foot._p.append(field)
settings=doc.settings.element
update=OxmlElement('w:updateFields');update.set(qn('w:val'),'true');settings.append(update)
compress=OxmlElement('w:doNotAutoCompressPictures');settings.append(compress)
doc.core_properties.title='Xây dựng hệ cơ sở dữ liệu lưu trữ và tìm kiếm ảnh chân dung phụ nữ'
doc.core_properties.subject='Báo cáo bài tập lớn Hệ cơ sở dữ liệu đa phương tiện — Nội dung 1, 2, 3 và 4'
doc.core_properties.comments='Mở rộng trực tiếp từ bản Word gốc; giữ nguyên nội dung kỹ thuật Phần 1 và Phần 2.'
doc.save(TARGET)

def semantic(e):
    return (e.tag,tuple(sorted(e.attrib.items())),e.text,tuple(semantic(c) for c in e))
assert all(semantic(a)==semantic(b) for a,b in zip(original_technical,list(doc.element.body)[list(doc.element.body).index(original_body[27]):][:154]))
# Layout-only repairs to inherited tables: keep each row intact and repeat headers.
WP='{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}'
# The inherited floating landmark panel can leave the page after table reflow.
# Let Word paginate its unchanged image in normal text flow instead.
for anchor in list(original_body[73].iter(WP+'anchor'))+list(original_body[82].iter(WP+'anchor')):
    inline=OxmlElement('wp:inline')
    for child in list(anchor):
        if child.tag in {WP+'extent',WP+'effectExtent',WP+'docPr',WP+'cNvGraphicFramePr','{http://schemas.openxmlformats.org/drawingml/2006/main}graphic'}:
            inline.append(copy.deepcopy(child))
    anchor.getparent().replace(anchor,inline)
for element in original_body[74:92]:
    if not element.xpath('.//w:t|.//w:drawing|.//w:br') and element.getparent() is not None:
        element.getparent().remove(element)
for element in original_body[27:181]:
    if element.tag==qn('w:tbl'):
        for i,row in enumerate(element.findall(qn('w:tr'))):
            props=row.find(qn('w:trPr'))
            if props is None:props=OxmlElement('w:trPr');row.insert(0,props)
            cant=props.find(qn('w:cantSplit'))
            if cant is None:cant=OxmlElement('w:cantSplit');props.append(cant)
            cant.set(qn('w:val'),'1')
            if i==0:
                head=props.find(qn('w:tblHeader'))
                if head is None:head=OxmlElement('w:tblHeader');props.append(head)
                head.set(qn('w:val'),'1')
                for para in row.iter(qn('w:p')):
                    pr=para.find(qn('w:pPr'))
                    if pr is None:pr=OxmlElement('w:pPr');para.insert(0,pr)
                    keep=pr.find(qn('w:keepNext'))
                    if keep is None:keep=OxmlElement('w:keepNext');pr.append(keep)
                    keep.set(qn('w:val'),'1')
doc.save(TARGET)
with zipfile.ZipFile(SOURCE) as za,zipfile.ZipFile(TARGET) as zb:
    original_media={hashlib.sha256(za.read(n)).hexdigest() for n in za.namelist() if n.startswith('word/media/')}
    final_media={hashlib.sha256(zb.read(n)).hexdigest() for n in zb.namelist() if n.startswith('word/media/')}
    assert original_media<=final_media
audit={'source':str(SOURCE.relative_to(ROOT)),'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'technical_elements_preserved_exactly':len(original_technical),'original_media_count':len(original_media),'original_media_hashes_preserved':True,'output':str(TARGET.relative_to(ROOT)),'new_blocks':len(manifest),'figure_count':sum(b['type']=='figure' for b in manifest),'table_count':sum(b['type']=='table' for b in manifest),'changes_before_chapter1':['cover scope','requirements introduction and items3/4','automatic TOC and pagination'],'sections':len(doc.sections)}
(BUILD/'composition_manifest.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
(BUILD/'assembled_blocks.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(audit,ensure_ascii=False))
