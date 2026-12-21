"""Trace each requested report section to immutable repository evidence."""
from pathlib import Path
import json
import hashlib

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'reports/_build'
features=json.loads((OUT/'features_evidence.json').read_text(encoding='utf8'))
database=json.loads((OUT/'database_fusion_evidence.json').read_text(encoding='utf8'))
web=json.loads((OUT/'web_evidence.json').read_text(encoding='utf8'))
tests=json.loads((OUT/'test_independence_audit.json').read_text(encoding='utf8'))

columns=['Mục mới','Yêu cầu','Nguồn thực tế','Evidence','Trạng thái']
rows=[]
def row(section,requirement,sources,evidence,status='Đã đối chiếu; nội dung đã chuẩn bị'):
    for name in sources:
        if not (ROOT/name).is_file():raise FileNotFoundError(name)
    rows.append([section,requirement,'; '.join(sources),evidence,status])

row('3.1. Môi trường và công nghệ','Yêu cầu 3: triển khai thật và phiên bản có nguồn',
    ['.venv311/pyvenv.cfg','.venv-uniface/pyvenv.cfg','features/A_geometry/src/geometry_features.py','app/server.py','reports/_build/features_evidence.json'],
    'Hai interpreter Python3.11.9; NumPy2.4.6; OpenCV package5.1.0.95/runtime5.1.0; MediaPipe1.2.3; UniFace4.3.0/ONNXRuntime1.32.0; SQLite3.45.1; phiên bản xác minh độc lập trong features_evidence.versions.')
row('3.2. Kiến trúc trích xuất','Yêu cầu 3: pipeline và I/O các bộ A/B/C1/C2',
    ['features/A_geometry/src/report_v2.py','features/B_color/src/report_v2.py','features/C1_lbp/src/full_v04.py','features/C2_hog/src/root_hog.py','database/four_feature.py'],
    'Input ảnh256×256; nhánh150/144/236/324; stats/calibration có version; sơ đồ nguyên lý từ source, không gán là output thực nghiệm.')
row('3.3. A150','Yêu cầu 3: trích hình học, normalization và ví dụ vector',
    ['docs/audits/AB_V2_IMPLEMENTATION_REPORT.md','docs/audits/A150_FORMULA_VERIFICATION.md','features/A_geometry/src/geometry_features.py','outputs/A_geometry/features_report_v2/features_A_normalized.npy','outputs/A_geometry/features_report_v2/normalization_stats.npz','outputs/A_geometry/landmarks_478/cfd_final_00001_478.png','outputs/A_geometry/landmarks_68/cfd_final_00001_68.png'],
    '1438×150;478→68,136tọa độ+14đặc trưng; bảng mẫuCFD00001 có index0-based; hash/source_unchanged trong features_evidence.',
    'Đã đối chiếu số học; mapping/endpoint còn UNVERIFIED, nêu ở4.8.5')
row('3.4. B144','Yêu cầu 3: màu da/tóc và hai stage normalization',
    ['docs/audits/B144_FORMULA_VERIFICATION.md','features/B_color/src/color_features.py','features/B_color/src/report_v2.py','outputs/B_color/color_features_report_v2/features_B_raw.npy','outputs/B_color/color_features_report_v2/features_B_after_moments.npy','outputs/B_color/color_features_report_v2/features_B_normalized.npy','outputs/B_color/color_features_report_v2/manifest.csv'],
    '1437×144; da/tóc mỗi vùng48HSV+12Lab+12Hue; raw/after_moments/final mẫuCFD00001;HF00209 tóc0<100 và missing_B; không zero-fill.')
