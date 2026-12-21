# BẢNG KIỂM CHỨNG BÁO CÁO CƠ SỞ DỮ LIỆU

Ngày kiểm tra: **26/11/2026, Asia/Saigon**. Tài liệu này đi kèm `DATABASE_REPORT.md`, `DATABASE_REPORT.docx` và `DATABASE_REPORT.pdf`. Phạm vi là kiểm tra chỉ đọc trên database đã nghiệm thu và tạo mới các tài liệu trong `reports/`. Không chạy import, migration, extractor, calibration hay verifier ghi evidence cũ.

## 1. Phương pháp, kết nối và nguồn trực tiếp

Script `reports/_database_build/audit_database.py` dùng `database.store.connect(..., readonly=True)` tương ứng URI `mode=ro`; đặt thêm `PRAGMA query_only=ON`, `foreign_keys=ON`. Những câu SELECT định dạng lại trong chương được chạy lại trong `write_chapter.py` bằng `mode=ro` và đối chiếu đầy đủ kết quả với JSON. Mọi phép tính parity dùng `persist=False`. Chỉ các file tài liệu/bằng chứng mới trong `reports/` được ghi.

```python
sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
connection.execute('PRAGMA query_only=ON')
connection.execute('PRAGMA foreign_keys=ON')
```

| Nguồn | SHA-256 | Mục đích |
| --- | --- | --- |
| C:/Users/USER/Downloads/csdldpt.pdf | 8d390cbdbf888e0e51870eb2708531598cfdab852a85e87ecdb7a9e8f1d70c80 | Đọc trực tiếp 18 trang; §1.3 ở trang vật lý 5, §2.5 ở trang 16–18. |
| report/Báo Cáo.docx | a7d6229607169e294a26d09233660056b1fa0379871cf6ac807d7fef03fa1dce | Đọc 172 đoạn và cấu hình trang; không sửa bản gốc. |
| DB bốn bộ | 4d9b5436ac40209fe24b23c46657d00b3befafdbf2e40e37e4ce4f755ce9e2c7 | Database 27 bảng đang được ứng dụng đọc. |
| DB nguồn metadata mắt | 6fc6213286c715edf997ed9484ca1da8da0d07dff59e2c486375fd53e34f4396 | Đối chiếu 19 bảng nguồn. |

Báo cáo Word độc lập dùng A4, lề trái 3 cm, phải/trên/dưới 2 cm, gần với bản khung gốc (trái khoảng 2,997 cm, phải/trên/dưới khoảng 2,007 cm). Body Times New Roman 13 pt; bảng 10,5 pt; code Consolas 9,3 pt; hình PNG 360 dpi kèm SVG. Word gốc có heading Calibri, còn chương độc lập dùng Times New Roman theo yêu cầu đầu ra.

## 2. Toàn bộ bảng và metadata schema

Nguồn mới: `schema_inventory_live.json`, `source_schema_live.json`, `schema_added_objects.json`. Mỗi bảng có DDL gốc, `PRAGMA table_info`, `foreign_key_list`, `index_list`, `index_info` và số dòng. UNIQUE/PK autoindex được giữ trong inventory; CHECK và trigger body được đọc từ DDL, không suy đoán từ table_info.

| Bảng | Số dòng | PK | Bảng cha qua FK |
| --- | --- | --- | --- |
| CalibrationCandidates | 2874 | calibration_id, candidate_index | Images, Calibrations |
| CalibrationComponents | 6 | calibration_id, feature_version | FeatureVersions, Calibrations |
| CalibrationPairDistances | 120000 | calibration_id, pair_index, feature_version | CalibrationComponents, CalibrationPairs |
| CalibrationPairs | 40000 | calibration_id, pair_index | Images, Calibrations |
| Calibrations | 2 | calibration_id | Không có |
| DatasetVersions | 1 | dataset_version | Không có |
| EyeCoordinateSources | 1438 | image_id, batch_id | EyeCoordinates, EyeMeasurementBatches |
| EyeCoordinates | 1441 | image_id, method, model_version, coordinate_role | Images |
| EyeMeasurementAttempts | 1438 | batch_id, image_id | Images, EyeMeasurementBatches |
| EyeMeasurementBatches | 1 | batch_id | Không có |
| FeatureVectors | 5752 | image_id, feature_version | FeatureVersions, Images |
| FeatureVersions | 4 | feature_version | Không có |
| FourFeatureArtifacts | 8 | feature_version, artifact_name | FeatureVersions |
| FourFeatureCalibrations | 1 | calibration_id | Calibrations |
| FourFeatureMigrations | 1 | extension_version | Không có |
| FourFeatureResults | 125 | run_id, mode, rank | Images, FourFeatureRuns |
| FourFeatureRunComponents | 24 | run_id, kind | CalibrationComponents, FourFeatureVersionLocks, FourFeatureRuns |
| FourFeatureRuns | 6 | run_id | FourFeatureCalibrations, Images |
| FourFeatureVectorBindings | 5751 | image_id, feature_version | FeatureVectors |
| FourFeatureVersionLocks | 4 | kind | FeatureVersions |
| Images | 1438 | image_id | Persons, DatasetVersions |
| NormalizationStages | 3 | feature_version, stage_index | FeatureVersions |
| Persons | 407 | person_id | Không có |
| QueryVectors | 36 | run_id, feature_version | FeatureVersions, RetrievalRuns |
| RetrievalResults | 80 | run_id, rank | Images, RetrievalRuns |
| RetrievalRuns | 18 | run_id | CalibrationComponents, Calibrations, Images |
| SchemaInfo | 1 | version | Không có |

