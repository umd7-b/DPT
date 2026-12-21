from pathlib import Path
import json, re, sqlite3, math, hashlib
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'reports/_build'
names=['features_blocks.json','database_blocks.json','web_intro_blocks.json','fusion_blocks.json','web_evaluation_blocks.json']
drafts={p:json.loads((OUT/p).read_text(encoding='utf-8')) for p in names}
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
conn=sqlite3.connect((ROOT/'database/four_feature_v1/data/portrait_four_features_v1.sqlite3').as_uri()+'?mode=ro&immutable=1',uri=True)
conn.row_factory=sqlite3.Row
q=dict(conn.execute("SELECT x.* FROM FourFeatureResults x JOIN FourFeatureRuns r USING(run_id) WHERE r.query_image_id='cfd_final_00001' AND x.mode='fusion' AND rank=1").fetchone())
meds={r['feature_name']:r['median'] for r in conn.execute('''SELECT f.feature_name,c.median FROM CalibrationComponents c JOIN FeatureVersions f USING(feature_version) WHERE c.calibration_id IN (SELECT calibration_id FROM FourFeatureCalibrations)''')}
dist_keys={'A':('dA','normalized_a'),'B':('dB','normalized_b'),'C1':('dC1','normalized_c1'),'C2':('dC2','normalized_c2')}
normalized={k:q[a]/(meds[k]+1e-8) for k,(a,b) in dist_keys.items()}
fusion=sum(.25*x for x in normalized.values())
references=[
 ('Báo cáo nền tảng: Xây dựng hệ cơ sở dữ liệu lưu trữ và tìm kiếm ảnh chân dung phụ nữ','csdldpt.pdf','18 trang; nguồn chuẩn của Phần 1–2 và công thức A/B/C1/C2; SHA-256 8d390cbdbf888e0e51870eb2708531598cfdab852a85e87ecdb7a9e8f1d70c80'),
 ('Nghiệm thu A150/B144 report v2','docs/audits/AB_V2_IMPLEMENTATION_REPORT.md','Chuẩn hóa A v2 và B hai giai đoạn, query parity và artifact'),
 ('A150 — kiểm chứng công thức và artifact','docs/audits/A150_FORMULA_VERIFICATION.md','Audit công thức bản trước; đọc cùng nguồn v2 để phân biệt sửa đổi đã nghiệm thu'),
 ('B144 — kiểm chứng công thức, mask và artifact','docs/audits/B144_FORMULA_VERIFICATION.md','Định nghĩa descriptor và giới hạn mask; đọc cùng nguồn v2'),
 ('C1 LBP236 — triển khai toàn bộ dataset với ROI v0.4','docs/C1_FULL_IMPLEMENTATION_REPORT.md','C1 full_v04, ràng buộc spec/ROI và giới hạn giải phẫu'),
 ('C1 toàn kho v0.4 — kiểm chứng số học','docs/audits/C1_FULL_NUMERICAL_VERIFICATION.md','Oracle histogram, khoảng cách và hồi quy C1'),
 ('C1_ROI_ANATOMICAL_CANDIDATE_v0.4.0','outputs/C1_lbp/roi_remediation_v0_4/candidate_contract_v0_4.json','Contract ROI triển khai; content SHA-256 c6d839d420e03555a5e34a5ae9c5b02a3a5e6a6e8e456310576c11215031bb39'),
 ('C2 Root-HOG324 — triển khai và truy vấn toàn kho','docs/C2_FULL_IMPLEMENTATION_REPORT.md','Bộ Root-HOG324, crop khóa và ví dụ số học'),
 ('C2 Root-HOG324 — đặc tả triển khai v1','docs/C2_ROOT_HOG_324_SPEC.md','Phân biệt công thức PDF và convention triển khai'),
 ('C2 Root-HOG324 — kiểm chứng số học độc lập','docs/audits/C2_NUMERICAL_VERIFICATION.md','Gradient/cell/block/Root/L2 và scalar oracle'),
 ('Fusion A150 + B144 + C1_236 + C2_324 — triển khai','docs/FUSION_AB_C1_C2_IMPLEMENTATION_REPORT.md','Median normalization, trọng số và năm chế độ Top-5'),
 ('Fusion bốn vector — kiểm chứng số học độc lập','docs/audits/FUSION_AB_C1_C2_NUMERICAL_VERIFICATION.md','Hiệu chuẩn 20000 cặp, khoảng cách và full ranking'),
 ('SQLite — tích hợp fusion A150/B144/C1_236/C2_324','database/FOUR_FEATURE_INTEGRATION_REPORT.md','Lược đồ thực tế, migration, BLOB, lịch sử và backup'),
 ('SQLite bốn bộ — kiểm chứng tích hợp','docs/audits/FOUR_FEATURE_DATABASE_VERIFICATION.md','5751 vector round-trip, 35900 dòng parity và ràng buộc SQL'),
 ('Import ảnh ngoài → crop 256×256 → truy vấn bốn bộ','docs/EXTERNAL_IMAGE_SEARCH_IMPLEMENTATION_REPORT.md','Web App, worker thật, preview, oracle và kiểm browser'),
 ('Kiểm tra dataset cuối trước Bộ C','docs/audits/DATASET_FINAL_REVIEW.md','Metadata nguồn, 407 Persons/728 HF, vi phạm và số liệu chưa đủ bằng chứng'),
 ('Dataset — đối chiếu §1.1–1.3','docs/audits/DATASET_REPORT_COMPLIANCE.md','Số đo toàn kho; IPD centroid/iris, pose và giới hạn tiền xử lý'),
 ('Kiểm tra cuối mapping và A2 của Bộ A','docs/audits/A_MAPPING_FINAL_REVIEW.md','Mapping 478→68, topology và endpoint còn UNVERIFIED'),
]
reference_blocks=[dict(type='heading',level=1,text='TÀI LIỆU THAM KHẢO'),dict(type='p',text='Các nguồn dưới đây là tài liệu nền tảng và hồ sơ kỹ thuật nội bộ của dự án, được đối chiếu ngày 25/11/2026. Đường dẫn tương đối dùng để định vị trong bộ source bàn giao, không phải liên kết công khai. Tên các báo cáo audit phản ánh giai đoạn kiểm tra; kết luận hiện hành được xác định bằng version, artifact và verification tương ứng, không chỉ bằng tiêu đề tài liệu.')]
reference_blocks.extend(dict(type='p',text=f'[{i}] Hồ sơ dự án (2026). {title}. Tệp: {path}. {description}.') for i,(title,path,description) in enumerate(references,1))
(OUT/'references_blocks.json').write_text(json.dumps(reference_blocks,ensure_ascii=False,indent=2),encoding='utf-8')

