# Kiểm chứng hoàn thiện báo cáo bài tập lớn

- Hoàn tất kiểm tra: 26/11/2026 (Asia/Saigon); đối chiếu nguồn bắt đầu 25/11/2026.
- Kết quả cuối: **61 trang**, đã render toàn bộ và kiểm tra trực quan từng trang.
- Phạm vi: bổ sung Phần 3 và Phần 4 trên bản Word gốc; không sửa thuật toán, mã nguồn ứng dụng hoặc dữ liệu đã nghiệm thu.

## 1. Tài liệu đầu vào và tính bất biến

- Word gốc: `report/Báo Cáo.docx`; SHA-256 `a7d6229607169e294a26d09233660056b1fa0379871cf6ac807d7fef03fa1dce`.
- PDF nền tảng `csdldpt.pdf`; SHA-256 `8d390cbdbf888e0e51870eb2708531598cfdab852a85e87ecdb7a9e8f1d70c80` — khớp giá trị được yêu cầu.
- Trước bước dàn trang, 154 phần tử XML của Phần 1–2 được giữ nguyên hoàn toàn. Sau lưu/render, đối chiếu 116 đoạn/bảng có nội dung: chuỗi văn bản và nội dung bảng trùng nguyên bản.
- Giữ nguyên thông tin giảng viên, ba thành viên, mã sinh viên, toàn bộ công thức kỹ thuật cũ và sáu ảnh gốc. SHA-256 sáu ảnh nguồn đều hiện diện trong DOCX cuối.
- Các thay đổi ở phần đầu: phạm vi trang bìa, câu giới thiệu, bổ sung nội dung yêu cầu 3–4, thay bảng mục lục tĩnh bằng mục lục Word tự động và số trang.
- Các câu cũ chưa được chứng minh hoặc thiếu nhất quán (1135 người, “ba cột”, tiêu chí alignment/PNG/tuổi/tư thế) được giữ và giải thích tại 3.2, 3.7, 4.8.5.

## 2. Nội dung mới và mapping nguồn