| Phép kiểm | Kết quả mới | Nguồn |
| --- | --- | --- |
| Số bảng DB nguồn / mới | 19 / 27 | sqlite_master |
| Schema gốc / metadata mắt / bốn bộ | 16 / 3 / 8 | DDL gốc, eye_metadata_extension.sql và so sánh đối tượng mới |
| Mở rộng so với nguồn | 8 bảng, 3 explicit index, 1 trigger, 1 view | {"index": 3, "table": 8, "trigger": 1, "view": 1} |
| Tổng explicit indexes / triggers / views | 4 / 2 / 3 | sqlite_master; không tính autoindex |
| PRAGMA user_version | 1 | Inventory hai DB |
| Extension version | FOUR_FEATURE_SQLITE_v1 | FourFeatureMigrations.extension_version |

```sql
SELECT type,name,tbl_name,sql FROM sqlite_master
WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name;
PRAGMA table_info('FeatureVectors');
PRAGMA foreign_key_list('FeatureVectors');
PRAGMA index_list('FeatureVectors');
```

Các câu metadata ở trên được thực thi trong script audit dưới dạng lặp cho từng bảng và từng index. FK ghép phải nhóm theo `id` và sắp theo `seq` của PRAGMA; không coi từng hàng PRAGMA là một FK độc lập. Ví dụ FeatureVectors có FK hai cột đến Images và FK ba cột đến FeatureVersions; RunComponents có ba FK ghép.

## 3. Các số liệu lưu trữ đã xác minh

| Số liệu | Kết quả | SQL đã thực hiện |
| --- | --- | --- |
| Ảnh | 1438 | `SELECT count(*) FROM Images;` |
| Persons records | 407 | `SELECT count(*) FROM Persons;` |
| Tọa độ mắt records | 1441 | `SELECT count(*) FROM EyeCoordinates;` |
| Ảnh có phép đo mắt | 1438 | `SELECT count(DISTINCT image_id) FROM EyeCoordinates;` |
| Vai trò audit | 1441 records / 1438 ảnh | `SELECT coordinate_role,count(*),count(DISTINCT image_id) FROM EyeCoordinates GROUP BY coordinate_role;` |
| Ảnh person_id NULL | 728 | `SELECT count(*) FROM Images WHERE person_id IS NULL;` |
| Tổng feature status records | 5752 | `SELECT count(*) FROM FeatureVectors;` |
| Tổng vector valid | 5751 | `SELECT count(*) FROM FeatureVectors WHERE status='valid';` |
| Ảnh đủ bốn vector | 1437 | `SELECT count(*) FROM (SELECT image_id FROM FeatureVectors WHERE status='valid' GROUP BY image_id HAVING count(DISTINCT feature_version)=4);` |
| Feature versions | 4 | `SELECT count(*) FROM FeatureVersions;` |
| Bản ghi normalization | 3 | `SELECT count(*) FROM NormalizationStages;` |
| FourFeatureRuns | 6 | `SELECT count(*) FROM FourFeatureRuns;` |
| FourFeatureRunComponents | 24 | `SELECT count(*) FROM FourFeatureRunComponents;` |
| FourFeatureResults | 125 | `SELECT count(*) FROM FourFeatureResults;` |
| VectorBindings | 5751 | `SELECT count(*) FROM FourFeatureVectorBindings;` |
| Calibrations | 2 | `SELECT count(*) FROM Calibrations;` |
| Tổng cặp mọi calibration | 40000 | `SELECT count(*) FROM CalibrationPairs;` |
| Tổng khoảng cách mọi calibration | 120000 | `SELECT count(*) FROM CalibrationPairDistances;` |