row('3.5. C1 LBP236','Yêu cầu 3: ROI/LBP/histogram/độ đo',
    ['docs/C1_FULL_IMPLEMENTATION_REPORT.md','docs/audits/C1_FULL_NUMERICAL_VERIFICATION.md','docs/C1_lbp_236_feature_spec.md','outputs/C1_lbp/roi_remediation_v0_4/candidate_contract_v0_4.json','features/C1_lbp/src/lbp236.py','outputs/C1_lbp/full_v04/features_C1.npy','outputs/C1_lbp/full_v04/counts.npy'],
    '1438×236;4×59;P8,R2;L1vùng; counts tái lập chính xác; hìnhROI và histogram trực tiếp từ artifact.',
    'Đã đối chiếu hình học/số học; anatomyPROVISIONAL được công khai')
row('3.6. C2 Root-HOG324','Yêu cầu 3: crop/cell/block/Root/L2 và output thật',
    ['docs/C2_FULL_IMPLEMENTATION_REPORT.md','docs/C2_ROOT_HOG_324_SPEC.md','docs/audits/C2_NUMERICAL_VERIFICATION.md','features/C2_hog/src/root_hog.py','outputs/C2_hog/full_v1/features_C2.npy','outputs/C2_hog/full_v1/hand_calculation.json','outputs/C2_hog/evidence/cfd_final_00001_pipeline.png'],
    '1438×324;ROI160×192;4×4cell40×48;9block×36; gradient4/2 và vote4.472135955 tại pixel mẫu; re-extract mẫu khớp bitwise.')
row('3.7. Thống kê toàn kho','Yêu cầu 3: số vector, thiếu dữ liệu, tổng chiều',
    ['reports/_build/features_evidence.json','reports/_build/database_fusion_evidence.json','outputs/A_geometry/features_report_v2/metadata.csv','outputs/B_color/color_features_report_v2/manifest.csv','outputs/C1_lbp/full_v04/feature_rows.csv','outputs/C2_hog/full_v1/feature_rows.csv'],
    '1438ảnh;A1438/B1437/C11438/C21438;5751valid/5752states;1437đủ4;854tổng chiều không dùng Euclid trực tiếp trên vector ghép.')
row('3.8. Thiết kế SQLite và ERD','Yêu cầu 3: quản trị đặc trưng bằng CSDL thật',
    ['database/schema.sql','database/migrations/001_four_features_v1.sql','database/four_feature.py','database/FOUR_FEATURE_INTEGRATION_REPORT.md','reports/_build/database_fusion_evidence.json'],
    f"SQLite introspection {database['table_count']}bảng; PK/FK lấy từ schema; schema đủ trong database_fusion_evidence.schema; BLOB<f8/metadata/hash/version; ERD4khung theo bảng thật.")
row('3.9. Nhập/quản trị dữ liệu và SQL','Yêu cầu 3: INSERT/SELECT/validation/backup/restore',
    ['database/store.py','database/four_feature.py','reports/_build/database_fusion_evidence.json'],
    'SQL đã chạy mode=ro: image_by_id,vector_payload,image_vector_join,missing,history,fusion_top5; insert/codec/transaction từ source; kiểm SQL có kết quả cụ thể.')
row('3.10. Kiểm thử CSDL','Yêu cầu 3: tính toàn vẹn dữ liệu và bảo toàn ranking',
    ['database/four_feature_v1/evidence/verification.json','database/four_feature_v1/evidence/vector_roundtrip.csv','database/four_feature_v1/evidence/full_ranking_comparison.csv','docs/audits/FOUR_FEATURE_DATABASE_VERIFICATION.md','reports/_build/database_fusion_evidence.json'],
    '5751vector IEEEround-trip;5752states;20000cặp/80000component;35900rankingrows; backup/restore integrityok và0FKviolations; history thật6runs/125Top5rows.')
row('4.1. Mục tiêu và yêu cầu','Yêu cầu 4: nhận ảnh, trả5ảnh tương đồng theo khoảng cách tăng',
    ['app/server.py','app/external.py','app/README.md','reports/_build/web_intro_blocks.json'],
    'Gallery/external tách đường vào;top_kUI5/API1–20;pool1437;selfgalleryID/externalfinalPNGhash;không đồng nhất similarity với identity.')