| Mục báo cáo mới | Yêu cầu đề bài | Nguồn thực tế | Evidence | Trạng thái |
|---|---|---|---|---|
| 3.1. Môi trường và công nghệ | Yêu cầu 3: triển khai thật và phiên bản có nguồn | .venv311/pyvenv.cfg; .venv-uniface/pyvenv.cfg; features/A_geometry/src/geometry_features.py; app/server.py; reports/_build/features_evidence.json | Hai interpreter Python 3.11.9; NumPy 2.4.6; OpenCV package 5.1.0.95/runtime 5.1.0; MediaPipe 1.2.3; UniFace 4.3.0/ONNXRuntime 1.32.0; SQLite 3.45.1. Phiên bản được kiểm độc lập và lưu trong features_evidence.versions. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 3.2. Kiến trúc trích xuất | Yêu cầu 3: pipeline và I/O các bộ A/B/C1/C2 | features/A_geometry/src/report_v2.py; features/B_color/src/report_v2.py; features/C1_lbp/src/full_v04.py; features/C2_hog/src/root_hog.py; database/four_feature.py | Ảnh 256×256 đi qua bốn nhánh 150/144/236/324 chiều; stats, artifact và calibration có version. Sơ đồ được ghi là sơ đồ nguyên lý, không gán thành output thực nghiệm. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 3.3. A150 | Yêu cầu 3: trích hình học, normalization và ví dụ vector | docs/audits/AB_V2_IMPLEMENTATION_REPORT.md; docs/audits/A150_FORMULA_VERIFICATION.md; features/A_geometry/src/geometry_features.py; outputs/A_geometry/features_report_v2/features_A_normalized.npy; outputs/A_geometry/features_report_v2/normalization_stats.npz; outputs/A_geometry/landmarks_478/cfd_final_00001_478.png; outputs/A_geometry/landmarks_68/cfd_final_00001_68.png | 1438 vector 150 chiều; 478→68 điểm, 136 tọa độ và 14 đặc trưng; bảng mẫu CFD00001 có chỉ số 0-based. Artifact, hình landmarks và hash nguồn được giữ nguyên. | Đã đối chiếu số học; mapping/endpoint còn UNVERIFIED, nêu ở4.8.5 |
| 3.4. B144 | Yêu cầu 3: màu da/tóc và hai stage normalization | docs/audits/B144_FORMULA_VERIFICATION.md; features/B_color/src/color_features.py; features/B_color/src/report_v2.py; outputs/B_color/color_features_report_v2/features_B_raw.npy; outputs/B_color/color_features_report_v2/features_B_after_moments.npy; outputs/B_color/color_features_report_v2/features_B_normalized.npy; outputs/B_color/color_features_report_v2/manifest.csv | 1437 vector 144 chiều; da/tóc mỗi vùng 48 HSV + 12 Lab + 12 Hue. Mẫu CFD00001 có raw/after_moments/final; HF00209 thiếu B vì tóc 0<100 pixel. Không zero-fill. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 3.5. C1 LBP236 | Yêu cầu 3: ROI/LBP/histogram/độ đo | docs/C1_FULL_IMPLEMENTATION_REPORT.md; docs/audits/C1_FULL_NUMERICAL_VERIFICATION.md; docs/C1_lbp_236_feature_spec.md; outputs/C1_lbp/roi_remediation_v0_4/candidate_contract_v0_4.json; features/C1_lbp/src/lbp236.py; outputs/C1_lbp/full_v04/features_C1.npy; outputs/C1_lbp/full_v04/counts.npy | 1438 vector 236 chiều, bố cục 4×59, P=8/R=2 và L1 riêng từng vùng. Counts được tái lập chính xác; hình polygon và histogram lấy từ artifact. ROI còn anatomy provisional. | Đã đối chiếu hình học/số học; anatomyPROVISIONAL được công khai |
| 3.6. C2 Root-HOG324 | Yêu cầu 3: crop/cell/block/Root/L2 và output thật | docs/C2_FULL_IMPLEMENTATION_REPORT.md; docs/C2_ROOT_HOG_324_SPEC.md; docs/audits/C2_NUMERICAL_VERIFICATION.md; features/C2_hog/src/root_hog.py; outputs/C2_hog/full_v1/features_C2.npy; outputs/C2_hog/full_v1/hand_calculation.json; outputs/C2_hog/evidence/cfd_final_00001_pipeline.png | 1438 vector 324 chiều; ROI 160×192, 4×4 cell 40×48, 9 block ×36. Ví dụ gradient 4/2 và vote 4,472135955 tại pixel mẫu; re-extract mẫu khớp bitwise. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 3.7. Thống kê toàn kho | Yêu cầu 3: số vector, thiếu dữ liệu, tổng chiều | reports/_build/features_evidence.json; reports/_build/database_fusion_evidence.json; outputs/A_geometry/features_report_v2/metadata.csv; outputs/B_color/color_features_report_v2/manifest.csv; outputs/C1_lbp/full_v04/feature_rows.csv; outputs/C2_hog/full_v1/feature_rows.csv | 1438 ảnh; A=1438, B=1437, C1=1438, C2=1438; tổng 5751 vector hợp lệ trên 5752 trạng thái; 1437 ảnh đủ bốn bộ. 854 là tổng chiều, không tính Euclid trực tiếp trên vector ghép. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 3.8. Thiết kế SQLite và ERD | Yêu cầu 3: quản trị đặc trưng bằng CSDL thật | database/schema.sql; database/migrations/001_four_features_v1.sql; database/four_feature.py; database/FOUR_FEATURE_INTEGRATION_REPORT.md; reports/_build/database_fusion_evidence.json | SQLite introspection xác nhận 27 bảng; PK/FK lấy từ schema thật. BLOB float64 little-endian kèm metadata/hash/version; ERD bốn khung theo đúng bảng và quan hệ. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 3.9. Nhập/quản trị dữ liệu và SQL | Yêu cầu 3: INSERT/SELECT/validation/backup/restore | database/store.py; database/four_feature.py; reports/_build/database_fusion_evidence.json | Các SQL image_by_id, vector_payload, image_vector_join, missing, history, fusion_top5 đã chạy trên kết nối chỉ đọc và có kết quả cụ thể. Quy trình INSERT/codec/transaction đối chiếu source. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 3.10. Kiểm thử CSDL | Yêu cầu 3: tính toàn vẹn dữ liệu và bảo toàn ranking | database/four_feature_v1/evidence/verification.json; database/four_feature_v1/evidence/vector_roundtrip.csv; database/four_feature_v1/evidence/full_ranking_comparison.csv; docs/audits/FOUR_FEATURE_DATABASE_VERIFICATION.md; reports/_build/database_fusion_evidence.json | 5751 vector IEEE byte round-trip; 5752 trạng thái; 20000 cặp và 80000 khoảng cách calibration; 35900 dòng thứ hạng khớp. Backup/restore integrity=ok, không vi phạm FK. Lịch sử thật gồm 6 runs và 125 dòng Top-5. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 4.1. Mục tiêu và yêu cầu | Yêu cầu 4: nhận ảnh, trả5ảnh tương đồng theo khoảng cách tăng | app/server.py; app/external.py; app/README.md; reports/_build/web_intro_blocks.json | Phân biệt gallery/external; UI Top-5 và API Top-K 1–20; pool 1437 ảnh; loại self theo ID gallery hoặc hash PNG cuối của external. Kết quả tương đồng không đồng nghĩa định danh. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 4.2. Kiến trúc và quy trình ảnh mới | Yêu cầu4a: ít nhất2sơ đồ và bảng I/O từng module | app/server.py; app/external.py; app/external_worker.py; app/external_config.py; app/static/app.js; app/static/crop.js; reports/_build/web_intro_blocks.json | Hai sơ đồ kiến trúc và luồng import; bảng 14 module có input/output, dtype, dimension và code. Có nhánh crop lỗi, không/nhiều mặt, thiếu đặc trưng, sai version. alignment_applied=False. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 4.3. Độ đo và Fusion | Yêu cầu4b: độ đo đúng công thức nền tảng | retrieval/fusion_four.py; retrieval/search_fusion.py; outputs/retrieval/fusion_ab_c1_c2_v1/calibration/median_params.json; docs/audits/FUSION_AB_C1_C2_NUMERICAL_VERIFICATION.md; reports/_build/fusion_blocks.json | Euclid A/B/C2; Chi-square C1 có hệ số 0,5; epsilon 10⁻⁸; d/(median+epsilon). Bốn trọng số 0,25 là cấu hình thử nghiệm, không tối ưu theo Top-5. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 4.4. Ví dụ tính trung gian | Yêu cầu4b: vector/4raw/4normalized/D/Top5 thật | reports/_build/database_fusion_evidence.json; reports/_build/features_evidence.json; reports/_build/fusion_blocks.json | Query CFD00001, candidate CFD00038; bốn khoảng cách thô và chuẩn hóa được tính lại từ SQLite; D=0,538296454408. Có mẫu vector theo chỉ số, histogram L1, Root-HOG và Top-5 thật. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 4.5. Năm phương pháp truy vấn | Yêu cầu4b/4c: ảnh so sánhTop5và giải thích đặc trưng | outputs/retrieval/fusion_ab_c1_c2_v1/queries/cfd_final_00001/comparison.png; reports/_build/fusion_blocks.json | Comparison PNG thật chứa A-only, B-only, C1-only, C2-only và Fusion Top-5. Giải thích khác biệt theo từng đặc trưng; không suy Fusion chính xác hơn từ quan sát trực quan. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 4.6. Query ảnh ngoài | Yêu cầu4a/4b: import/crop/extract/Top5và screenshot thật | docs/EXTERNAL_IMAGE_SEARCH_IMPLEMENTATION_REPORT.md; app/EXTERNAL_IMAGE_DEMO.md; app/evidence/external_v1/browser_query_result.json; app/evidence/external_v1/numerical_verification.json; reports/_build/captured_external_state.json; reports/_build/web_evaluation_blocks.json | Ảnh chụp thật thể hiện trang/import/crop/preview/extracting/Top-5; crop x=13,y=6,size=221; pixel hash khớp worker. Hai fixture đều dẫn xuất từ gallery; chưa có query ngoài tự nhiên hoàn toàn mới. | Pipeline đã kiểm chứng; chất lượng trên truly unseen natural query chưa được đo |
| 4.7. Kết quả kiểm thử | Yêu cầu4c: test thật,độc lập,không cộnglặp | app/evidence/external_v1/regression_tests.json; app/evidence/external_v1/app_final_tests.json; app/evidence/external_v1/tests_tests.log; app/evidence/external_v1/database_tests_tests.log; app/evidence/external_v1/app_tests_tests.log; app/evidence/external_v1/uniface_tests.log; reports/_build/test_independence_audit.json | Đếm full test ID từ log: 196 base + 36 SQL + 28 app = 260 test phân biệt đã PASS khi hợp nhất hai môi trường. Tám UniFace ID trùng base, gồm hai test bù skip và sáu lần PASS lặp. Không cộng mốc cũ 190; browser ghi riêng 8+8 nhóm. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 4.8. Đánh giá kết quả | Yêu cầu4c: nhận xét khoa học,bao phủ/chất lượng/hiệu năng/giới hạn | reports/_build/web_evaluation_blocks.json; reports/_build/features_evidence.json; reports/_build/database_fusion_evidence.json; reports/_build/web_evidence.json | Có đủ mục 4.8.1–4.8.6; tách tính đúng kỹ thuật khỏi chất lượng truy hồi/identity. Có benchmark SQLite riêng, các phần chưa đo được ghi rõ và có bảng ưu điểm/hạn chế. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 4.8.1. Tính đúng đắn | Yêu cầu4c: dimension/normalization/distance/parity/round-trip | app/evidence/external_v1/numerical_verification.json; database/four_feature_v1/evidence/vector_roundtrip.csv; database/four_feature_v1/evidence/full_ranking_comparison.csv | Oracle external A/B/C1 maxabs=0; C2 maxabs=1,388×10⁻¹⁷; C1 có L1 theo vùng. 5751 BLOB giữ đúng bytes, 35900 dòng ranking khớp; kiểm số học không thay kiểm giải phẫu. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 4.8.2. Độ bao phủ | Yêu cầu4c:1437/1438vàmissingpolicy | outputs/B_color/color_features_report_v2/manifest.csv; app/external.py; reports/_build/database_fusion_evidence.json | 1437/1438 ảnh đủ bốn bộ, đạt 99,93046%; HF00209 thiếu B do tóc 0<100 pixel. Không zero-fill/reweight; Web App chưa hỗ trợ partial results. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 4.8.3. Kết quả truy hồi | Yêu cầu4c: so sánhA/B/C1/C2/FusionvàGT | reports/_build/fusion_blocks.json; reports/_build/web_evaluation_blocks.json; outputs/retrieval/fusion_ab_c1_c2_v1/queries/cfd_final_00001/comparison.png | Bảng ưu điểm/hạn chế cho năm phương pháp; nhận xét định tính gắn với ví dụ. Không tính Precision@5, Recall@5, mAP hoặc Hit@5 khi thiếu ground truth. | Đã đánh giá cơ chế/ví dụ; chất lượng retrieval/identity chưa đủ ground truth |
| 4.8.4. Hiệu năng | Yêu cầu4c: timingcókiểmsoát hoặc chưađo | reports/_build/database_fusion_evidence.json; reports/_build/benchmark_environment.json; app/evidence/external_v1/regression_tests.json; reports/_build/web_evaluation_blocks.json | Đo SQLite chỉ đọc: load+validate 1 warm-up/5 lần, median 624,306 ms; query có cache 2 warm-up/10 lần, median 15,893 ms cho đủ năm mode × Top-5. Ghi CPU/RAM và tải đồng thời; A/B/C1/C2 và import đầu-cuối chưa đo riêng. | Đã tích hợp benchmark SQLite vào 4.8.4; extractor và pipeline import chưa đo riêng |
| 4.8.5. Hạn chế/cần xác minh | Yêu cầu4c: khôngbịaGT/anatomy/personcounts/alignment | docs/audits/A_MAPPING_FINAL_REVIEW.md; docs/audits/DATASET_FINAL_REVIEW.md; docs/C1_FULL_IMPLEMENTATION_REPORT.md; docs/C2_ROOT_HOG_324_SPEC.md; reports/_build/web_evaluation_blocks.json | Mapping A/endpoint còn UNVERIFIED; C1 anatomy PROVISIONAL; C2 crop khóa; alignment manual chưa xác minh. HF00209 thiếu B, HF333/HF561 có mặt phụ, HF722 che khuất. 407 Persons không chứng minh 1135 danh tính; thiếu ground truth. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 4.8.6. Hướng phát triển | Yêu cầu4c: đề xuất phù hợp,khôngmôtảnhưđãtriểnkhai | reports/_build/web_evaluation_blocks.json; app/README.md | Đề xuất hoàn thiện ground truth/giao thức retrieval, review mapping/ROI, alignment ảnh ngoài, độ ổn định, benchmark và tài liệu cài đặt. Thay đổi tương lai cần version mới và truy vết; không trình bày như đã triển khai. | Đã đối chiếu; đã tích hợp trong bản cuối |
| 4.9. Kết luận | Yêu cầu4: tổng hợp phạmviđạt và giới hạn | reports/_build/web_evaluation_blocks.json; reports/_build/features_evidence.json; reports/_build/database_fusion_evidence.json; reports/_build/web_evidence.json | Tổng hợp bốn extractor, SQLite, gallery/external Top-5 và kiểm thử; phân biệt điều đã triển khai, đã kiểm chứng và chưa đủ bằng chứng. | Đã đối chiếu; đã tích hợp trong bản cuối |