| Bộ | Valid | Missing | Version | Dimension / dtype |
| --- | --- | --- | --- | --- |
| A | 1438 | 0 | A150_report_v2.0.0 | 150 / <f8 |
| B | 0 | 1 | B144_report_v2.0.0 | 144 / <f8 |
| B | 1437 | 0 | B144_report_v2.0.0 | 144 / <f8 |
| C1 | 1438 | 0 | C1_LBP236_FULL_ROI_V04_v1 | 236 / <f8 |
| C2 | 1438 | 0 | C2_ROOT_HOG324_FULL_v1 | 324 / <f8 |

Coverage lấy từ `SELECT * FROM FourFeatureCoverage ORDER BY feature_name,status`. Tổng A/B/C1/C2 trạng thái lần lượt là 1438/1438/1438/1438; B có một dòng missing. `hf_merged_00209` có `missing_reason=hair:missing_empty(0<100)`, `vector_data=NULL`, `vector_sha256=NULL`, `feature_row_index=NULL`; A/C1/C2 vẫn valid. Các câu SELECT missing đầy đủ nằm ở ví dụ 4. `summary_live.json` còn ghi 710 CFD và 728 HF từ GROUP BY source.

## 4. BLOB: dữ liệu ví dụ và round-trip

Nguồn: `summary_live.json.vector_example`, `blob_select_live.json` và `vector_roundtrip_live.json`. Lấy đủ image_id/version/dimension/dtype/length/hash bằng SELECT; decode qua database.store.decode_vector, encode lại qua encode_vector. Mỗi payload so sánh trực tiếp byte với ma trận nguồn được FourGallery tải theo đúng image_id và source row.

| Bộ | Byte / shape / dtype | Hash | Năm giá trị đầu (repr float64) |
| --- | --- | --- | --- |
| A | 1200 / [150] / <f8 | 25d04753c48cb2cd70dcc33c2830be0ad290209125255fa899c019cd4365d96f | 0.889345967631945, -0.6165101081228037, 0.8820633672644459, -0.8438453657962579, 0.8949434874200276 |
| B | 1152 / [144] / <f8 | 2a1bfda60d60e4b0bd6da10ba6844840f5306bf9c613b22d55cbb56dd342e94b | -0.5586845231525838, -1.019672452953452, -0.6896397265005393, -0.34442659615609533, 0.05662154161196905 |
| C1 | 1888 / [236] / <f8 | b37786494d4b829ed09f722548e3ca9a58d9473486e0f62939c55ae441c5899d | 0.09801381692573402, 0.023100172711571675, 0.004965457685664939, 0.01468048359240069, 0.007987910189982728 |
| C2 | 2592 / [324] / <f8 | 56151e41f578a4843bd0478841860c415405a2532b11dd2d5de9bb1ea12bba44 | 0.0676311990506685, 0.0835652605108697, 0.06946022778614926, 0.054366083659873395, 0.052705872703590104 |

Kết quả mới: **5751/5751 vector byte exact**, không NaN/Inf, khớp dtype/shape/hash và feature_row_index. Đối chiếu thêm 5751 dòng evidence CSV cũ, tất cả `exact_bytes=True`. Bảng trong chương làm gọn giá trị đầu tới 12 chữ số có nghĩa để đọc; JSON giữ nguyên số float64. Không có payload nào được ghi lại vào DB trong bước kiểm tra.

## 5. Calibration và normalization

| Calibration | Bộ | Median repr / 17 chữ số | Epsilon | pair_count |
| --- | --- | --- | --- | --- |
| AB_report_v2:frozen_pairs_v1 | A | 16.44198984041917 / 16.441989840419168 | 1e-08 | 20000 |
| AB_report_v2:frozen_pairs_v1 | B | 10.81430055226477 / 10.81430055226477 | 1e-08 | 20000 |
| FUSION_AB_C1_C2_v1:frozen_AB_v2_pairs | A | 16.44198984041917 / 16.441989840419168 | 1e-08 | 20000 |
| FUSION_AB_C1_C2_v1:frozen_AB_v2_pairs | B | 10.81430055226477 / 10.81430055226477 | 1e-08 | 20000 |
| FUSION_AB_C1_C2_v1:frozen_AB_v2_pairs | C1 | 0.30520587913351654 / 0.30520587913351654 | 1e-08 | 20000 |
| FUSION_AB_C1_C2_v1:frozen_AB_v2_pairs | C2 | 0.21819130381743668 / 0.21819130381743668 | 1e-08 | 20000 |

Riêng four-way: 20.000 cặp và 80.000 distance rows. `SqlFourGallery/load_calibration` kiểm từng pair identity, candidate order, hash, phiên bản, median, epsilon và từng giá trị distance so với CSV BLOB đã khóa. Đây là nạp/kiểm tra dữ liệu, không tạo mẫu hoặc fit lại calibration. ID `FUSION_AB_C1_C2_v1:frozen_AB_v2_pairs`; epsilon_C1=1e-8; median epsilon=1e-8.