row('4.2. Kiến trúc và quy trình ảnh mới','Yêu cầu4a: ít nhất2sơ đồ và bảng I/O từng module',
    ['app/server.py','app/external.py','app/external_worker.py','app/external_config.py','app/static/app.js','app/static/crop.js','reports/_build/web_intro_blocks.json'],
    'Hình4.1kiếntrúc/Hình4.2luồngimport;Bảng4.1gồm14module có input/output/dtype/dimension/code;nhánh crop/noFace/multiFace/missing/versionerror;alignment_appliedFalse.')
row('4.3. Độ đo và Fusion','Yêu cầu4b: độ đo đúng công thức nền tảng',
    ['retrieval/fusion_four.py','retrieval/search_fusion.py','outputs/retrieval/fusion_ab_c1_c2_v1/calibration/median_params.json','docs/audits/FUSION_AB_C1_C2_NUMERICAL_VERIFICATION.md','reports/_build/fusion_blocks.json'],
    'EuclidA/B/C2;0.5Chi-squareC1;epsilon1e-8;d/(median+epsilon);4weights0.25làEXPERIMENTAL_EQUAL_WEIGHTS,không tối ưu theoTop5.')
row('4.4. Ví dụ tính trung gian','Yêu cầu4b: vector/4raw/4normalized/D/Top5 thật',
    ['reports/_build/database_fusion_evidence.json','reports/_build/features_evidence.json','reports/_build/fusion_blocks.json'],
    'QueryCFD00001,candidateCFD00038;dA11.311268707635,dB6.985326867075,dC1.073167494091,dC2.126457115553; normalized.687950108870/.645934226338/.239731593315/.579569889108;D.538296454408;SQLTop5recomputed_exact.')
row('4.5. Năm phương pháp truy vấn','Yêu cầu4b/4c: ảnh so sánhTop5và giải thích đặc trưng',
    ['outputs/retrieval/fusion_ab_c1_c2_v1/queries/cfd_final_00001/comparison.png','reports/_build/fusion_blocks.json'],
    'Comparison PNG thật5chếđộA/B/C1/C2/Fusion;giải thích hình học/màu/texture/hướngbiên;không suy Fusion chính xác hơn từ trực quan.')
row('4.6. Query ảnh ngoài','Yêu cầu4a/4b: import/crop/extract/Top5và screenshot thật',
    ['docs/EXTERNAL_IMAGE_SEARCH_IMPLEMENTATION_REPORT.md','app/EXTERNAL_IMAGE_DEMO.md','app/evidence/external_v1/browser_query_result.json','app/evidence/external_v1/numerical_verification.json','reports/_build/captured_external_state.json','reports/_build/web_evaluation_blocks.json'],
    'Hình4.5–4.9:page/import/crop/preview/extracting/Top5;crop13,6,221;pixelSHAkhớpworker;2fixture reencoded/recropcùngảnhgallery;chưa có ảnh ngoài tự nhiên hoàn toàn mới.',
    'Pipeline đã kiểm chứng; chất lượng trên truly unseen natural query chưa được đo')
row('4.7. Kết quả kiểm thử','Yêu cầu4c: test thật,độc lập,không cộnglặp',
    ['app/evidence/external_v1/regression_tests.json','app/evidence/external_v1/app_final_tests.json','app/evidence/external_v1/tests_tests.log','app/evidence/external_v1/database_tests_tests.log','app/evidence/external_v1/app_tests_tests.log','app/evidence/external_v1/uniface_tests.log','reports/_build/test_independence_audit.json'],
    f"Đếm fulltestID từlog:{tests['tests']['unique_ids']}base+{tests['database']['unique_ids']}SQL+{tests['app_final']['unique_ids']}app={tests['unique_passed']}uniquePASS;8UniFaceIDtrùngbase,2bùskip+6repeat;không cộngmốccũ190;browser8+8nhómriêng.")