## 3. Nguồn bảng và số liệu

| Bảng | Nội dung/nguồn đối chiếu |
|---|---|
| Bảng 3.1. Công nghệ và phiên bản được xác minh | features_evidence.json; môi trường thật, arrays A/B v2, C1 full_v04, C2 full_v1 |
| Bảng 3.2. Một số giá trị A thực tế của cfd_final_00001.png | features_evidence.json; môi trường thật, arrays A/B v2, C1 full_v04, C2 full_v1 |
| Bảng 3.3. Mẫu B144 của cfd_final_00001.png qua hai giai đoạn | features_evidence.json; môi trường thật, arrays A/B v2, C1 full_v04, C2 full_v1 |
| Bảng 3.4. Histogram C1 thực tế của cfd_final_00001.png | features_evidence.json; môi trường thật, arrays A/B v2, C1 full_v04, C2 full_v1 |
| Bảng 3.5. Trung gian Root-HOG trên cfd_final_00001.png | features_evidence.json; môi trường thật, arrays A/B v2, C1 full_v04, C2 full_v1 |
| Bảng 3.6. Kết quả trích xuất được đối chiếu trực tiếp với artifact | features_evidence.json; môi trường thật, arrays A/B v2, C1 full_v04, C2 full_v1 |
| Bảng 3.7. Các nhóm bảng và số bản ghi kiểm trực tiếp từ SQLite | database_fusion_evidence.json; SQLite read-only, NPY nguồn, calibration và saved results |
| Bảng 3.8. Bằng chứng kiểm chứng cơ sở dữ liệu | database_fusion_evidence.json; SQLite read-only, NPY nguồn, calibration và saved results |
| Bảng 4.1. Hợp đồng dữ liệu và chức năng từng module của luồng tìm kiếm. | web_evidence.json; app source và API contract |
| Bảng 4.2. Median hiệu chuẩn bốn độ đo | database_fusion_evidence.json; SQLite read-only, NPY nguồn, calibration và saved results |
| Bảng 4.3. Một số chiều của vector query cfd_final_00001 (chỉ số từ 0) | database_fusion_evidence.json; SQLite read-only, NPY nguồn, calibration và saved results |
| Bảng 4.4. Khoảng cách CFD00001 → CFD00038 trước/sau median normalization | database_fusion_evidence.json; SQLite read-only, NPY nguồn, calibration và saved results |
| Bảng 4.5. Fusion Top-5 của cfd_final_00001 từ SQLite | database_fusion_evidence.json; SQLite read-only, NPY nguồn, calibration và saved results |
| Bảng 4.6. Top-5 Fusion của query crop lại từ CFD00001; wA=wB=wC1=wC2=0,25. | app/evidence/external_v1/browser_query_result.json và screenshot cùng fixture |
| Bảng 4.7. Phạm vi và kết quả kiểm thử có bằng chứng. | logs regression/UniFace/app/database; test_independence_audit.json |
| Bảng 4.8. Ưu điểm và giới hạn khi diễn giải năm phương pháp truy hồi. | phân tích cơ chế/giới hạn từ extractor, kết quả thực và các audit |
| Bảng 4.9. Trạng thái phép đo hiệu năng có thể kết luận từ evidence hiện có. | database_fusion_evidence.json: benchmark; benchmark_environment.json; thời gian suite tách riêng với độ trễ |