| Version / stage | Byte NPZ | stats_sha256 |
| --- | --- | --- |
| A150_report_v2.0.0 / zscore150 | 6752 | 1b81b4268fa3eb45d2ada7cc5f90afa8faeda1eb85d3b8101e7a2d31c075fe57 |
| B144_report_v2.0.0 / Lab24 | 3784 | dd4a290979aefc54bdbcecc098cecc5ebf7ac151f2235d206aafca46be37ba29 |
| B144_report_v2.0.0 / final144 | 6660 | 3ff1fa1295d46c1ccadcda3eff1da8b02b09506ad34d630705f98cb1eab9cca7 |

A/B có ba NPZ BLOB. C1/C2 không có fitted NPZ stage mới; stats_hash là hash định nghĩa normalization/schema, được kiểm tra trực tiếp trong code importer. Không tự thêm các cột mean/std vào schema; các thống kê nằm trong stats_data NPZ.

## 6. Tám ví dụ SQL và kết quả đã chạy

### 1. Metadata ảnh

```sql
SELECT image_id,filename,source,width,height,person_id,dataset_version FROM Images WHERE image_id='cfd_final_00001';
```

| Dòng | JSON kết quả |
| --- | --- |
| 1 | {"image_id": "cfd_final_00001", "filename": "cfd_final_00001.png", "source": "cfd", "width": 256, "height": 256, "person_id": "dataset_v1_1_review_checked5:AF:200", "dataset_version": "dataset_HF_CFD_final:immutable_v1"} |

### 2. Bốn vector của ảnh

```sql
SELECT f.feature_name,v.feature_version,length(v.vector_data) AS payload_bytes FROM FeatureVectors v JOIN FeatureVersions f USING(feature_version) WHERE v.image_id='cfd_final_00001' ORDER BY f.feature_name;
```

| feature_name | feature_version | payload_bytes |
| --- | --- | --- |
| A | A150_report_v2.0.0 | 1200 |
| B | B144_report_v2.0.0 | 1152 |
| C1 | C1_LBP236_FULL_ROI_V04_v1 | 1888 |
| C2 | C2_ROOT_HOG324_FULL_v1 | 2592 |

### 3. Kiểu và trạng thái

```sql
SELECT f.feature_name,v.dimension,v.dtype,v.status FROM FeatureVectors v JOIN FeatureVersions f USING(feature_version) WHERE v.image_id='cfd_final_00001' ORDER BY f.feature_name;
```

| feature_name | dimension | dtype | status |
| --- | --- | --- | --- |
| A | 150 | <f8 | valid |
| B | 144 | <f8 | valid |
| C1 | 236 | <f8 | valid |
| C2 | 324 | <f8 | valid |

### 4. Ảnh thiếu bộ đặc trưng

```sql
SELECT i.image_id,f.feature_name,coalesce(v.status,'absent_row') AS status,v.missing_reason FROM Images i CROSS JOIN FourFeatureVersionLocks l JOIN FeatureVersions f ON f.feature_version=l.feature_version LEFT JOIN FeatureVectors v ON v.image_id=i.image_id AND v.feature_version=l.feature_version WHERE v.image_id IS NULL OR v.status<>'valid' ORDER BY i.image_id,f.feature_name;
```

| image_id | feature_name | status | missing_reason |
| --- | --- | --- | --- |
| hf_merged_00209 | B | missing | hair:missing_empty(0<100) |

### 5. Calibration bốn bộ

```sql
SELECT f.feature_name,k.median,c.epsilon FROM FourFeatureCalibrations x JOIN Calibrations c USING(calibration_id) JOIN CalibrationComponents k USING(calibration_id) JOIN FeatureVersions f USING(feature_version) WHERE x.calibration_id='FUSION_AB_C1_C2_v1:frozen_AB_v2_pairs' ORDER BY f.feature_name;
```

| feature_name | median | epsilon |
| --- | --- | --- |
| A | 16.44198984041917 | 1e-08 |
| B | 10.81430055226477 | 1e-08 |
| C1 | 0.30520587913351654 | 1e-08 |
| C2 | 0.21819130381743668 | 1e-08 |

### 6. Lịch sử ảnh query

```sql
SELECT run_id,query_image_id,status,top_k,candidate_count FROM FourFeatureRuns WHERE query_image_id='cfd_final_00001' ORDER BY created_at,run_id;
```

| run_id | query_image_id | status | top_k | candidate_count |
| --- | --- | --- | --- | --- |
| 58e4aed0-260b-4963-99db-940e5cf3176a | cfd_final_00001 | ok | 5 | 1436 |