row('4.8. Đánh giá kết quả','Yêu cầu4c: nhận xét khoa học,bao phủ/chất lượng/hiệu năng/giới hạn',
    ['reports/_build/web_evaluation_blocks.json','reports/_build/features_evidence.json','reports/_build/database_fusion_evidence.json','reports/_build/web_evidence.json'],
    'Có đủ4.8.1–4.8.6;tách tínhđúngkỹthuật khỏi chấtlượngidentity;benchmarkSQLriêng,unmeasuredextractors ghi chưađo;ưuđiểm/hạnchế5bộ.')
row('4.8.1. Tính đúng đắn','Yêu cầu4c: dimension/normalization/distance/parity/round-trip',
    ['app/evidence/external_v1/numerical_verification.json','database/four_feature_v1/evidence/vector_roundtrip.csv','database/four_feature_v1/evidence/full_ranking_comparison.csv'],
    'ExternaloracleA/B/C1maxabs0,C21.388e-17;C1L1vùng;5751BLOBbytesexact;35900rankingrowsexact;không thay kiểmgiảiphẫu.')
row('4.8.2. Độ bao phủ','Yêu cầu4c:1437/1438vàmissingpolicy',
    ['outputs/B_color/color_features_report_v2/manifest.csv','app/external.py','reports/_build/database_fusion_evidence.json'],
    '1437/1438=99.93046%;HF00209missingBhair0<100;khôngzero/reweight;Webchưapartialresults.')
row('4.8.3. Kết quả truy hồi','Yêu cầu4c: so sánhA/B/C1/C2/FusionvàGT',
    ['reports/_build/fusion_blocks.json','reports/_build/web_evaluation_blocks.json','outputs/retrieval/fusion_ab_c1_c2_v1/queries/cfd_final_00001/comparison.png'],
    'Bảng4.8ưu/hạnchế5phươngpháp;nhậnxét định tính có giới hạn;khôngPrecision@5/Recall@5/mAP/Hit@5khi thiếuGT.',
    'Đã đánh giá cơ chế/ví dụ; chất lượng retrieval/identity chưa đủ ground truth')
row('4.8.4. Hiệu năng','Yêu cầu4c: timingcókiểmsoát hoặc chưađo',
    ['reports/_build/database_fusion_evidence.json','reports/_build/benchmark_environment.json','app/evidence/external_v1/regression_tests.json','reports/_build/web_evaluation_blocks.json'],
    'BenchmarkreadonlySQLite:load1warmup+5runs,median0.6243063s;cachedquery2warmups+10runs,median0.01589325s;CPU/env và giới hạn đồng thời có ghi. A/B/C1/C2/tổngexternalchưađo;khôngđổisuitetime thànhlatency.',
    'Đã tích hợp benchmark SQLite vào 4.8.4; extractor và pipeline import chưa đo riêng')
row('4.8.5. Hạn chế/cần xác minh','Yêu cầu4c: khôngbịaGT/anatomy/personcounts/alignment',
    ['docs/audits/A_MAPPING_FINAL_REVIEW.md','docs/audits/DATASET_FINAL_REVIEW.md','docs/C1_FULL_IMPLEMENTATION_REPORT.md','docs/C2_ROOT_HOG_324_SPEC.md','reports/_build/web_evaluation_blocks.json'],
    'AendpointUNVERIFIED;C1anatomyPROVISIONAL;C2lockedcrop;manualalignmentunknown;HF00209missingB;HF333/HF561mặtphụ;HF722chekhuất;407CFDPersons≠1135identityverified;chưaunseenqueryGT.')
row('4.8.6. Hướng phát triển','Yêu cầu4c: đề xuất phù hợp,khôngmôtảnhưđãtriểnkhai',
    ['reports/_build/web_evaluation_blocks.json','app/README.md'],
    'Hoàn thiệnGT/protocolretrieval,reviewmapping/ROI,alignmentảnhngoài,ổnđịnhpipeline,benchmark,càiđặt;thayversiontrongtươnglaicótruyvết.')
