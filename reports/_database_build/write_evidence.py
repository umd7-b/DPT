from pathlib import Path
import json, hashlib, sqlite3, re
from contextlib import closing
ROOT=Path(__file__).resolve().parents[2];BUILD=ROOT/'reports/_database_build'
load=lambda n:json.loads((BUILD/n).read_text('utf8'))
A=load('audit_live.json');S=load('summary_live.json');I=load('schema_inventory_live.json');SQL=load('sql_examples_live.json');P=load('preservation_live.json')
out=[]
def p(t):out.append(t)
def tab(heads,rows):
    out.append('| '+' | '.join(heads)+' |\n| '+' | '.join(['---']*len(heads))+' |\n'+'\n'.join('| '+' | '.join(str(v).replace('|','\\|').replace('\n','<br>') for v in r)+' |' for r in rows))
def code(t,lang='sql'):out.append('```'+lang+'\n'+t+'\n```')
p('# BẢNG KIỂM CHỨNG BÁO CÁO CƠ SỞ DỮ LIỆU')
p('Ngày kiểm tra: **26/11/2026, Asia/Saigon**. Tài liệu này đi kèm `DATABASE_REPORT.md`, `DATABASE_REPORT.docx` và `DATABASE_REPORT.pdf`. Phạm vi là kiểm tra chỉ đọc trên database đã nghiệm thu và tạo mới các tài liệu trong `reports/`. Không chạy import, migration, extractor, calibration hay verifier ghi evidence cũ.')
p('## 1. Phương pháp, kết nối và nguồn trực tiếp')
p('Script `reports/_database_build/audit_database.py` dùng `database.store.connect(..., readonly=True)` tương ứng URI `mode=ro`; đặt thêm `PRAGMA query_only=ON`, `foreign_keys=ON`. Những câu SELECT định dạng lại trong chương được chạy lại trong `write_chapter.py` bằng `mode=ro` và đối chiếu đầy đủ kết quả với JSON. Mọi phép tính parity dùng `persist=False`. Chỉ các file tài liệu/bằng chứng mới trong `reports/` được ghi.')
code("sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)\nconnection.execute('PRAGMA query_only=ON')\nconnection.execute('PRAGMA foreign_keys=ON')",'python')
tab(['Nguồn','SHA-256','Mục đích'],[
['C:/Users/USER/Downloads/csdldpt.pdf',A['pdf_sha256'],'Đọc trực tiếp 18 trang; §1.3 ở trang vật lý 5, §2.5 ở trang 16–18.'],
['report/Báo Cáo.docx',A['word_source']['sha256'],'Đọc 172 đoạn và cấu hình trang; không sửa bản gốc.'],
['DB bốn bộ',A['database_sha256'],'Database 27 bảng đang được ứng dụng đọc.'],
['DB nguồn metadata mắt',A['source_database_sha256'],'Đối chiếu 19 bảng nguồn.']])
p('Báo cáo Word độc lập dùng A4, lề trái 3 cm, phải/trên/dưới 2 cm, gần với bản khung gốc (trái khoảng 2,997 cm, phải/trên/dưới khoảng 2,007 cm). Body Times New Roman 13 pt; bảng 10,5 pt; code Consolas 9,3 pt; hình PNG 360 dpi kèm SVG. Word gốc có heading Calibri, còn chương độc lập dùng Times New Roman theo yêu cầu đầu ra.')
p('## 2. Toàn bộ bảng và metadata schema')
p('Nguồn mới: `schema_inventory_live.json`, `source_schema_live.json`, `schema_added_objects.json`. Mỗi bảng có DDL gốc, `PRAGMA table_info`, `foreign_key_list`, `index_list`, `index_info` và số dòng. UNIQUE/PK autoindex được giữ trong inventory; CHECK và trigger body được đọc từ DDL, không suy đoán từ table_info.')
tab(['Bảng','Số dòng','PK','Bảng cha qua FK'],[[n,t['count'],', '.join(c['name'] for c in sorted(t['columns'],key=lambda c:c['pk']) if c['pk']),', '.join(dict.fromkeys(f['table'] for f in t['foreign_keys'])) or 'Không có'] for n,t in I['tables'].items()])
tab(['Phép kiểm','Kết quả mới','Nguồn'],[
['Số bảng DB nguồn / mới','19 / 27','sqlite_master'],['Schema gốc / metadata mắt / bốn bộ','16 / 3 / 8','DDL gốc, eye_metadata_extension.sql và so sánh đối tượng mới'],
['Mở rộng so với nguồn','8 bảng, 3 explicit index, 1 trigger, 1 view',json.dumps(A['added_objects'])],
['Tổng explicit indexes / triggers / views','4 / 2 / 3','sqlite_master; không tính autoindex'],['PRAGMA user_version','1','Inventory hai DB'],
['Extension version','FOUR_FEATURE_SQLITE_v1','FourFeatureMigrations.extension_version']])
code("SELECT type,name,tbl_name,sql FROM sqlite_master\nWHERE name NOT LIKE 'sqlite_%' ORDER BY type,name;\nPRAGMA table_info('FeatureVectors');\nPRAGMA foreign_key_list('FeatureVectors');\nPRAGMA index_list('FeatureVectors');")
p('Các câu metadata ở trên được thực thi trong script audit dưới dạng lặp cho từng bảng và từng index. FK ghép phải nhóm theo `id` và sắp theo `seq` của PRAGMA; không coi từng hàng PRAGMA là một FK độc lập. Ví dụ FeatureVectors có FK hai cột đến Images và FK ba cột đến FeatureVersions; RunComponents có ba FK ghép.')
p('## 3. Các số liệu lưu trữ đã xác minh')
metrics=[
('Ảnh',1438,'SELECT count(*) FROM Images;'),('Persons records',407,'SELECT count(*) FROM Persons;'),
('Tọa độ mắt records',1441,'SELECT count(*) FROM EyeCoordinates;'),('Ảnh có phép đo mắt',1438,'SELECT count(DISTINCT image_id) FROM EyeCoordinates;'),
('Vai trò audit','1441 records / 1438 ảnh',"SELECT coordinate_role,count(*),count(DISTINCT image_id) FROM EyeCoordinates GROUP BY coordinate_role;"),
('Ảnh person_id NULL',728,'SELECT count(*) FROM Images WHERE person_id IS NULL;'),
('Tổng feature status records',5752,'SELECT count(*) FROM FeatureVectors;'),('Tổng vector valid',5751,"SELECT count(*) FROM FeatureVectors WHERE status='valid';"),
('Ảnh đủ bốn vector',1437,"SELECT count(*) FROM (SELECT image_id FROM FeatureVectors WHERE status='valid' GROUP BY image_id HAVING count(DISTINCT feature_version)=4);"),
('Feature versions',4,'SELECT count(*) FROM FeatureVersions;'),('Bản ghi normalization',3,'SELECT count(*) FROM NormalizationStages;'),
('FourFeatureRuns',6,'SELECT count(*) FROM FourFeatureRuns;'),('FourFeatureRunComponents',24,'SELECT count(*) FROM FourFeatureRunComponents;'),
('FourFeatureResults',125,'SELECT count(*) FROM FourFeatureResults;'),('VectorBindings',5751,'SELECT count(*) FROM FourFeatureVectorBindings;'),
('Calibrations',2,'SELECT count(*) FROM Calibrations;'),('Tổng cặp mọi calibration',40000,'SELECT count(*) FROM CalibrationPairs;'),
('Tổng khoảng cách mọi calibration',120000,'SELECT count(*) FROM CalibrationPairDistances;')]
with closing(sqlite3.connect((ROOT/'database/four_feature_v1/data/portrait_four_features_v1.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)) as c:
    c.execute('PRAGMA query_only=ON')
    checked=[]
    for title,expected,q in metrics:
        rows=c.execute(q).fetchall()
        if isinstance(expected,int):assert rows[0][0]==expected
        checked.append(dict(metric=title,expected=expected,sql=q,rows=rows))
    (BUILD/'metrics_selects_live.json').write_text(json.dumps(checked,ensure_ascii=False,indent=2),encoding='utf8')
tab(['Số liệu','Kết quả','SQL đã thực hiện'],[[title,expected,'`'+q+'`'] for title,expected,q in metrics])
tab(['Bộ','Valid','Missing','Version','Dimension / dtype'],[[r['feature_name'],r['record_count'] if r['status']=='valid' else 0,r['record_count'] if r['status']=='missing' else 0,r['feature_version'],{'A':'150','B':'144','C1':'236','C2':'324'}[r['feature_name']]+' / <f8'] for r in S['coverage']])
p('Coverage lấy từ `SELECT * FROM FourFeatureCoverage ORDER BY feature_name,status`. Tổng A/B/C1/C2 trạng thái lần lượt là 1438/1438/1438/1438; B có một dòng missing. `hf_merged_00209` có `missing_reason=hair:missing_empty(0<100)`, `vector_data=NULL`, `vector_sha256=NULL`, `feature_row_index=NULL`; A/C1/C2 vẫn valid. Các câu SELECT missing đầy đủ nằm ở ví dụ 4. `summary_live.json` còn ghi 710 CFD và 728 HF từ GROUP BY source.')
p('## 4. BLOB: dữ liệu ví dụ và round-trip')
p('Nguồn: `summary_live.json.vector_example`, `blob_select_live.json` và `vector_roundtrip_live.json`. Lấy đủ image_id/version/dimension/dtype/length/hash bằng SELECT; decode qua database.store.decode_vector, encode lại qua encode_vector. Mỗi payload so sánh trực tiếp byte với ma trận nguồn được FourGallery tải theo đúng image_id và source row.')
tab(['Bộ','Byte / shape / dtype','Hash','Năm giá trị đầu (repr float64)'],[[r['feature_name'],f"{r['bytes']} / {r['shape']} / {r['dtype']}",r['sha256'],', '.join(repr(v) for v in r['first_values'])] for r in S['vector_example']])
p('Kết quả mới: **5751/5751 vector byte exact**, không NaN/Inf, khớp dtype/shape/hash và feature_row_index. Đối chiếu thêm 5751 dòng evidence CSV cũ, tất cả `exact_bytes=True`. Bảng trong chương làm gọn giá trị đầu tới 12 chữ số có nghĩa để đọc; JSON giữ nguyên số float64. Không có payload nào được ghi lại vào DB trong bước kiểm tra.')
p('## 5. Calibration và normalization')
tab(['Calibration','Bộ','Median repr / 17 chữ số','Epsilon','pair_count'],[[r['calibration_id'],r['feature_name'],repr(r['median'])+' / '+format(r['median'],'.17g'),r['epsilon'],r['pair_count']] for r in S['calibrations']])
p('Riêng four-way: 20.000 cặp và 80.000 distance rows. `SqlFourGallery/load_calibration` kiểm từng pair identity, candidate order, hash, phiên bản, median, epsilon và từng giá trị distance so với CSV BLOB đã khóa. Đây là nạp/kiểm tra dữ liệu, không tạo mẫu hoặc fit lại calibration. ID `FUSION_AB_C1_C2_v1:frozen_AB_v2_pairs`; epsilon_C1=1e-8; median epsilon=1e-8.')
tab(['Version / stage','Byte NPZ','stats_sha256'],[[r['feature_version']+' / '+r['stage_name'],r['bytes'],r['stats_sha256']] for r in S['normalization']])
p('A/B có ba NPZ BLOB. C1/C2 không có fitted NPZ stage mới; stats_hash là hash định nghĩa normalization/schema, được kiểm tra trực tiếp trong code importer. Không tự thêm các cột mean/std vào schema; các thống kê nằm trong stats_data NPZ.')
p('## 6. Tám ví dụ SQL và kết quả đã chạy')
for q in SQL:
    p('### '+q['title']);code(q['sql'])
    if q['rows']:
        if len(q['rows'][0])>5:
            tab(['Dòng','JSON kết quả'],[[i+1,json.dumps(r,ensure_ascii=False)] for i,r in enumerate(q['rows'])])
        else:
            heads=list(q['rows'][0]);tab(heads,[[r[k] if r[k] is not None else 'NULL' for k in heads] for r in q['rows']])
p('SQL định dạng xuống dòng trong Word/Markdown đã được thực thi lại và assert kết quả bằng đúng JSON của các câu SQL trên. Ví dụ 8 JOIN bốn component nên trả bốn dòng của cùng một ảnh hạng 1; `mode` thuộc Results, `feature_version` thuộc RunComponents. `absent_row` trong ví dụ 4 là nhãn SELECT, không phải giá trị status được lưu.')
p('## 7. Lịch sử và đối chiếu xếp hạng')
tab(['Query','Run ID','Status','Candidate / self / ranked','Result rows'],[[r['query_image_id'],r['run_id'],r['status'],f"{r['candidate_count']} / {r['self_exclusion_count']} / {r['ranked_candidate_count']}",r['result_rows']] for r in S['runs']])
p('Kiểm mới chạy `files.search(..., top_k=2000)` và `four.query(..., top_k=2000, persist=False)` trên cùng sáu query hiện có. Năm query hợp lệ cho 5×1436×5=35.900 dòng; query thiếu B cho 0 result. So sánh toàn bộ result dictionary, gồm ID/rank/raw/normalized/D/score, bằng nhau exact. `query_parity_live.json`: max_error=0. Đây là so sánh SQL/file dùng chung hàm số học, không phải oracle số học độc lập.')
p('Đã đọc trực tiếp 35.900 dòng `full_ranking_comparison.csv`; mọi `all_fields_exact=True`, file_score=sqlite_score và file_D=sqlite_D. CSV round-trip 5751 dòng cũng được đếm và kiểm. **35.900 không phải số dòng đang lưu trong FourFeatureResults**, bảng đó có 125 dòng. Hai nhóm lịch sử A/B cũ giữ 18 RetrievalRuns, 36 QueryVectors và 80 RetrievalResults.')
p('## 8. Tests lịch sử và kiểm tra mới')
tab(['Nội dung','Kết quả','Loại bằng chứng'],[
['tests.log ngày 24/11/2026','176 PASS; 140 regression + 19 DB A/B + 17 DB bốn bộ; 0 skip/fail/error','Đọc và đếm log gốc; không chạy lại suite.'],
['PRAGMA integrity / FK mới','DB chính/nguồn/backup/restore đều ok; 0 vi phạm','Thực hiện chỉ đọc ngày 26/11/2026.'],
['Vector round-trip mới','5751 byte exact','Thực hiện chỉ đọc, so nguồn artifact.'],
['Full ranking mới','35900 rows exact; 6 query, một unavailable','Thực hiện persist=False.'],
['PK/FK/UNIQUE/trigger negative tests','Có tên test và kết quả ok trong log lịch sử','Không ghi dữ liệu sai vào DB nghiệm thu.'],
['Numerical oracle độc lập','Một số sai số scalar khác 0, D tối đa khoảng 4,44e-16','docs/audits/FUSION_AB_C1_C2_NUMERICAL_VERIFICATION.md; không đánh đồng với SQL/file exact.']])
p('## 9. Bảo toàn 19 bảng và backup/restore')
tab(['Bảng nguồn','Số dòng nguồn → mới','Chính sách','Mọi dòng nguồn giữ nguyên'],[[r['table'],f"{r['source_rows']} → {r['current_rows']}",r['policy'],r['exact_preserved']] for r in P])
p('Các tập tuple bản ghi bao gồm BLOB được so sánh đầy đủ. Bảy bảng được phép append-only: FeatureVersions, FeatureVectors, Calibrations, CalibrationComponents, CalibrationCandidates, CalibrationPairs, CalibrationPairDistances. Mười hai bảng còn lại phải bằng hệt tập dòng nguồn. Các schema object nguồn cũng đã được đọc và đối chiếu với inventory cũ trong hồ sơ; báo cáo không ALTER/ghi source.')
tab(['File','Hash file','Hash SQL dump','Integrity / FK / count / query'],[[r['path'],r['sha256'],r['logical_sha256'],f"{r['integrity']} / {len(r['foreign_keys'])} / equal / equal"] for r in A['backups']])
p('DB chính có cùng SQL dump hash: `'+A['logical_sha256']+'`. Kiểm mới so count đủ 27 bảng và full modes của cả sáu query trên mỗi bản. File hash khác nhau giữa DB chính và backup không bị coi nhầm là khác nội dung logic. Không tạo backup/restore mới, không ghi đè snapshot có trước.')
p('## 10. Phạm vi chưa được chứng minh và điểm cần giải trình')
tab(['Nội dung','Kết luận được phép / chưa được phép'],[
['Mô tả ba cột trong PDF','PDF §2.5.1 thực sự viết ba cột riêng; implementation dùng dòng theo feature_version. Có thể giải thích ánh xạ logic nhưng không tuyên bố thiết kế cột vật lý đã trùng PDF hoặc đã được giảng viên chấp thuận.'],
['Tọa độ mắt','1441 phép đo đều audit_remeasurement; không chứng minh alignment gốc.'],
['Persons','407 nhãn nguồn, 728 ảnh person_id NULL; không suy ra tổng danh tính đã xác minh.'],
['Anatomy / dataset compliance','Parity và byte exact không chứng nhận ROI/anatomy, mapping hình minh họa hoặc toàn bộ tiêu chí dataset.'],
['Accuracy','Chưa có relevance ground truth đầy đủ; không kết luận chính xác nhận diện hoặc fusion tốt hơn mọi mode.'],
['Quy mô / concurrency','Chưa có benchmark mở rộng hoặc chứng minh phục vụ nhiều người dùng đồng thời.'],
['Vector index','Chưa có; Python/NumPy quét vector đã nạp, SQL cung cấp dữ liệu.'],
['Ảnh ngoài','Có trong backend hiện hành; upload/vector tạm không thêm gallery SQL. Không dùng hồ sơ gallery-only ngày 24/11 làm bằng chứng cho toàn bộ tính năng mới.'],
['Lịch sử web','persist=False, mode=ro, query_only=ON; 6 run/125 result là snapshot lịch sử có sẵn.'],
['Transaction','Rollback chỉ trong transaction migration; không khẳng định lỗi sau commit có thể rollback, hoặc importer bốn bộ tự xóa mọi file đích khi lỗi.'],
['Backup vận hành','Có snapshot kiểm chứng, chưa có lịch tự động/retention/DR nhiều người dùng.'],
['Chuẩn hóa quan hệ','Phân tích khóa và tách bảng thực tế; chưa chứng minh toàn CSDL đạt 3NF.'],
['Bảo toàn baseline','Kiểm mới 194 tệp được chọn; hồ sơ 17.915 tệp unchanged là kết quả lịch sử, không được ghi thành phép kiểm mới toàn bộ.']])
p('## 11. Nguồn bắt buộc đã đọc')
tab(['File','Byte','SHA-256'],[[path,r['bytes'],r['sha256']] for path,r in A['source_reads'].items()])
p('Toàn văn PDF và Word khung được trích vào `_database_build/original_pdf_text.txt` và `original_word_text.txt` để truy vết. Inventory evidence cũ chỉ khảo sát phần FourFeature; inventory mới bao phủ đủ 27 bảng, mọi index kể cả autoindex, trigger, view và FK. Các tệp script mới tái hiện quá trình tạo tài liệu được giữ tại `_database_build/`; không phải thay đổi code sản phẩm.')
p('## 12. Kiểm tra tài liệu xuất và bảo toàn cuối')
p('PDF được chuyển trực tiếp từ `DATABASE_REPORT.docx` bằng LibreOffice 26.8.3 (Writer PDF Export). Microsoft Word mở/lưu được bản DOCX ở lần thử đầu nhưng treo khi native PDF export; chỉ tiến trình Word do nhiệm vụ này tạo đã được dừng. Không sử dụng native Word export thành công làm bằng chứng. Gói portable được giải nén, không cài đặt hoặc chạy MSI custom actions, từ gói chính thức: https://download.documentfoundation.org/libreoffice/stable/26.8.3/win/x86_64/LibreOffice_26.8.3_Win_x86-64.msi ; SHA-256 `0e6918c273eabbdbbd800ee0dacbbf130a14c13c2e4cec861b06dd59e015bf94`. `renderer/portable_extract_manifest.json` ghi 19.433 file được dựng đủ, 0 missing. Bộ chuyển đổi và các file cài đặt chỉ phục vụ tạo tài liệu; không thay đổi môi trường Python/CV của dự án.')
p('Sau khi xuất và kiểm tra PDF, gói MSI cùng các thư mục payload/portable tạm đã được dọn khỏi thư mục dựng báo cáo để tránh giữ các tệp công cụ dung lượng lớn. Script giải nén và manifest xác minh được giữ lại; nếu cần tái xuất có thể tải đúng gói/hash nêu trên và dựng lại converter. Các bản Markdown, Word, PDF, hình minh họa và kết quả kiểm chứng không bị xóa.')
layout=BUILD/'layout_validation.json'
if layout.exists():
    L=load('layout_validation.json')
    p('Nguồn tự động: `_database_build/layout_validation.json`; render các trang tại `_database_build/pages/`; contact sheets tại `_database_build/review/`.')
    tab(['Chỉ tiêu','Kết quả'],[[k,json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v] for k,v in L.items() if k not in ('page_details','missing_content','word_count')])
else:p('Chờ bước xuất PDF và render; phần này được cập nhật sau kiểm tra bố cục cuối.')
changed=[path for path,h in load('protected_before.json').items() if not Path(path).is_file() or hashlib.sha256(Path(path).read_bytes()).hexdigest()!=h]
assert not changed,changed
final=dict(protected_files=len(load('protected_before.json')),changed=changed,outputs={})
for pth in [ROOT/'reports/DATABASE_REPORT.md',ROOT/'reports/DATABASE_REPORT.docx',ROOT/'reports/DATABASE_REPORT.pdf']:
    if pth.exists():final['outputs'][str(pth.relative_to(ROOT))]=dict(bytes=pth.stat().st_size,sha256=hashlib.sha256(pth.read_bytes()).hexdigest())
(BUILD/'final_preservation.json').write_text(json.dumps(final,ensure_ascii=False,indent=2),encoding='utf8')
p(f'Kiểm SHA-256 cuối: **{final["protected_files"]} tệp được bảo vệ, 0 thay đổi**. Chi tiết trước/sau ở `protected_before.json` và `final_preservation.json`. Tập này gồm DB chính/nguồn/backup/restore, PDF/Word gốc, source và evidence bắt buộc; không bao gồm mọi file ngoài repository và không được dùng để khẳng định đã hash lại toàn bộ dataset trong bước cuối.')
(ROOT/'reports/DATABASE_REPORT_EVIDENCE.md').write_text('\n\n'.join(out)+'\n',encoding='utf8')
print('Evidence report created; protected files unchanged:',final['protected_files'])