### 7. Top-5 fusion của run

```sql
SELECT x.rank,i.filename,x.D,x.score FROM FourFeatureResults x JOIN Images i ON i.image_id=x.image_id WHERE x.run_id='58e4aed0-260b-4963-99db-940e5cf3176a' AND x.mode='fusion' ORDER BY x.rank LIMIT 5;
```

| rank | filename | D | score |
| --- | --- | --- | --- |
| 1 | cfd_final_00038.png | 0.5382964544079022 | 0.5382964544079022 |
| 2 | cfd_final_00031.png | 0.5816344476627601 | 0.5816344476627601 |
| 3 | cfd_final_00034.png | 0.6062834572235718 | 0.6062834572235718 |
| 4 | cfd_final_00443.png | 0.6086940416971127 | 0.6086940416971127 |
| 5 | cfd_final_00029.png | 0.610621929810256 | 0.610621929810256 |

### 8. JOIN ảnh, kết quả và phiên bản

```sql
SELECT x.rank,i.image_id,i.source,k.kind,f.feature_version,k.weight FROM FourFeatureResults x JOIN Images i ON i.image_id=x.image_id JOIN FourFeatureRunComponents k ON k.run_id=x.run_id JOIN FeatureVersions f ON f.feature_version=k.feature_version WHERE x.run_id='58e4aed0-260b-4963-99db-940e5cf3176a' AND x.mode='fusion' AND x.rank=1 ORDER BY k.kind;
```

| Dòng | JSON kết quả |
| --- | --- |
| 1 | {"rank": 1, "image_id": "cfd_final_00038", "source": "cfd", "kind": "a", "feature_version": "A150_report_v2.0.0", "weight": 0.25} |
| 2 | {"rank": 1, "image_id": "cfd_final_00038", "source": "cfd", "kind": "b", "feature_version": "B144_report_v2.0.0", "weight": 0.25} |
| 3 | {"rank": 1, "image_id": "cfd_final_00038", "source": "cfd", "kind": "c1", "feature_version": "C1_LBP236_FULL_ROI_V04_v1", "weight": 0.25} |
| 4 | {"rank": 1, "image_id": "cfd_final_00038", "source": "cfd", "kind": "c2", "feature_version": "C2_ROOT_HOG324_FULL_v1", "weight": 0.25} |

SQL định dạng xuống dòng trong Word/Markdown đã được thực thi lại và assert kết quả bằng đúng JSON của các câu SQL trên. Ví dụ 8 JOIN bốn component nên trả bốn dòng của cùng một ảnh hạng 1; `mode` thuộc Results, `feature_version` thuộc RunComponents. `absent_row` trong ví dụ 4 là nhãn SELECT, không phải giá trị status được lưu.

## 7. Lịch sử và đối chiếu xếp hạng

| Query | Run ID | Status | Candidate / self / ranked | Result rows |
| --- | --- | --- | --- | --- |
| cfd_final_00001 | 58e4aed0-260b-4963-99db-940e5cf3176a | ok | 1436 / 1 / 1436 | 25 |
| cfd_final_00069 | 387136a1-58d5-489e-bd1e-cc68cd742430 | ok | 1436 / 1 / 1436 | 25 |
| hf_merged_00001 | 3b5eb0d3-d0ec-4800-9e76-5d8b73a9ed9b | ok | 1436 / 1 / 1436 | 25 |
| hf_merged_00198 | 16bd274c-c3a9-4fe6-96e1-d1f7692dd1b5 | ok | 1436 / 1 / 1436 | 25 |
| hf_merged_00209 | 58e0a1db-eb3e-46e0-a472-056c5d91c269 | fusion_unavailable | 1437 / 0 / 0 | 0 |
| hf_merged_00722 | 24ef168a-baf9-4c5a-a114-d78da5bed765 | ok | 1436 / 1 / 1436 | 25 |

Kiểm mới chạy `files.search(..., top_k=2000)` và `four.query(..., top_k=2000, persist=False)` trên cùng sáu query hiện có. Năm query hợp lệ cho 5×1436×5=35.900 dòng; query thiếu B cho 0 result. So sánh toàn bộ result dictionary, gồm ID/rank/raw/normalized/D/score, bằng nhau exact. `query_parity_live.json`: max_error=0. Đây là so sánh SQL/file dùng chung hàm số học, không phải oracle số học độc lập.

Đã đọc trực tiếp 35.900 dòng `full_ranking_comparison.csv`; mọi `all_fields_exact=True`, file_score=sqlite_score và file_D=sqlite_D. CSV round-trip 5751 dòng cũng được đếm và kiểm. **35.900 không phải số dòng đang lưu trong FourFeatureResults**, bảng đó có 125 dòng. Hai nhóm lịch sử A/B cũ giữ 18 RetrievalRuns, 36 QueryVectors và 80 RetrievalResults.