tables=[]
figures=[]
for fname,bb in drafts.items():
 for i,b in enumerate(bb):
  if b['type']=='table':
   adjacent=' '.join(x.get('text','') for x in bb[max(0,i-2):min(len(bb),i+3)] if x['type']=='p')
   tables.append(dict(file=fname,index=i,caption=b['caption'],adjacent_source_or_explanation=adjacent))
  if b['type']=='figure':figures.append(dict(file=fname,index=i,path=b['path'],exists=(ROOT/b['path']).is_file(),caption=b['caption']))

findings=[
 dict(id='R1',severity='required_presentation_fix',location='reports/assets/erd_3_7b.png; erd_3_7c.png',finding='Một số tên bảng/PK/FK tràn khỏi hộp; nhãn cardinality bị đường/hộp che. Ảnh đã xem trực quan.',action='Wrap tiêu đề và khóa ghép, tăng chiều rộng ô hoặc chia lược đồ; render lại ở kích thước 6.1 inch trước nghiệm thu.'),
 dict(id='R2',severity='required_integration_update',location='web_evaluation_blocks.json §4.8.4; database_fusion_evidence.json benchmark',finding='Bảng4.9 ghi SQL/query chưa đo, nhưng evidence mới có benchmark read-only.',action='Bổ sung load median0.6243063 s và warm query median0.01589325 s theo đúng protocol; giữ A/B/C1/C2/import chưa đo riêng; không diễn giải suite timing thành latency.'),
 dict(id='R3',severity='presentation_fix',location='fusion_blocks.json Hình4.4/4.3; database_blocks.json Bảng3.8/3.9',finding='Thứ tự hình 4.4 xuất hiện trước4.3; thiếu số bảng3.7.',action='Đổi query/candidate thành Hình4.3 và comparison thành Hình4.4; đổi Bảng3.8→3.7 và3.9→3.8, cập nhật tham chiếu.'),
 dict(id='R4',severity='source_path_fix',location='features_blocks.json Bảng3.1 http.server module',finding='Đường dẫn app/app.js không tồn tại; tệp thật là app/static/app.js.',action='Chỉnh đúng đường dẫn trong bảng khi tích hợp.'),
 dict(id='R5',severity='recommended_academic_clarification',location='original_docx_text.txt paragraph0157; new §3.2/§3.8',finding='Bản gốc nói bốn vector nhưng lưu ba cột. Bản mới mô tả đúng3 nhóm/4 vector nhưng chưa nêu trực tiếp rằng ba cột là cách diễn đạt khái niệm cũ.',action='Giữ nguyên câu Phần2; thêm câu lưu ý ở3.2 hoặc3.8: schema thật dùng FeatureVectors theo image_id/version, không triển khai ba cột vật lý.'),
 dict(id='R6',severity='recommended_academic_clarification',location='original §1.1–1.3; new §4.8.5',finding='Giới hạn1135/407 đã có. Các số legacy IPD29.45%,18–60 tuổi,yaw/pitch<5°,PNG chất lượng95 và alignment gốc vẫn cần note chưa xác minh; audit IPD centroid median30.66187965%, iris30.74760477%.',action='Thêm đoạn ngắn nêu chênh lệch phép đo proxy và định nghĩa tâm mắt; không sửa dữ liệu/công thức/số legacy để ép khớp; không coi proxy là ground truth.'),
 dict(id='R7',severity='integration_gate',location='final DOCX/PDF',finding='Review này kiểm nội dung JSON/source, chưa thay thế kiểm toàn bộ trang Word/PDF.',action='Bảo toàn Phần1/2, bìa/thành viên; cập nhật scope+TOC, thêm yêu cầu3/4, render mọi trang và kiểm heading/table/figure/equation/page numbers.'),
]
for item in findings:
 item['resolution_status']='RESOLVED_IN_CURRENT_DRAFT' if item['id'] in {'R1','R4','R5','R6'} else 'PENDING_ROOT_INTEGRATION_OR_RENDER'
 if item['id']=='R1':item['resolution']='DB agent regenerated ERD assets; reviewer reopened3.7b/c and confirmed wrapped keys/headings fit boxes.'
 if item['id']=='R4':item['resolution']='Changed own technology table to app/static/app.js.'
 if item['id']=='R5':item['resolution']='Section3.2 explicitly distinguishes preserved legacy three-column wording from current FeatureVectors rows/version.'
 if item['id']=='R6':item['resolution']='Added concise provenance-limit paragraph to3.7 with both IPD definitions, source audit, PNG95/age/pose/alignment limits.'