- A: 1438×150; B: 1437×144; C1: 1438×236; C2: 1438×324. 5751 vector hợp lệ/5752 trạng thái; 1437/1438 ảnh đủ bộ (99,93046%). HF00209 thiếu B, không zero-fill.
- SQLite: 27 bảng, 407 Persons có nguồn; 20.000 cặp hiệu chuẩn bốn bộ/80.000 distances; 35.900 dòng full ranking đối chiếu exact. Lịch sử riêng bốn bộ chỉ có 6 runs/125 result rows.
- CFD00001→CFD00038: d̃A=0.687950108869975; d̃B=0.6459342263381953; d̃C1=0.23973159331544458; d̃C2=0.5795698891079936; D=0.5382964544079022. Tất cả khớp SQLite.
- 260 test Python phân biệt PASS qua hai môi trường; hai skip được chạy bù, sáu test UniFace chạy lặp không được cộng thêm. Browser groups là phạm vi khác, không cộng với Python test count.
- Benchmark read-only: load+validate SQLite 1 warm-up +5 lượt, median 624,306 ms; warm query đủ năm mode×Top-5 2 warm-up +10 lượt, median 15,893 ms. Không phải độ trễ import đầu-cuối; có tải khác chạy đồng thời.

## 4. Hình đã sử dụng