## 8. Tests lịch sử và kiểm tra mới

| Nội dung | Kết quả | Loại bằng chứng |
| --- | --- | --- |
| tests.log ngày 24/11/2026 | 176 PASS; 140 regression + 19 DB A/B + 17 DB bốn bộ; 0 skip/fail/error | Đọc và đếm log gốc; không chạy lại suite. |
| PRAGMA integrity / FK mới | DB chính/nguồn/backup/restore đều ok; 0 vi phạm | Thực hiện chỉ đọc ngày 26/11/2026. |
| Vector round-trip mới | 5751 byte exact | Thực hiện chỉ đọc, so nguồn artifact. |
| Full ranking mới | 35900 rows exact; 6 query, một unavailable | Thực hiện persist=False. |
| PK/FK/UNIQUE/trigger negative tests | Có tên test và kết quả ok trong log lịch sử | Không ghi dữ liệu sai vào DB nghiệm thu. |
| Numerical oracle độc lập | Một số sai số scalar khác 0, D tối đa khoảng 4,44e-16 | docs/audits/FUSION_AB_C1_C2_NUMERICAL_VERIFICATION.md; không đánh đồng với SQL/file exact. |

## 9. Bảo toàn 19 bảng và backup/restore

| Bảng nguồn | Số dòng nguồn → mới | Chính sách | Mọi dòng nguồn giữ nguyên |
| --- | --- | --- | --- |
| CalibrationCandidates | 1437 → 2874 | append_only | True |
| CalibrationComponents | 2 → 6 | append_only | True |
| CalibrationPairDistances | 40000 → 120000 | append_only | True |
| CalibrationPairs | 20000 → 40000 | append_only | True |
| Calibrations | 1 → 2 | append_only | True |
| DatasetVersions | 1 → 1 | unchanged | True |
| EyeCoordinateSources | 1438 → 1438 | unchanged | True |
| EyeCoordinates | 1441 → 1441 | unchanged | True |
| EyeMeasurementAttempts | 1438 → 1438 | unchanged | True |
| EyeMeasurementBatches | 1 → 1 | unchanged | True |
| FeatureVectors | 2876 → 5752 | append_only | True |
| FeatureVersions | 2 → 4 | append_only | True |
| Images | 1438 → 1438 | unchanged | True |
| NormalizationStages | 3 → 3 | unchanged | True |
| Persons | 407 → 407 | unchanged | True |
| QueryVectors | 36 → 36 | unchanged | True |
| RetrievalResults | 80 → 80 | unchanged | True |
| RetrievalRuns | 18 → 18 | unchanged | True |
| SchemaInfo | 1 → 1 | unchanged | True |

Các tập tuple bản ghi bao gồm BLOB được so sánh đầy đủ. Bảy bảng được phép append-only: FeatureVersions, FeatureVectors, Calibrations, CalibrationComponents, CalibrationCandidates, CalibrationPairs, CalibrationPairDistances. Mười hai bảng còn lại phải bằng hệt tập dòng nguồn. Các schema object nguồn cũng đã được đọc và đối chiếu với inventory cũ trong hồ sơ; báo cáo không ALTER/ghi source.

| File | Hash file | Hash SQL dump | Integrity / FK / count / query |
| --- | --- | --- | --- |
| database\four_feature_v1\backups\portrait_four_features_v1.backup.sqlite3 | 0d40f0fc248813e52590620d52bfe0a68efe8df5a2088c12714f38dae8050949 | 91a1d3b23116345551843257ce03f9b368c0edee45813406e6ca4f679dae0f1b | ok / 0 / equal / equal |
| database\four_feature_v1\restored\portrait_four_features_v1.sqlite3 | 0d40f0fc248813e52590620d52bfe0a68efe8df5a2088c12714f38dae8050949 | 91a1d3b23116345551843257ce03f9b368c0edee45813406e6ca4f679dae0f1b | ok / 0 / equal / equal |

DB chính có cùng SQL dump hash: `91a1d3b23116345551843257ce03f9b368c0edee45813406e6ca4f679dae0f1b`. Kiểm mới so count đủ 27 bảng và full modes của cả sáu query trên mỗi bản. File hash khác nhau giữa DB chính và backup không bị coi nhầm là khác nội dung logic. Không tạo backup/restore mới, không ghi đè snapshot có trước.

## 10. Phạm vi chưa được chứng minh và điểm cần giải trình