requirements=[
 ('3.1','Môi trường và version','features_blocks.json','PASS, chỉ cần sửa path R4'),
 ('3.2','Kiến trúc trích xuất/module','features_blocks.json + sơ đồ Hình3.1 từ root','PASS nội dung; kiểm hình khi tích hợp'),
 ('3.3–3.6','A/B/C1/C2 thực tế, hình và số','features_blocks.json + features_evidence.json','PASS'),
 ('3.7','5751 vector/5752 trạng thái/missing_B','features_blocks.json + SELECT SQLite','PASS'),
 ('3.8','Schema/ERD thật','database_blocks.json + SQLite PRAGMA','PASS nội dung; hình cần R1'),
 ('3.9–3.10','SQL, byte round-trip, parity, backup','database_blocks.json + database_fusion_evidence.json','PASS'),
 ('4a','Hai sơ đồ tìm kiếm và bảng input/output','web_intro_blocks.json + sơ đồ từ root','PASS nội dung; render diagram gate'),
 ('4b','Vector thật, khoảng cách, median vàD','fusion_blocks.json + SELECT read-only','PASS'),
 ('4.5','Top5 năm mode từ comparison thật','fusion_blocks.json + comparison.png','PASS'),
 ('4.6','Import/crop/preview/extract/result screenshot','web_evaluation_blocks.json + real captures','PASS; scope fixture phân biệt rõ'),
 ('4.7','Tests có nguồn và tách overlap','web_evaluation_blocks.json + logs','PASS; 260 distinct Python tests hợp nhất đúng2 venv'),
 ('4c','Đánh giá đúng đắn, coverage,retrieval,hiệu năng,hạn chế','web_evaluation_blocks.json','PASS nội dung; cập nhật benchmark R2 và note R6'),
]
audit=dict(status='CONTENT_REVIEW_PASS_WITH_INTEGRATION_FINDINGS',date_local='2026-11-25',timezone='Asia/Saigon',reviewed_files=names,
 drafts_sha256={n:digest(OUT/n) for n in names},references_file='reports/_build/references_blocks.json',
 findings=findings,requirements=[dict(section=s,requirement=r,evidence=e,status=t) for s,r,e,t in requirements],
 independent_numeric_check=dict(query='cfd_final_00001',candidate=q['image_id'],medians=meds,raw_distances={k:q[a] for k,(a,b) in dist_keys.items()},
 normalized_recomputed=normalized,normalized_SQL={k:q[b] for k,(a,b) in dist_keys.items()},normalized_exact=all(normalized[k]==q[b] for k,(a,b) in dist_keys.items()),D_recomputed=fusion,D_SQL=q['D'],D_exact=fusion==q['D']),
 confirmed_test_counts=dict(tests_suite=196,pass_in_venv311=194,skip_in_venv311=2,database=36,app_final=28,uniface=8,uniface_repeated=6,uniface_covers_skips=2,distinct_passed_union=260,
 sources=['app/evidence/external_v1/regression_tests.json','app/evidence/external_v1/app_final_tests.json','app/evidence/external_v1/uniface_tests.log']),
 original_inconsistencies=[dict(paragraph=157,text='bốn vector ứng với ba bộ thuộc tính, lưu thành ba cột riêng',preserve=True),dict(paragraph=30,text='1135 người phân biệt;303 ảnh cảm xúc',status='UNVERIFIED toàn kho;407 source-scoped CFD person IDs,728 HF unknown'),dict(paragraph=42,text='IPD median29.45%,min27.23%,max32.61%,eye y40%',status='Nguồn audit đo centroid/iris khác; không sửalegacy, cần ghi giới hạn'),dict(paragraph=30,text='PNG(chất lượng95)',status='Thiếu provenance encoder; không suy nénPNG từquality95')],
 table_source_review=tables,figures=figures,all_figure_files_exist=all(f['exists'] for f in figures),
 scientific_claim_review=dict(no_fabricated_accuracy=True,relevance_metrics_not_claimed=True,ROI_anatomy_provisional_explicit=True,manual_crop_not_historical_alignment=True,equal_weights_experimental_explicit=True,missing_no_zero_fill_explicit=True,full_ranking_vs_saved125_distinguished=True,original_formula_unchanged_in_drafts=True))
(OUT/'academic_review.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'status':audit['status'],'findings':len(findings),'references':len(references),'numeric_check':audit['independent_numeric_check'],'figure_files_exist':audit['all_figure_files_exist']},ensure_ascii=False,indent=2))