| Chú thích | File nguồn | SHA-256 |
|---|---|---|
| Hình 3.1. Sơ đồ nguyên lý trích xuất và nhập kho từ các module A_geometry, B_color, C1_lbp, C2_hog và database/four_feature.py. Calibration được tính từ artifact rồi nhập SQLite. | `reports/assets/extraction_architecture.png` | `2121f72561e983a75dd0c60325f58722336a489308036c67789a20d4e79c01d9` |
| Hình 3.2. Kết quả thực nghiệm A trên cfd_final_00001.png: ảnh gốc, 478 điểm, 68 điểm được chọn và vector A150 v2. Nguồn: outputs/A_geometry/landmarks_478, landmarks_68 và features_report_v2; đồ thị vẽ trực tiếp từ vector đã lưu. | `reports/assets/feature_A_actual.png` | `a99ad37df0e68af4f6b1c1b4c64a931c1572dd16a3cd3c3717c9a2778ee1a535` |
| Hình 3.3. Kết quả thực nghiệm face parsing của cfd_final_00001.png; mask da thô có 24441 pixel, mask tóc thô có 16852 pixel. Nguồn: outputs/B_color/uniface_full/masks và receipt của ảnh; không dùng các mask clean để tính B v2. | `reports/assets/feature_B_masks_actual.png` | `f4121ea2c1d80de86707eae56bcbcea7ca931b694a0958d73430f0e075975151` |
| Hình 3.4. Kết quả thực nghiệm C1 trên cfd_final_00001.png: polygon theo contract v0.4 và histogram trán/lông mày từ features_C1.npy. Ô bố cục 4×59 là sơ đồ nguyên lý biểu diễn thứ tự vector; không thay thế kiểm định giải phẫu ROI. | `reports/assets/feature_C1_v04_actual.png` | `3905917f91126e739ab228b53397aa7a1431d93490deda37e8f26b5a27a51877` |
| Hình 3.5. Kết quả thực nghiệm C2 có sẵn: ảnh nguồn và crop khóa, lưới 4×4, ảnh xám, magnitude và Gx/Gy. Nguồn: outputs/C2_hog/evidence/cfd_final_00001_pipeline.png. Magnitude/Gx/Gy được scale riêng để hiển thị, không đưa ảnh display vào extractor. | `outputs/C2_hog/evidence/cfd_final_00001_pipeline.png` | `fa81d7137f3579d86d7930f439a954125123e037641d5ad4ec7cd937f99a15f2` |
| Hình 3.6. Kết quả thực nghiệm C2 của cfd_final_00001.png: hướng unsigned, histogram cell(2,2), block4 và vector324. Tái tạo từ ảnh nguồn bằng extractor hiện hành khớp bitwise vector đã lưu; không thay crop/thông số. | `reports/assets/feature_C2_hist_actual.png` | `213baed5169b9efba1933bb8aa615ebf4cde71297cccb3bf346622b052e89844` |
| Hình 3.7a. ERD thực tế: ảnh, người, phiên bản dataset và phép đo mắt; dựng từ PRAGMA SQLite. | `reports/assets/erd_3_7a.png` | `e0e2a8dfb1a78ba98abdb027e597276e1555fa1425aa06a7b7bdcc2dd99f24f9` |
| Hình 3.7b. ERD thực tế: vector độc lập, phiên bản, chuẩn hóa và liên kết provenance. | `reports/assets/erd_3_7b.png` | `851c73331cabc0a7dad88f0a9317661e870484c1cdba8a47b1c739cdd762d884` |
| Hình 3.7c. ERD thực tế: hiệu chuẩn và lịch sử truy vấn bốn bộ; FK tới Images/VersionLocks được thể hiện ở lược đồ liên quan. | `reports/assets/erd_3_7c.png` | `243f6ae60c1cd56c2de25f82c1abf73193cfd7db740584c4bed64936fc5b5d3a` |
| Hình 3.7d. ERD thực tế: ứng viên hiệu chuẩn và lịch sử A/B kế thừa. | `reports/assets/erd_3_7d.png` | `085ad4363daf2ff950ec9a8d0f530a7b962263842f715e5a130154446434470e` |
| Hình 4.1. Sơ đồ nguyên lý kiến trúc tìm kiếm từ source Web App, SQL API và Fusion hiện có. | `reports/assets/search_architecture.png` | `ac9f335a19cfdfe37ee5b2e8139aae2474e17200e88428a9c257331564a00a63` |
| Hình 4.2. Sơ đồ nguyên lý xử lý query import, gồm các nhánh crop lỗi, không mặt/nhiều mặt và thiếu đặc trưng. | `reports/assets/external_query_flow.png` | `77407418ec9a8d0e0059ea73c0a25480453b8907ff0f45293859b9f9f4b537f4` |
| Hình 4.3. Kết quả thực nghiệm: query CFD00001 và ứng viên CFD00038 đứng hạng 1 Fusion. | `reports/assets/query_candidate.png` | `26e776869b055ed59b17e5d8e047a53dba7efb45da8c4d4f81ca72fd329a36fe` |
| Hình 4.4. Kết quả thực nghiệm năm chế độ Top-5 của CFD00001; nguồn comparison.png đã nghiệm thu. | `outputs/retrieval/fusion_ab_c1_c2_v1/queries/cfd_final_00001/comparison.png` | `e426e1dc2484f24a89821b23924d416079741ed5e12c87159768d7ff9d4dbc93` |
| Hình 4.5. Kết quả thực nghiệm: trang Web App và chức năng chọn/kéo thả ảnh import. Ảnh chụp trực tiếp khi lập báo cáo; source app/static/. | `reports/assets/web_import_ready.png` | `c2fb5b6c5b4dbfa9a57e3220601d77649829054f9e501a8c975da26606942fc2` |
| Hình 4.6. Kết quả thực nghiệm: crop vuông bằng chuột, zoom/pan và preview 256×256 do backend tạo. Nguồn: app/evidence/external_v1/screenshots/crop_zoom_pan.png. | `app/evidence/external_v1/screenshots/crop_zoom_pan.png` | `dbad88ef7b8ed3e993dcf82b83b16c03f6bdd79d9fd9944713b302227e0c23b8` |
| Hình 4.7. Kết quả thực nghiệm: query 256×256 sau Confirm Crop, sẵn sàng trích xuất. Nguồn: app/evidence/external_v1/screenshots/confirmed_256.png. | `app/evidence/external_v1/screenshots/confirmed_256.png` | `bd53df0b93b7f03f8316e3e6f04663706800db1b412b5b76a04fa22298f28b3a` |
| Hình 4.8. Kết quả thực nghiệm: trạng thái Extracting features của worker thật; chưa hiển thị Top-5 cho query mới. Receipt: reports/_build/captured_external_state.json. | `reports/assets/web_extracting_real.png` | `0c07180e744c3b8e7f277583bd2e2df75cbf796cbf830d070b4fec4d7d9c3ad5` |
| Hình 4.9. Kết quả thực nghiệm: Top-5 Fusion sau crop x=13, y=6, size=221 từ ảnh CFD00001. Nguồn: app/evidence/external_v1/screenshots/external_fusion.png. | `app/evidence/external_v1/screenshots/external_fusion.png` | `b7af9c0c985ff4c97383b7383131e691e242c19bbef3bdb5f9b8fa4584abc002` |