| Nội dung | Kết luận được phép / chưa được phép |
| --- | --- |
| Mô tả ba cột trong PDF | PDF §2.5.1 thực sự viết ba cột riêng; implementation dùng dòng theo feature_version. Có thể giải thích ánh xạ logic nhưng không tuyên bố thiết kế cột vật lý đã trùng PDF hoặc đã được giảng viên chấp thuận. |
| Tọa độ mắt | 1441 phép đo đều audit_remeasurement; không chứng minh alignment gốc. |
| Persons | 407 nhãn nguồn, 728 ảnh person_id NULL; không suy ra tổng danh tính đã xác minh. |
| Anatomy / dataset compliance | Parity và byte exact không chứng nhận ROI/anatomy, mapping hình minh họa hoặc toàn bộ tiêu chí dataset. |
| Accuracy | Chưa có relevance ground truth đầy đủ; không kết luận chính xác nhận diện hoặc fusion tốt hơn mọi mode. |
| Quy mô / concurrency | Chưa có benchmark mở rộng hoặc chứng minh phục vụ nhiều người dùng đồng thời. |
| Vector index | Chưa có; Python/NumPy quét vector đã nạp, SQL cung cấp dữ liệu. |
| Ảnh ngoài | Có trong backend hiện hành; upload/vector tạm không thêm gallery SQL. Không dùng hồ sơ gallery-only ngày 24/11 làm bằng chứng cho toàn bộ tính năng mới. |
| Lịch sử web | persist=False, mode=ro, query_only=ON; 6 run/125 result là snapshot lịch sử có sẵn. |
| Transaction | Rollback chỉ trong transaction migration; không khẳng định lỗi sau commit có thể rollback, hoặc importer bốn bộ tự xóa mọi file đích khi lỗi. |
| Backup vận hành | Có snapshot kiểm chứng, chưa có lịch tự động/retention/DR nhiều người dùng. |
| Chuẩn hóa quan hệ | Phân tích khóa và tách bảng thực tế; chưa chứng minh toàn CSDL đạt 3NF. |
| Bảo toàn baseline | Kiểm mới 194 tệp được chọn; hồ sơ 17.915 tệp unchanged là kết quả lịch sử, không được ghi thành phép kiểm mới toàn bộ. |

## 11. Nguồn bắt buộc đã đọc

| File | Byte | SHA-256 |
| --- | --- | --- |
| database\schema.sql | 10288 | 2c48434fdd24e7e4f7c280d2738d5c7364c86eeb07674796f5aabc89f326c98c |
| database\migrations\001_four_features_v1.sql | 6811 | f48ee1916f66aebc7f91b8d3ce4a479d2d08091173f0306bcf6fa62eeff3fba2 |
| database\store.py | 28601 | ddb2792ab8c69193b5665bd66686cb5b83d6411ab44c15ac61a201e3eec80f96 |
| database\four_feature.py | 25122 | 8a88de840ef8dd7206d4d29cd3c1aa112c50bc134e92f124553cf43d383f9463 |
| database\verify_four_feature.py | 11185 | c40b3c3ff7c085a37c987161ab1afb097eab22733cd98c85c3ec3856e4a23fa1 |
| retrieval\fusion_four.py | 12449 | 24c7250c44a89ad117277e793f501b8886eb27400a7dc2c0d89471d6f623cd2b |
| retrieval\search_fusion.py | 6592 | fea09c9bd6d28215df18a9e0457746e5f75fece3554db7b1c3a0a6a7b5bcc880 |
| app\server.py | 16917 | 6095e4b1c01ee10505c5bba5ffdd791005059dd76e81300ae4476cebeb959c15 |
| app\external.py | 16699 | 691551d8fb9f010c326d33a7f1ca3d368cdc695186eeadc00dcc7655d9f063ba |
| app\external_worker.py | 4199 | 322ab3a99c40db647cdccbf9fcdc0d4ac25708db0038f3ffaddb2192498811e4 |
| database\FOUR_FEATURE_INTEGRATION_REPORT.md | 22527 | cfd98d29194aad3dac0a098e28b9daad3fc9e307fd1e00f53a45f735bd115f9c |
| docs\audits\FOUR_FEATURE_DATABASE_VERIFICATION.md | 6395 | 45927314b28b636a8e7e37853841ac0fd57edc744911c75d47ff6a3fe42a371f |
| docs\FUSION_AB_C1_C2_IMPLEMENTATION_REPORT.md | 20579 | a61ca47e01d7d26ad996ee1357e9b74fadcbf2cf5c1a757fc0269482dd144863 |
| docs\audits\FUSION_AB_C1_C2_NUMERICAL_VERIFICATION.md | 7294 | 6fb7ec79812e7f1970171aaca253b00732e9f7b39f5b43cf8f4e502a496d047f |
| database\four_feature_v1\evidence\verification.json | 5479 | 73bbf9542aa4198f6480eb33f14ae95c7ebcbeb38c8f841c15659da55a776684 |
| database\four_feature_v1\evidence\schema_inventory.json | 20129 | 09109666dfd8e7a632b21312c03d75be15643ba8f7fbf6b2619b553030276a3c |
| database\four_feature_v1\evidence\sql_examples_results.json | 11459 | dae8105c18dea224d28d25787bc9efa75b56b9d8dd3a67c0f07d098e31a7c852 |
| database\four_feature_v1\evidence\vector_roundtrip.csv | 710218 | ea0184dc8c39428a75946bf75c521c14a83c5d7af6afc5d553b3835fe5549fe8 |
| database\four_feature_v1\evidence\full_ranking_comparison.csv | 9781032 | 160e58b371f5f55f7f2e38a420c20107a59b48a66d20cd47d15fdf850488b9b0 |
| database\four_feature_v1\evidence\original_table_preservation.json | 2943 | fb7e36522ce6a4288b0e22b485b9182b0804e31cfd94d59c75f8fb58019bb8f9 |
| database\four_feature_v1\evidence\tests.log | 24704 | 2b9d2d5b7a87b422d9f1ef82aa9884b0980012d055e9aea9fb13d04cca3673dd |