row('4.9. Kết luận','Yêu cầu4: tổng hợp phạmviđạt và giới hạn',
    ['reports/_build/web_evaluation_blocks.json','reports/_build/features_evidence.json','reports/_build/database_fusion_evidence.json','reports/_build/web_evidence.json'],
    'Bốnextractor/SQLite/gallery/externalTop5/kiểmthửđãcó;tách điềuđãtriểnkhai,đãkiểmvàchưachứngminh.')

mapping={'columns':columns,'rows':rows,'row_count':len(rows),
         'scope':'Source/content audit mapping; Word/PDF export and page-by-page review are recorded separately by the root agent.',
         'test_independence_evidence':'reports/_build/test_independence_audit.json',
         'source_audit_artifacts':[{ 'path':str(p.relative_to(ROOT)).replace('\\','/'),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [OUT/'features_evidence.json',OUT/'database_fusion_evidence.json',OUT/'web_evidence.json',OUT/'test_independence_audit.json']]}
readable_evidence=[
'Hai interpreter Python 3.11.9; NumPy 2.4.6; OpenCV package 5.1.0.95/runtime 5.1.0; MediaPipe 1.2.3; UniFace 4.3.0/ONNXRuntime 1.32.0; SQLite 3.45.1. Phiên bản được kiểm độc lập và lưu trong features_evidence.versions.',
'Ảnh 256×256 đi qua bốn nhánh 150/144/236/324 chiều; stats, artifact và calibration có version. Sơ đồ được ghi là sơ đồ nguyên lý, không gán thành output thực nghiệm.',
'1438 vector 150 chiều; 478→68 điểm, 136 tọa độ và 14 đặc trưng; bảng mẫu CFD00001 có chỉ số 0-based. Artifact, hình landmarks và hash nguồn được giữ nguyên.',
'1437 vector 144 chiều; da/tóc mỗi vùng 48 HSV + 12 Lab + 12 Hue. Mẫu CFD00001 có raw/after_moments/final; HF00209 thiếu B vì tóc 0<100 pixel. Không zero-fill.',
'1438 vector 236 chiều, bố cục 4×59, P=8/R=2 và L1 riêng từng vùng. Counts được tái lập chính xác; hình polygon và histogram lấy từ artifact. ROI còn anatomy provisional.',
'1438 vector 324 chiều; ROI 160×192, 4×4 cell 40×48, 9 block ×36. Ví dụ gradient 4/2 và vote 4,472135955 tại pixel mẫu; re-extract mẫu khớp bitwise.',
'1438 ảnh; A=1438, B=1437, C1=1438, C2=1438; tổng 5751 vector hợp lệ trên 5752 trạng thái; 1437 ảnh đủ bốn bộ. 854 là tổng chiều, không tính Euclid trực tiếp trên vector ghép.',
f"SQLite introspection xác nhận {database['table_count']} bảng; PK/FK lấy từ schema thật. BLOB float64 little-endian kèm metadata/hash/version; ERD bốn khung theo đúng bảng và quan hệ.",
'Các SQL image_by_id, vector_payload, image_vector_join, missing, history, fusion_top5 đã chạy trên kết nối chỉ đọc và có kết quả cụ thể. Quy trình INSERT/codec/transaction đối chiếu source.',
'5751 vector IEEE byte round-trip; 5752 trạng thái; 20000 cặp và 80000 khoảng cách calibration; 35900 dòng thứ hạng khớp. Backup/restore integrity=ok, không vi phạm FK. Lịch sử thật gồm 6 runs và 125 dòng Top-5.',
'Phân biệt gallery/external; UI Top-5 và API Top-K 1–20; pool 1437 ảnh; loại self theo ID gallery hoặc hash PNG cuối của external. Kết quả tương đồng không đồng nghĩa định danh.',
'Hai sơ đồ kiến trúc và luồng import; bảng 14 module có input/output, dtype, dimension và code. Có nhánh crop lỗi, không/nhiều mặt, thiếu đặc trưng, sai version. alignment_applied=False.',
'Euclid A/B/C2; Chi-square C1 có hệ số 0,5; epsilon 10⁻⁸; d/(median+epsilon). Bốn trọng số 0,25 là cấu hình thử nghiệm, không tối ưu theo Top-5.',
'Query CFD00001, candidate CFD00038; bốn khoảng cách thô và chuẩn hóa được tính lại từ SQLite; D=0,538296454408. Có mẫu vector theo chỉ số, histogram L1, Root-HOG và Top-5 thật.',
'Comparison PNG thật chứa A-only, B-only, C1-only, C2-only và Fusion Top-5. Giải thích khác biệt theo từng đặc trưng; không suy Fusion chính xác hơn từ quan sát trực quan.',
'Ảnh chụp thật thể hiện trang/import/crop/preview/extracting/Top-5; crop x=13,y=6,size=221; pixel hash khớp worker. Hai fixture đều dẫn xuất từ gallery; chưa có query ngoài tự nhiên hoàn toàn mới.',
'Đếm full test ID từ log: 196 base + 36 SQL + 28 app = 260 test phân biệt đã PASS khi hợp nhất hai môi trường. Tám UniFace ID trùng base, gồm hai test bù skip và sáu lần PASS lặp. Không cộng mốc cũ 190; browser ghi riêng 8+8 nhóm.',
'Có đủ mục 4.8.1–4.8.6; tách tính đúng kỹ thuật khỏi chất lượng truy hồi/identity. Có benchmark SQLite riêng, các phần chưa đo được ghi rõ và có bảng ưu điểm/hạn chế.',
'Oracle external A/B/C1 maxabs=0; C2 maxabs=1,388×10⁻¹⁷; C1 có L1 theo vùng. 5751 BLOB giữ đúng bytes, 35900 dòng ranking khớp; kiểm số học không thay kiểm giải phẫu.',
'1437/1438 ảnh đủ bốn bộ, đạt 99,93046%; HF00209 thiếu B do tóc 0<100 pixel. Không zero-fill/reweight; Web App chưa hỗ trợ partial results.',
'Bảng ưu điểm/hạn chế cho năm phương pháp; nhận xét định tính gắn với ví dụ. Không tính Precision@5, Recall@5, mAP hoặc Hit@5 khi thiếu ground truth.',
'Đo SQLite chỉ đọc: load+validate 1 warm-up/5 lần, median 624,306 ms; query có cache 2 warm-up/10 lần, median 15,893 ms cho đủ năm mode × Top-5. Ghi CPU/RAM và tải đồng thời; A/B/C1/C2 và import đầu-cuối chưa đo riêng.',
'Mapping A/endpoint còn UNVERIFIED; C1 anatomy PROVISIONAL; C2 crop khóa; alignment manual chưa xác minh. HF00209 thiếu B, HF333/HF561 có mặt phụ, HF722 che khuất. 407 Persons không chứng minh 1135 danh tính; thiếu ground truth.',
'Đề xuất hoàn thiện ground truth/giao thức retrieval, review mapping/ROI, alignment ảnh ngoài, độ ổn định, benchmark và tài liệu cài đặt. Thay đổi tương lai cần version mới và truy vết; không trình bày như đã triển khai.',
'Tổng hợp bốn extractor, SQLite, gallery/external Top-5 và kiểm thử; phân biệt điều đã triển khai, đã kiểm chứng và chưa đủ bằng chứng.'
]
assert len(readable_evidence)==len(rows)
for r,readable in zip(rows,readable_evidence):r[3]=readable
(OUT/'source_mapping.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'rows':len(rows),'test_unique_passed':tests['unique_passed'],'all_sources_exist':True}))
