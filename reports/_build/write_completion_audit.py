"""Write the requested reviewable, source-linked completion audit."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[2];B=ROOT/'reports/_build';R=ROOT/'reports'
def read(name):return json.loads((B/name).read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
pres=read('preservation_check.json');comp=read('composition_manifest.json')
layout=read('pdf_layout_check.json');mapping=read('source_mapping.json')
blocks=read('assembled_blocks.json');test=read('test_independence_audit.json')
review_path=B/'visual_review.json'
assert review_path.exists(),'All pages require visual review before final audit'
review=read('visual_review.json')
assert review['all_pages_reviewed'] and not review['unresolved_issues']
assert pres['technical_text_table_sequence_equal'] and pres['all_original_image_hashes_present']
assert not layout['blank_pages']
name='BAO_CAO_BTL_HE_CSDL_DA_PHUONG_TIEN_FULL'
lines=['# Kiểm chứng hoàn thiện báo cáo bài tập lớn',
       '',f'- Hoàn tất kiểm tra: 26/11/2026 (Asia/Saigon); đối chiếu nguồn bắt đầu 25/11/2026.',
       f'- Kết quả cuối: **{layout["page_count"]} trang**, đã render toàn bộ và kiểm tra trực quan từng trang.',
       '- Phạm vi: bổ sung Phần 3 và Phần 4 trên bản Word gốc; không sửa thuật toán, mã nguồn ứng dụng hoặc dữ liệu đã nghiệm thu.',
       '', '## 1. Tài liệu đầu vào và tính bất biến','',
       f'- Word gốc: `report/Báo Cáo.docx`; SHA-256 `{pres["source_docx_sha256"]}`.',
       f'- PDF nền tảng `csdldpt.pdf`; SHA-256 `{pres["baseline_pdf_sha256"]}` — khớp giá trị được yêu cầu.',
       f'- Trước bước dàn trang, {comp["technical_elements_preserved_exactly"]} phần tử XML của Phần 1–2 được giữ nguyên hoàn toàn. Sau lưu/render, đối chiếu {pres["technical_nonempty_blocks_original"]} đoạn/bảng có nội dung: chuỗi văn bản và nội dung bảng trùng nguyên bản.',
       '- Giữ nguyên thông tin giảng viên, ba thành viên, mã sinh viên, toàn bộ công thức kỹ thuật cũ và sáu ảnh gốc. SHA-256 sáu ảnh nguồn đều hiện diện trong DOCX cuối.',
       '- Các thay đổi ở phần đầu: phạm vi trang bìa, câu giới thiệu, bổ sung nội dung yêu cầu 3–4, thay bảng mục lục tĩnh bằng mục lục Word tự động và số trang.',
       '- Các câu cũ chưa được chứng minh hoặc thiếu nhất quán (1135 người, “ba cột”, tiêu chí alignment/PNG/tuổi/tư thế) được giữ và giải thích tại 3.2, 3.7, 4.8.5.',
       '', '## 2. Nội dung mới và mapping nguồn','',
       '| Mục báo cáo mới | Yêu cầu đề bài | Nguồn thực tế | Evidence | Trạng thái |',
       '|---|---|---|---|---|']
for row in mapping['rows']:
    if isinstance(row,dict):row=[row.get(k,'') for k in mapping['columns']]
    lines.append('| '+' | '.join(str(x).replace('|','/').replace('\n',' ').replace('nội dung đã chuẩn bị','đã tích hợp trong bản cuối') for x in row)+' |')
lines+=['','## 3. Nguồn bảng và số liệu','',
        '| Bảng | Nội dung/nguồn đối chiếu |','|---|---|']
for block in blocks:
    if block['type']=='table':
        c=block['caption'];num=c.split('.')[0:2];number='.'.join(num)
        if c.startswith(('Bảng 3.1.','Bảng 3.2.','Bảng 3.3.','Bảng 3.4.','Bảng 3.5.','Bảng 3.6.')):source='features_evidence.json; môi trường thật, arrays A/B v2, C1 full_v04, C2 full_v1'
        elif c.startswith(('Bảng 3.7.','Bảng 3.8.','Bảng 4.2.','Bảng 4.3.','Bảng 4.4.','Bảng 4.5.')):source='database_fusion_evidence.json; SQLite read-only, NPY nguồn, calibration và saved results'
        elif c.startswith('Bảng 4.1.'):source='web_evidence.json; app source và API contract'
        elif c.startswith('Bảng 4.6.'):source='app/evidence/external_v1/browser_query_result.json và screenshot cùng fixture'
        elif c.startswith('Bảng 4.7.'):source='logs regression/UniFace/app/database; test_independence_audit.json'
        elif c.startswith('Bảng 4.8.'):source='phân tích cơ chế/giới hạn từ extractor, kết quả thực và các audit'
        else:source='database_fusion_evidence.json: benchmark; benchmark_environment.json; thời gian suite tách riêng với độ trễ'
        lines.append('| '+c+' | '+source+' |')
lines+=['',
        '- A: 1438×150; B: 1437×144; C1: 1438×236; C2: 1438×324. 5751 vector hợp lệ/5752 trạng thái; 1437/1438 ảnh đủ bộ (99,93046%). HF00209 thiếu B, không zero-fill.',
        '- SQLite: 27 bảng, 407 Persons có nguồn; 20.000 cặp hiệu chuẩn bốn bộ/80.000 distances; 35.900 dòng full ranking đối chiếu exact. Lịch sử riêng bốn bộ chỉ có 6 runs/125 result rows.',
        '- CFD00001→CFD00038: d̃A=0.687950108869975; d̃B=0.6459342263381953; d̃C1=0.23973159331544458; d̃C2=0.5795698891079936; D=0.5382964544079022. Tất cả khớp SQLite.',
        '- 260 test Python phân biệt PASS qua hai môi trường; hai skip được chạy bù, sáu test UniFace chạy lặp không được cộng thêm. Browser groups là phạm vi khác, không cộng với Python test count.',
        '- Benchmark read-only: load+validate SQLite 1 warm-up +5 lượt, median 624,306 ms; warm query đủ năm mode×Top-5 2 warm-up +10 lượt, median 15,893 ms. Không phải độ trễ import đầu-cuối; có tải khác chạy đồng thời.',
        '', '## 4. Hình đã sử dụng','',
        '| Chú thích | File nguồn | SHA-256 |','|---|---|---|']
for block in blocks:
    if block['type']=='figure':
        path=ROOT/block['path']
        lines.append('| '+block['caption'].replace('|','/')+' | `'+block['path']+'` | `'+sha(path)+'` |')
lines+=['','Các ảnh chân dung đều lấy từ dataset/evidence có sẵn của dự án. Không sinh ảnh chân dung hoặc dùng ảnh ngoài không rõ quyền. Sơ đồ khối/ERD được ghi là sơ đồ nguyên lý; đồ thị vector, masks, ROI và Top-5 là kết quả thực nghiệm/biểu diễn trực tiếp của artifact thật.',
        '', '## 5. Những kết luận chưa đủ bằng chứng và điểm nhóm cần xác minh','',
        '- Chưa có ground truth đầy đủ để tính Precision@5/Recall@5/mAP/Hit@5 hoặc xác nhận độ chính xác nhận diện danh tính.',
        '- ROI C1 v0.4 vẫn provisional về giải phẫu; một số mapping/endpoint A chưa xác minh hoàn toàn; crop C2 là quy ước đã khóa.',
        '- 407 Persons thuộc metadata nguồn CFD không chứng minh 1135 danh tính; 728 ảnh HF chưa có person_id đáng tin cậy hoặc xác nhận không trùng người.',
        '- Tiền xử lý alignment lịch sử, tuổi 18–60, góc dưới 5°, “PNG chất lượng95” chưa có provenance đủ; số đo mắt khác nhau được ghi rõ thay vì sửa số cũ.',
        '- External query được kiểm bằng ảnh gallery mã hóa lại/crop lại; chưa có thử nghiệm relevance có nhãn trên ảnh hoàn toàn mới ngoài dataset. Manual crop không chứng nhận alignment lịch sử.',
        '- Độ trễ riêng A/B/C1/C2 và tổng import đầu-cuối chưa đo theo giao thức benchmark. Benchmark SQL/ranking không thay thế các số đo này.',
        '', '## 6. Kiểm Word/PDF và trình bày','',
        f'- Tổng số trang PDF cuối: **{layout["page_count"]}**. Không có trang trắng vô cớ theo kiểm tự động và review trực quan.',
        '- Từng trang được raster hóa tại reports/_build/rendered_pages/ và kiểm bởi các lượt review được ghi trong visual_review.json.',
        '- Đã kiểm caption/hình, bảng, công thức, page breaks, heading cuối trang, mục lục và số trang; đối chiếu văn bản Word/PDF cùng dữ liệu nguồn.',
        '- Bố cục dùng khổ A4, lề bản gốc; nội dung mới chủ yếu Times New Roman13pt, cấp Heading1/2/3; bảng/caption/SQL nhỏ hơn để bảo đảm khả năng đọc.',
        '- Chỉnh bố cục tối thiểu ở phần cũ: giữ hàng bảng nguyên vẹn, lặp tiêu đề bảng; chuyển hai panel landmarks nổi thành ảnh trong luồng văn bản và bỏ các đoạn trắng dành chỗ để tránh ảnh bị cắt/chồng chữ. Không thay nội dung ảnh hoặc công thức.',
        '- Chi tiết bộ render, các lỗi đã sửa và kết quả kiểm TOC nằm trong render_validation.json. Không suy ra chất lượng học thuật từ việc bộ chuyển đổi chạy thành công.',
        '', '## 7. File bàn giao','',
        f'- [{name}.docx]({name}.docx)',f'- [{name}.pdf]({name}.pdf)',
        '- [REPORT_COMPLETION_AUDIT.md](REPORT_COMPLETION_AUDIT.md)',
        '- reports/assets/: hình phục vụ báo cáo; reports/_build/: nội dung có cấu trúc, hash, SQL, benchmark, kiểm toàn vẹn và ảnh render phục vụ tái kiểm.',
        '', '| Tệp cuối | SHA-256 |','|---|---|']
for ext in ['docx','pdf']:
    path=R/(name+'.'+ext);lines.append(f'| `{path.name}` | `{sha(path)}` |')
(R/'REPORT_COMPLETION_AUDIT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('Wrote final completion audit.')