Các ảnh chân dung đều lấy từ dataset/evidence có sẵn của dự án. Không sinh ảnh chân dung hoặc dùng ảnh ngoài không rõ quyền. Sơ đồ khối/ERD được ghi là sơ đồ nguyên lý; đồ thị vector, masks, ROI và Top-5 là kết quả thực nghiệm/biểu diễn trực tiếp của artifact thật.

## 5. Những kết luận chưa đủ bằng chứng và điểm nhóm cần xác minh

- Chưa có ground truth đầy đủ để tính Precision@5/Recall@5/mAP/Hit@5 hoặc xác nhận độ chính xác nhận diện danh tính.
- ROI C1 v0.4 vẫn provisional về giải phẫu; một số mapping/endpoint A chưa xác minh hoàn toàn; crop C2 là quy ước đã khóa.
- 407 Persons thuộc metadata nguồn CFD không chứng minh 1135 danh tính; 728 ảnh HF chưa có person_id đáng tin cậy hoặc xác nhận không trùng người.
- Tiền xử lý alignment lịch sử, tuổi 18–60, góc dưới 5°, “PNG chất lượng95” chưa có provenance đủ; số đo mắt khác nhau được ghi rõ thay vì sửa số cũ.
- External query được kiểm bằng ảnh gallery mã hóa lại/crop lại; chưa có thử nghiệm relevance có nhãn trên ảnh hoàn toàn mới ngoài dataset. Manual crop không chứng nhận alignment lịch sử.
- Độ trễ riêng A/B/C1/C2 và tổng import đầu-cuối chưa đo theo giao thức benchmark. Benchmark SQL/ranking không thay thế các số đo này.