Toàn văn PDF và Word khung được trích vào `_database_build/original_pdf_text.txt` và `original_word_text.txt` để truy vết. Inventory evidence cũ chỉ khảo sát phần FourFeature; inventory mới bao phủ đủ 27 bảng, mọi index kể cả autoindex, trigger, view và FK. Các tệp script mới tái hiện quá trình tạo tài liệu được giữ tại `_database_build/`; không phải thay đổi code sản phẩm.

## 12. Kiểm tra tài liệu xuất và bảo toàn cuối

PDF được chuyển trực tiếp từ `DATABASE_REPORT.docx` bằng LibreOffice 26.8.3 (Writer PDF Export). Microsoft Word mở/lưu được bản DOCX ở lần thử đầu nhưng treo khi native PDF export; chỉ tiến trình Word do nhiệm vụ này tạo đã được dừng. Không sử dụng native Word export thành công làm bằng chứng. Gói portable được giải nén, không cài đặt hoặc chạy MSI custom actions, từ gói chính thức: https://download.documentfoundation.org/libreoffice/stable/26.8.3/win/x86_64/LibreOffice_26.8.3_Win_x86-64.msi ; SHA-256 `0e6918c273eabbdbbd800ee0dacbbf130a14c13c2e4cec861b06dd59e015bf94`. `renderer/portable_extract_manifest.json` ghi 19.433 file được dựng đủ, 0 missing. Bộ chuyển đổi và các file cài đặt chỉ phục vụ tạo tài liệu; không thay đổi môi trường Python/CV của dự án.

Sau khi xuất và kiểm tra PDF, gói MSI cùng các thư mục payload/portable tạm đã được dọn khỏi thư mục dựng báo cáo để tránh giữ các tệp công cụ dung lượng lớn. Script giải nén và manifest xác minh được giữ lại; nếu cần tái xuất có thể tải đúng gói/hash nêu trên và dựng lại converter. Các bản Markdown, Word, PDF, hình minh họa và kết quả kiểm chứng không bị xóa.

Nguồn tự động: `_database_build/layout_validation.json`; render các trang tại `_database_build/pages/`; contact sheets tại `_database_build/review/`.

| Chỉ tiêu | Kết quả |
| --- | --- |
| pages | 34 |
| a4_all | True |
| rendered_pages | 34 |
| figure_image_occurrences | 7 |
| missing_content_count | 0 |
| horizontal_margin_violations | [] |
| blank_pages | [] |
| source | DOCX converted to PDF by LibreOffice 26.8.3; PyMuPDF render at 115 dpi |
| visual_review | PASS: all 34 pages reviewed in 6 contact sheets; pages 14 and 22 also inspected at full resolution. Tables, ERD, equations, captions, headers and page numbers remain readable. |
| docx_tables | 29 |
| docx_inline_figures | 7 |
| docx_body_font | Times New Roman, 13 pt, justified |
| docx_margins_cm | {"left": 3, "right": 2, "top": 2, "bottom": 2} |

Kiểm SHA-256 cuối: **194 tệp được bảo vệ, 0 thay đổi**. Chi tiết trước/sau ở `protected_before.json` và `final_preservation.json`. Tập này gồm DB chính/nguồn/backup/restore, PDF/Word gốc, source và evidence bắt buộc; không bao gồm mọi file ngoài repository và không được dùng để khẳng định đã hash lại toàn bộ dataset trong bước cuối.
