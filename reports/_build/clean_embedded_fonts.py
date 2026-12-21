"""Remove malformed inherited embedded-font payloads from a rendering copy.

Document, styles, equations and all image bytes remain byte-identical.
System fonts are used by Word, including Times New Roman and Cambria Math.
"""
from pathlib import Path
import zipfile,sys,json,hashlib
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'reports/_build/vendor'))
from lxml import etree as ET
src=ROOT/'reports/BAO_CAO_BTL_HE_CSDL_DA_PHUONG_TIEN_FULL.docx'
out=ROOT/'reports/_build/font_clean_test.docx'
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
removed=[]
with zipfile.ZipFile(src) as zi,zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as zo:
    for info in zi.infolist():
        name=info.filename;data=zi.read(name)
        if name.startswith('word/fonts/') or name=='word/_rels/fontTable.xml.rels':
            removed.append(name);continue
        if name=='word/fontTable.xml':
            root=ET.fromstring(data)
            for parent in root.iter():
                for child in list(parent):
                    if child.tag in {W+x for x in ['embedRegular','embedBold','embedItalic','embedBoldItalic']}:
                        parent.remove(child)
            data=ET.tostring(root,encoding='utf-8',xml_declaration=True)
        elif name=='word/settings.xml':
            root=ET.fromstring(data)
            for child in list(root):
                if child.tag in {W+x for x in ['embedTrueTypeFonts','embedSystemFonts','saveSubsetFonts']}:root.remove(child)
            data=ET.tostring(root,encoding='utf-8',xml_declaration=True)
        elif name=='[Content_Types].xml':
            root=ET.fromstring(data)
            for child in list(root):
                if child.attrib.get('PartName','').startswith('/word/fonts/') or child.attrib.get('Extension') in ['odttf','ttf']:
                    root.remove(child)
            data=ET.tostring(root,encoding='utf-8',xml_declaration=True)
        zo.writestr(info,data)
with zipfile.ZipFile(src) as a,zipfile.ZipFile(out) as b:
    protected=['word/document.xml','word/styles.xml']+[n for n in a.namelist() if n.startswith('word/media/')]
    assert all(a.read(n)==b.read(n) for n in protected)
(ROOT/'reports/_build/font_cleanup_audit.json').write_text(json.dumps({'source':str(src),'output':str(out),'removed_font_parts':removed,'document_styles_media_byte_identical':True},indent=2),encoding='utf-8')
print('Font-clean rendering copy ready; removed',len(removed),'parts')