## 6. Kiểm Word/PDF và trình bày

- Tổng số trang PDF cuối: **61**. Không có trang trắng vô cớ theo kiểm tự động và review trực quan.
- Từng trang được raster hóa tại reports/_build/rendered_pages/ và kiểm bởi các lượt review được ghi trong visual_review.json.
- Đã kiểm caption/hình, bảng, công thức, page breaks, heading cuối trang, mục lục và số trang; đối chiếu văn bản Word/PDF cùng dữ liệu nguồn.
- Bố cục dùng khổ A4, lề bản gốc; nội dung mới chủ yếu Times New Roman13pt, cấp Heading1/2/3; bảng/caption/SQL nhỏ hơn để bảo đảm khả năng đọc.
- Chỉnh bố cục tối thiểu ở phần cũ: giữ hàng bảng nguyên vẹn, lặp tiêu đề bảng; chuyển hai panel landmarks nổi thành ảnh trong luồng văn bản và bỏ các đoạn trắng dành chỗ để tránh ảnh bị cắt/chồng chữ. Không thay nội dung ảnh hoặc công thức.
- Chi tiết bộ render, các lỗi đã sửa và kết quả kiểm TOC nằm trong render_validation.json. Không suy ra chất lượng học thuật từ việc bộ chuyển đổi chạy thành công.

## 7. File bàn giao

- [BAO_CAO_BTL_HE_CSDL_DA_PHUONG_TIEN_FULL.docx](BAO_CAO_BTL_HE_CSDL_DA_PHUONG_TIEN_FULL.docx)
- [BAO_CAO_BTL_HE_CSDL_DA_PHUONG_TIEN_FULL.pdf](BAO_CAO_BTL_HE_CSDL_DA_PHUONG_TIEN_FULL.pdf)
- [REPORT_COMPLETION_AUDIT.md](REPORT_COMPLETION_AUDIT.md)
- reports/assets/: hình phục vụ báo cáo; reports/_build/: nội dung có cấu trúc, hash, SQL, benchmark, kiểm toàn vẹn và ảnh render phục vụ tái kiểm.

| Tệp cuối | SHA-256 |
|---|---|
| `BAO_CAO_BTL_HE_CSDL_DA_PHUONG_TIEN_FULL.docx` | `538429b249eeb67b13e2b4b0c5cd55547f03bbb4b84667e22e9d61b45e4ca620` |
| `BAO_CAO_BTL_HE_CSDL_DA_PHUONG_TIEN_FULL.pdf` | `0794c9394f2dab6872cc77f1e0f55b64e073c39ff08ffe3798f6b6c2763cda53` |
