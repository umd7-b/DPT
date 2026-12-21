"""Evidence-backed academic report blocks; does not modify application sources."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'reports/_build'
OUT.mkdir(parents=True,exist_ok=True)

def heading(text,level=2):return dict(type='heading',level=level,text=text)
def p(text):return dict(type='p',text=text)
def table(caption,headers,rows):return dict(type='table',caption=caption,headers=headers,rows=rows)
def figure(path,caption,width=6.1):return dict(type='figure',path=path,caption=caption,width_inches=width)

intro=[
heading('4.1. Mục tiêu và yêu cầu hệ thống'),
p('Hệ thống tiếp nhận một ảnh truy vấn chân dung và trả về năm ảnh gần nhất theo biểu diễn hình học, màu sắc, kết cấu hoặc hướng biên đã xây dựng. Người dùng có thể chọn một ảnh trong gallery hoặc import một ảnh tạm từ máy tính. Với ảnh gallery, hệ thống dùng vector đã lưu trong SQLite; với ảnh import, hệ thống chạy các bộ trích xuất thật trên ảnh crop được xác nhận. Đầu ra gồm ảnh truy vấn, năm ảnh kết quả, thứ hạng, tên tệp, khoảng cách thành phần và điểm Fusion khi đủ điều kiện.'),
p('Kết quả được sắp theo khoảng cách tăng dần; nếu khoảng cách bằng nhau, image_id quyết định thứ tự để có kết quả tái lập. Theo hệ đặc trưng đang xét, thứ tự này tương ứng mức tương đồng giảm dần. Đây là bài toán truy hồi ảnh tương đồng, không phải bằng chứng năm kết quả có cùng danh tính. Phiên bản giao diện dùng Top-5; API cho phép top_k từ 1 đến 20.'),
p('Ảnh import phải giải mã được thành một ảnh PNG/JPEG/WebP tĩnh, không vượt 10 MiB, 16 triệu pixel hoặc cạnh 8192 pixel. Vùng crop là hình vuông có tọa độ nguyên, nằm hoàn toàn trong ảnh sau xử lý EXIF; ảnh cuối có kích thước 256×256. Bước kiểm số mặt từ chối trường hợp không có mặt hoặc có nhiều mặt. Nếu thiếu một bộ đặc trưng, phiên bản Web App hiện tại trả trạng thái không đủ điều kiện, không tạo vector giả hoặc tự chia lại trọng số. Ngoài lỗi ảnh/crop, backend còn phát hiện sai phiên bản model, schema, normalization stats hoặc snapshot SQLite.'),
p('Ứng dụng Portrait Atlas chạy cục bộ tại 127.0.0.1 bằng HTTP server chuẩn của Python và HTML/CSS/JavaScript. Hai đường truy vấn dùng chung gallery gồm 1437 ảnh đủ bốn bộ. Với ảnh gallery đầy đủ, loại chính image_id truy vấn còn 1436 ứng viên. Với ảnh import, chỉ loại ảnh gallery có SHA-256 trùng tệp PNG cuối; ảnh khác bytes không bị loại chỉ vì có cùng tên hoặc cùng nội dung nhìn thấy. Nguồn triển khai: app/server.py, app/external.py, app/external_config.py và app/static/.'),
heading('4.2. Sơ đồ khối và dữ liệu vào/ra của hệ thống — yêu cầu 4a'),
p('Hình 4.1 thể hiện cấu trúc đang vận hành. Frontend gửi dữ liệu qua API cục bộ; PortraitService xác thực snapshot rồi tạo SqlFourGallery từ SQLite. Vector gallery và tham số hiệu chuẩn được đọc, kiểm tra và giữ trong RAM khi khởi động. Từng request vẫn mở kết nối chỉ đọc; gallery search gọi database.four_feature.query với persist=False. Nhánh import tạo vector query riêng rồi tái sử dụng component_distances và combine của retrieval/fusion_four.py. Vì vậy, giao diện hiển thị đúng kết quả backend, không dựng lại thứ hạng bằng JavaScript.'),
figure('reports/assets/search_architecture.png','Hình 4.1. Sơ đồ nguyên lý kiến trúc tìm kiếm từ source Web App, SQL API và Fusion hiện có.'),
p('Hình 4.2 mô tả trình tự xử lý ảnh mới. Preview là PNG 256×256 do backend tạo và cũng là tệp các worker đọc. Confirm Crop chỉ chấp nhận revision hiện tại, tránh trích xuất trên crop cũ. Worker A/C1/C2 chạy trong .venv311, worker B v2 chạy trong .venv-uniface; tham số chuẩn hóa được đóng băng từ kho, không fit lại theo ảnh truy vấn. Tất cả vector phải đúng kích thước, float64 hữu hạn và đúng phiên bản trước khi tính khoảng cách. Các nhánh lỗi dừng và xóa kết quả cũ; thiếu một bộ không chuyển sang Fusion ba bộ.'),
figure('reports/assets/external_query_flow.png','Hình 4.2. Sơ đồ nguyên lý xử lý query import, gồm các nhánh crop lỗi, không mặt/nhiều mặt và thiếu đặc trưng.'),
table('Bảng 4.1. Hợp đồng dữ liệu và chức năng từng module của luồng tìm kiếm.',
['Module','Chức năng','Input','Output','Code triển khai'],[
['Giao diện','Chọn query, crop, mode và trọng số','ID/tên ảnh hoặc PNG/JPEG/WebP','HTTP request; Top-5 và bảng điểm','app/static/app.js; crop.js'],
['API và dịch vụ','Kiểm tra request; điều phối','JSON/bytes; top_k; 4 trọng số','JSON trạng thái/kết quả','app/server.py'],
['Upload/EXIF','Kiểm định dạng, xoay EXIF, RGB','Bytes ảnh, MIME; kích thước gốc','Ảnh RGB uint8 H×W×3; metadata','app/external.py: decode'],
['Crop/preview','Crop vuông nguyên, bicubic, confirm','RGB; x,y,size,revision','PNG 256×256 RGB; SHA-256','crop_image; ExternalStore'],
['Kiểm số mặt','Cùng model; cap5 để kiểm số mặt','BGR uint8 256×256×3','0/1/nhiều mặt; nhánh lỗi','external_worker.native_points'],
['Landmark/A','cap1; 478→68; A150; Z-score','BGR uint8; landmarks478 float32','A150 float64; receipt stats','app/external_worker.py; A_geometry'],
['B v2','Parser; da/tóc; hai stage chuẩn hóa','BGR uint8; model/stats đóng băng','B144 float64 hoặc missing_B','retrieval/ab_query_worker_v2.py'],
['C1','Bốn ROI v0.4; LBP NRI59; L1/vùng','BGR; landmarks478 float32','C1_236 float64; counts','features/C1_lbp/src/lbp236.py'],
['C2','ROI160×192; Root-HOG','BGR uint8 256×256×3','C2_324 float64','features/C2_hog/src/root_hog.py'],
['SQLite/gallery','Đọc vector, version, calibration','Snapshot SQLite chỉ đọc','Ma trận N×150/144/236/324 float64; 4 median','database/four_feature.py'],
['Khoảng cách','Euclid A/B/C2; Chi-square C1','Query 4 vector; gallery N=1437','4 mảng khoảng cách float64','fusion_four.component_distances'],
['Chuẩn hóa/Fusion','Chia median+ε; tổng có trọng số','4 khoảng cách; 4 median; weights','4 normalized distances; D','fusion_four.combine'],
['Xếp hạng','Loại self; sort(score,image_id)','Score từng mode; ID, metadata','5 bản ghi/mode, tối đa 25 khi so sánh','four_feature.query; rank_external'],
['Trình bày','Hiển thị ảnh và giải thích số học','JSON kết quả; media theo ID','Query, rank, ảnh, raw/normalized/D','app/static/app.js']]),
p('Bảng 4.1 làm rõ sự khác biệt giữa ảnh RGB được trao đổi qua PNG và ảnh BGR mà OpenCV đọc trong worker. Lần kiểm số mặt dùng num_faces=5; lần lấy descriptor vẫn dùng num_faces=1 để giữ hành vi của bộ A đã khóa. Hai lần dùng cùng model MediaPipe, không coi việc detector trả một mặt là chứng nhận ảnh đáp ứng mọi điều kiện dataset. Crop thủ công và bicubic là luồng tiền xử lý hiện có; hệ thống ghi alignment_applied=False cho query import, chưa tái hiện hoặc chứng nhận alignment hai mắt của dữ liệu lịch sử.'),
]

eval_blocks=[
heading('4.6. Truy vấn bằng ảnh import từ bên ngoài gallery'),
p('Người dùng chuyển từ Gallery sang Import từ máy, chọn tệp hoặc kéo thả PNG/JPEG/WebP, chọn vùng vuông, kiểm tra preview rồi nhấn Confirm Crop. Kéo khung thay vị trí, kéo góc thay cạnh; zoom/pan chỉ hỗ trợ quan sát. Tọa độ x,y,size luôn tính trên ảnh gốc sau EXIF. Backend resize bằng Pillow.Image.Resampling.BICUBIC về 256×256, loại metadata màu khỏi PNG preview, ghép alpha trên nền trắng và dùng đúng PNG đó để trích đặc trưng. Các chi tiết này thuộc quy ước triển khai EXIF_TRANSPOSE_RGB_INTEGER_SQUARE_PIL_BICUBIC256_v1; không thay thế công thức đặc trưng của báo cáo gốc.'),
p('Sau xác nhận, giao diện chuyển qua các trạng thái Extracting features, Searching và Completed. Một queue chạy worker .venv311 để trích A/C1/C2 thật, sau đó worker B v2 trong .venv-uniface; receipt kiểm model/schema/hash của stats đóng băng trước khi xếp hạng. Query giữ image_id=None, không thêm ảnh/vector vào SQLite và không lưu lịch sử. Các phiên tạm dùng UUID, TTL 30 phút khi không bận; đổi ảnh sẽ xóa phiên cũ. Web App hiện dành cho demo cục bộ, chưa có đăng nhập hoặc triển khai Internet.'),
p('Các Hình 4.5–4.9 là ảnh chụp chương trình đang chạy, không phải mockup. Hình 4.5 cho thấy trang ứng dụng ở chế độ import; Hình 4.6 là công cụ crop cùng preview của backend. Hình 4.7 ghi nhận preview sau xác nhận. Hình 4.8 chụp đúng lúc các worker đang trích xuất và vùng kết quả đã được xóa; Hình 4.9 là kết quả hoàn tất của mẫu crop được kiểm bằng oracle độc lập.'),
figure('reports/assets/web_import_ready.png','Hình 4.5. Kết quả thực nghiệm: trang Web App và chức năng chọn/kéo thả ảnh import. Ảnh chụp trực tiếp khi lập báo cáo; source app/static/.'),
figure('app/evidence/external_v1/screenshots/crop_zoom_pan.png','Hình 4.6. Kết quả thực nghiệm: crop vuông bằng chuột, zoom/pan và preview 256×256 do backend tạo. Nguồn: app/evidence/external_v1/screenshots/crop_zoom_pan.png.'),
figure('app/evidence/external_v1/screenshots/confirmed_256.png','Hình 4.7. Kết quả thực nghiệm: query 256×256 sau Confirm Crop, sẵn sàng trích xuất. Nguồn: app/evidence/external_v1/screenshots/confirmed_256.png.'),
figure('reports/assets/web_extracting_real.png','Hình 4.8. Kết quả thực nghiệm: trạng thái Extracting features của worker thật; chưa hiển thị Top-5 cho query mới. Receipt: reports/_build/captured_external_state.json.'),
figure('app/evidence/external_v1/screenshots/external_fusion.png','Hình 4.9. Kết quả thực nghiệm: Top-5 Fusion sau crop x=13, y=6, size=221 từ ảnh CFD00001. Nguồn: app/evidence/external_v1/screenshots/external_fusion.png.'),
p('Bằng chứng external query hiện có gồm hai loại fixture có truy vết từ cfd_final_00001.png. Mẫu thứ nhất chỉ mã hóa lại PNG với metadata/tên tệp khác; bytes khác catalog nhưng pixel giữ nguyên. Bốn vector trích lại đều có max absolute difference bằng 0 so với vector gallery trong đúng model/runtime của lần kiểm; 1437 ứng viên và năm Top-5 khớp oracle scalar. Đây là kiểm tra parity của pipeline, không đo khả năng khái quát với người mới.'),
p('Mẫu thứ hai được crop bằng chuột thật trên Chrome tại x=13, y=6, size=221 rồi resize về 256×256. Bốn vector được trích từ pixel mới; SHA-256 của pixel BGR trình duyệt đọc lại khớp worker: 9c893e0745cfb4492a787059f26d70e7ba66ca390142e2af65acca46709eedf2. Top-1 là ảnh gốc cfd_final_00001.png vì PNG cuối không trùng bytes gallery; hành vi này phù hợp quy tắc loại self theo hash. Bảng 4.6 ghi lại Top-5 từ browser_query_result.json, không phải số liệu giả lập.'),
table('Bảng 4.6. Top-5 Fusion của query crop lại từ CFD00001; wA=wB=wC1=wC2=0,25.',
['Hạng','Tên ảnh','dA','dB','dC1','dC2','D'],[]),
p('Cả hai mẫu đều dẫn xuất từ ảnh đã thuộc dataset. Hồ sơ hiện chưa cung cấp thử nghiệm có nhãn relevance với ảnh chân dung hoàn toàn mới, chưa xuất hiện trong dataset. Vì vậy, kết quả trên chỉ chứng minh đường import → crop → trích xuất thật → tìm kiếm đã hoạt động và nhất quán số học, chưa chứng minh độ chính xác truy hồi trên ảnh ngoài tự nhiên hoặc nhận diện người mới. Ảnh minh họa lấy từ chính bộ dữ liệu và evidence sẵn có; không bổ sung ảnh người từ nguồn ngoài không rõ quyền sử dụng.'),
heading('4.7. Kết quả kiểm thử hệ thống'),
p('Việc kiểm thử được chia thành kiểm tra số học đặc trưng/Fusion, tính toàn vẹn lưu trữ, API và thao tác trình duyệt. Bảng 4.7 tổng hợp các lần kiểm đã có log/artifact. Số vector, số cặp hiệu chuẩn và số dòng thứ hạng là lượng dữ liệu đối chiếu, không phải số test độc lập. Lần nghiệm thu gallery trước đây có 190 test và 12 kiểm tra browser; đây là mốc lịch sử được giữ nguyên, không cộng với lần hồi quy mở rộng để tăng tổng.'),
table('Bảng 4.7. Phạm vi và kết quả kiểm thử có bằng chứng.',
['Thành phần','Nội dung kiểm thử','Số test/phạm vi','Kết quả','Nguồn bằng chứng'],[
['Đặc trưng/Fusion và hồi quy','Công thức, shape, schema, calibration, ranking; các bài kiểm sẵn có','196 test trong tests','194 PASS; 2 skip cần UniFace','external_v1/regression_tests.json; tests_tests.log'],
['SQLite','SQL/constraints, BLOB round-trip, truy vấn, backup/restore','36 test','PASS; không failure/error/skip','external_v1/database_tests_tests.log'],
['Web/API','14 gallery cũ và 14 external mới; upload/crop, lỗi, real extraction','28 test','PASS; bản log cuối thay mốc 27','external_v1/app_final_tests.json; app_tests_tests.log'],
['UniFace runtime','Kiểm batch, weights, sampling và hai test thiếu dependency ở .venv311','8 test','8 PASS; 6 chạy lặp, 2 bù skip','external_v1/uniface_tests.log'],
['Oracle external','A/B hai stage; C1 counts/L1; C2; khoảng cách và năm ranking','2 fixture; 1437 ứng viên/fixture','Năm Top-5 khớp; max sai số distance 3,553×10⁻¹⁵','external_v1/numerical_verification.json'],
['Browser external','File picker, crop chuột, pixel parity, năm mode, weights, lỗi, gallery parity','8 nhóm kiểm tra','PASS; không JavaScript exception','external_v1/browser_verification.json'],
['Browser crop','PNG/JPEG/WebP, EXIF6; các biên; drag/drop; mobile390px','8 nhóm; 7 fixture; 28 vị trí biên','PASS; preview đúng bytes; không tràn ngang','external_v1/crop_browser_verification.json'],
['Bảo toàn dữ liệu','Hash nguồn/dataset/extractor/vector/stats/calibration/SQLite','18051 file được bảo vệ','Không thay đổi; history vẫn 6 runs/125 results','external_v1/final_manifest.json; protected_after.json']]),
p('Các đường dẫn external_v1 trong Bảng 4.7 có gốc app/evidence/. Số test Python phân biệt đã PASS khi hợp nhất đúng hai môi trường là 260 = 196 + 36 + 28: hai test bị skip ở .venv311 được chạy thành công trong .venv-uniface; sáu test UniFace còn lại là lần chạy lặp nên không cộng thêm. app_final_tests.json xác nhận 28 test ở lần cuối, trong khi regression_tests.json ghi 27 ở lần trước khi bổ sung kiểm alpha/metadata. Hai mốc này phản ánh diễn tiến kiểm thử, không phải số liệu mâu thuẫn bị tự sửa.'),
p('Oracle external đối chiếu cả cấu trúc và giá trị: bốn vector float64 có kích thước 150/144/236/324; A/B/C1 sai số tối đa 0 và C2 sai số 1,388×10⁻¹⁷ so với phép tính độc lập. Bốn histogram C1 có tổng L1 bằng 1 trong sai số làm tròn. Kiểm browser dùng Chrome 158.0.8127.38, desktop 1600×1100 và mobile 390×844; tám nhóm external và tám nhóm crop được ghi riêng, không đổi tên thành số test Python. Lần gallery cũ dùng Chromium/Brave 158.0.8127.42. Kết luận pixel parity dùng lần Chrome đã đạt đối chiếu chính xác; không lấy lần thử browser có sai lệch canvas làm bằng chứng tương đương pixel.'),
heading('4.8. Đánh giá kết quả — yêu cầu 4c'),
heading('4.8.1. Tính đúng đắn và tính nhất quán',3),
p('Các phép kiểm đã xác nhận cấu trúc 150/144/236/324 chiều, chuẩn hóa A/B đúng stats đã khóa, L1 riêng của bốn vùng C1 và L2 của C2. Khoảng cách Euclid/Chi-square, hệ số 0,5 của C1, phép chia median+epsilon và tổng Fusion được đối chiếu với oracle độc lập. Round-trip BLOB giữ nguyên bytes của 5751 vector hợp lệ; kiểm ranking trên 35900 dòng cho thấy việc đưa vector vào SQLite không đổi thứ hạng. Những bằng chứng này chứng minh tính nhất quán giữa thuật toán đã cài, artifact và lớp lưu trữ, nhưng không tự chứng minh các mốc hình học hoặc ROI chính xác tuyệt đối về giải phẫu.'),
p('Parity query/gallery trên mẫu mã hóa lại cùng pixel và parity crop/browser/worker cho thấy luồng ảnh mới tái sử dụng đúng extractor, stats và gallery. Các kiểm tra lặp, đổi trọng số và sort theo image_id bảo đảm Top-5 tái lập trong điều kiện đã kiểm. Phạm vi chứng minh gắn với phiên bản model, dữ liệu và runtime được ghi nhận; không suy rộng thành cam kết bitwise khi thay môi trường hoặc thay tiền xử lý.'),
heading('4.8.2. Độ bao phủ dữ liệu và xử lý thiếu đặc trưng',3),
p('Kho hiện có 1438 ảnh, trong đó 1437 ảnh đủ A/B/C1/C2, tương ứng 1437/1438×100 = 99,93046%. Tổng số vector hợp lệ là 5751 trên 5752 trạng thái có thể có; thiếu duy nhất B ở hf_merged_00209.png vì vùng tóc không đủ điều kiện. A/C1/C2 của ảnh này vẫn hợp lệ. Không zero-fill, không xóa ảnh để che thiếu dữ liệu và không coi thiếu B là bằng chứng mô hình segmentation sai khi chưa có ground truth tóc.'),
p('Để so sánh công bằng năm chế độ trong phiên bản bốn bộ, hệ thống dùng cùng giao pool 1437 ảnh. Query gallery thiếu B trả fusion_unavailable; query import thiếu bất kỳ bộ nào cũng chưa có kết quả riêng trong phiên bản giao diện hiện tại. Đây là quy tắc khả dụng đã cài đặt, không phải tuyên bố rằng một độ đo đơn lẻ không thể định nghĩa trên các bộ còn lại.'),
heading('4.8.3. Kết quả truy hồi và vai trò từng bộ đặc trưng',3),
p('So sánh các dãy Top-5 ở mục 4.5 cho thấy thứ hạng thay đổi khi dùng các loại thông tin khác nhau. Bộ A ưu tiên cấu trúc tọa độ và tỷ lệ khuôn mặt; B ưu tiên phân bố màu da/tóc; C1 phản ánh mẫu kết cấu trong bốn ROI; C2 phản ánh phân bố hướng biên của crop cố định. Fusion kết hợp khoảng cách đã đưa về thang median, nên một ảnh có thể được tăng hạng khi tương đối gần ở nhiều thành phần. Nhận xét này giải thích cơ chế từ chính số liệu thành phần, không khẳng định Fusion luôn cho ảnh cùng người hoặc chất lượng cao hơn.'),
table('Bảng 4.8. Ưu điểm và giới hạn khi diễn giải năm phương pháp truy hồi.',
['Phương pháp','Thông tin nổi bật','Ưu điểm trong thiết kế','Giới hạn cần lưu ý'],[
['A150','Hình học landmark và tỷ lệ','Biểu diễn cấu trúc mặt rõ, dễ đối chiếu chiều','Phụ thuộc detection, mapping, tư thế và biểu cảm'],
['B144','HSV, Lab, Hue của da/tóc','Mô tả màu theo vùng có ngữ nghĩa','Nhạy ánh sáng/parser; thiếu tóc làm thiếu B'],
['C1_236','LBP bốn ROI','Histogram cục bộ và độ đo Chi-square rõ ràng','ROI v0.4 còn anatomy provisional; che khuất ảnh hưởng texture'],
['C2_324','Hướng biên trên ROI cố định','Cấu trúc cell/block và Root/L2 có kiểm chứng','Nhạy crop/alignment và đường biên ngoài vùng mặt'],
['Fusion','Bốn khoảng cách chia median','Cân thang các bộ và cho phép giải thích từng thành phần','Weights0,25 thử nghiệm; cần đủ4 bộ; chưa có đánh giá relevance']]),
p('Hiện chưa có bộ nhãn relevance hoặc person identity đầy đủ, đáng tin cậy cho toàn bộ gallery và các ảnh query độc lập. Vì vậy không tính Precision@5, Recall@5, mAP hay Hit@5, không dùng điểm Fusion làm xác suất nhận diện và không suy từ việc ảnh dẫn xuất truy hồi được ảnh gốc thành độ chính xác định danh. Đánh giá chất lượng truy hồi cần giao thức và ground truth bổ sung; các kiểm hiện tại tập trung vào tính đúng đắn kỹ thuật.'),
heading('4.8.4. Hiệu năng và phạm vi phép đo',3),
p('Log regression_tests.json ghi thời gian 12,453 s cho suite tests, 27,063 s cho database/tests và 18,375 s cho app/tests ở mốc 27 test. Đây là thời gian chạy suite, có cả setup, fault injection và nhiều truy vấn; không được chia trung bình rồi gọi là độ trễ một truy vấn. Evidence hiện không ghi timer riêng cho trích A/B/C1/C2 hoặc tổng thời gian một ảnh import theo cùng giao thức benchmark.'),
table('Bảng 4.9. Trạng thái phép đo hiệu năng có thể kết luận từ evidence hiện có.',
['Công đoạn','Số đo hiện có','Phạm vi diễn giải'],[
['Trích A150','Chưa đo riêng','Không suy từ thời gian cả worker A/C1/C2'],
['Trích B144','Chưa đo riêng','Worker/khởi tạo parser có chi phí riêng'],
['Trích C1_236','Chưa đo riêng','Chưa có n lần và thống kê mô tả'],
['Trích C2_324','Chưa đo riêng','Chưa có n lần và thống kê mô tả'],
['SQLite: load và kiểm tra','Median 624,306 ms; min 324,955 / max 656,206 ms','1 warm-up + 5 lần; decode 5751 vector và kiểm 80000 khoảng cách calibration'],
['Query với gallery đã cache','Median 15,893 ms; min 13,454 / max 17,459 ms','2 warm-up + 10 lần; trả đủ 5 mode × Top-5; persist=False'],
['Ảnh import đầu-cuối','Chưa đo theo giao thức lặp','Screenshot trạng thái không phải log latency']]),
p('Phép đo bổ sung trong Bảng 4.9 dùng time.perf_counter, kết nối SQLite chỉ đọc và snapshot giữ nguyên hash. Load gồm giải mã 5751 vector và xác minh 80000 khoảng cách calibration; query dùng SqlFourGallery đã cache, một query cfd_final_00001 trả cả năm mode × Top-5 với persist=False. Năm lần load sau một warm-up có median 624,306 ms; mười lần query sau hai warm-up có median 15,893 ms. Các dãy thời gian thô và phương pháp nằm trong reports/_build/database_fusion_evidence.json, trường benchmark. Đây là phép đo cục bộ khi có công việc khác chạy đồng thời, chưa phải benchmark trên máy dành riêng; không suy ra độ trễ HTTP, browser hoặc toàn bộ ảnh import từ số đo này.'),
p('Môi trường phép đo là Windows NT 10.0.26200, Python 3.11.9, NumPy 2.4.6, SQLite 3.45.1; CPU AMD Ryzen 7 7840H with Radeon 780M Graphics, 16 logical CPU. Registry báo Identifier AMD64 Family 25 Model 116 Stepping 1, trùng thông tin processor trong artifact benchmark; WinAPI báo tổng RAM vật lý 16312553472 byte, xấp xỉ 15,19 GiB. Thông tin phần cứng đọc bổ sung được lưu tại reports/_build/benchmark_environment.json. Thời gian riêng A/B/C1/C2 và ảnh import đầu-cuối chưa có giao thức đo lặp, nên vẫn ghi chưa đo. Khi đánh giá hiệu năng tiếp, cần tách khởi tạo model và tải gallery khỏi xử lý ổn định, ghi tải hệ thống cùng median và khoảng biến thiên.'),
heading('4.8.5. Hạn chế hiện tại và các điểm cần xác minh',3),
p('Hạn chế thứ nhất là thiếu ground truth đánh giá. Tài liệu thiết kế nêu 1135 người, trong khi CSDL có 407 Persons từ nhãn nguồn CFD; 728 ảnh HF chưa có person_id được xác thực. Có 710 ảnh CFD với 407 nhãn nguồn và 303 ảnh dư so với số nhãn, nhưng chưa đủ metadata để khẳng định 728 ảnh HF là 728 người khác nhau, không trùng CFD, hoặc xác nhận đầy đủ nhãn cảm xúc. Vì vậy không suy 1135 danh tính chỉ bằng phép cộng 407+728, và không sửa số liệu Phần 1/2 để che chênh lệch. Nguồn đối chiếu: docs/audits/DATASET_FINAL_REVIEW.md và schema/metadata SQLite.'),
p('Hạn chế thứ hai liên quan ý nghĩa hình học. Audit mapping A xác nhận 68 index duy nhất, thuộc miền 478 và tái lập số học, nhưng đã ghi nhận khác biệt vị trí/topology đầu hàm và mũi so với hình minh họa PDF; một số endpoint nhân trắc và canonical mapping vẫn UNVERIFIED. ROI C1 v0.4 được dùng theo lựa chọn triển khai của nhóm, đã kiểm hình học nhưng chưa được chứng nhận giải phẫu đầy đủ. ROI C2 là quy ước crop đã khóa. Các trạng thái này không được đổi thành tuyên bố tuân thủ tuyệt đối chỉ vì vector/histogram đạt kiểm số học. Nguồn: docs/audits/A_MAPPING_FINAL_REVIEW.md, C1_FULL_IMPLEMENTATION_REPORT.md và C2_ROOT_HOG_324_SPEC.md.'),
p('Hạn chế thứ ba là dữ liệu và ảnh ngoài. Audit dataset ghi nhận hf_merged_00333.png và hf_merged_00561.png có mặt phụ, hf_merged_00722.png có tay che vùng miệng; các ảnh vẫn ở corpus hiện hành và không được tự sửa để làm đẹp kết quả. HF00209 thiếu B; HF00694 có phụ kiện và vùng tóc cần đánh giá thêm. Ảnh ngoài tự nhiên có thể chịu sai lệch do góc chụp, ánh sáng, crop và segmentation. Crop thủ công không bảo đảm cùng alignment lịch sử, còn kiểm số mặt chỉ là cổng xử lý của detector, không thay review chất lượng ảnh.'),
p('Hạn chế thứ tư là phạm vi sản phẩm và thực nghiệm. Chưa có thử nghiệm độc lập với ảnh hoàn toàn mới có nhãn relevance, chưa có kết quả partial trên Web App khi thiếu bộ, chưa lưu query import vào lịch sử SQL, chưa có đăng nhập hoặc hosting Internet. Snapshot web là bản chỉ đọc; sáu runs và 125 kết quả đã lưu thuộc nghiệm thu SQL trước, không tăng sau các request web. Việc kiểm 35900 dòng full-ranking parity không có nghĩa CSDL đã ghi thêm 35900 kết quả lịch sử Top-5.'),
heading('4.8.6. Hướng phát triển',3),
p('Hướng ưu tiên là hoàn thiện metadata nguồn và ground truth: định nghĩa relevance theo mục tiêu truy hồi, thiết lập tập query đánh giá tách biệt, quy tắc loại self/duplicate và giao thức tính Precision@5, Recall@5 hoặc mAP trước khi so sánh phương pháp. Việc xác minh nhãn người cần dựa trên metadata có thẩm quyền, không gán từ ngoại hình. Cần hoàn tất review endpoint/mapping A, ROI C1 và chính sách ảnh che khuất, đồng thời ghi phạm vi chấp thuận thay vì coi kiểm hình học là kiểm giải phẫu.'),
p('Đối với ảnh mới, cần xác minh alignment, đánh giá độ nhạy theo crop/góc/ánh sáng và đo chất lượng trên ảnh có quyền sử dụng, chưa xuất hiện trong gallery. Các cải tiến tiếp theo gồm ổn định hàng đợi/khôi phục lỗi, benchmark có kiểm soát, làm rõ chính sách partial result và hoàn thiện hướng dẫn cài đặt theo các môi trường đã khóa. Nếu thay dataset, ROI hoặc đặc trưng ở phiên bản tương lai, phải tạo version/artifact và calibration mới có truy vết; không trình bày đề xuất đó như thay đổi đã có ở phiên bản báo cáo hiện tại.'),
heading('4.9. Kết luận'),
p('Hệ thống đã triển khai bốn vector A150, B144, C1_236 và C2_324, lưu trữ có phiên bản trong SQLite và tìm Top-5 theo năm chế độ. Đường gallery dùng trực tiếp vector từ SQL; đường import cho phép crop xác nhận 256×256, trích bốn vector thật bằng stats đóng băng rồi so sánh với gallery. Các phép kiểm số học, round-trip, parity, backup/restore, HTTP và browser cung cấp bằng chứng hoạt động của chuỗi xử lý và tính bất biến dữ liệu đã nghiệm thu.'),
p('Kết quả đáp ứng việc tổ chức CSDL đặc trưng và minh họa truy hồi ảnh theo hệ độ đo đã thiết kế. Phạm vi kết luận dừng ở tính đúng đắn kỹ thuật và các ví dụ thực nghiệm có truy vết; chất lượng nhận diện, hiệu quả trên ảnh ngoài tự nhiên, ý nghĩa giải phẫu của mọi endpoint/ROI và độ trễ theo giao thức benchmark vẫn cần bằng chứng bổ sung. Các giới hạn được giữ công khai để việc bảo vệ báo cáo phân biệt rõ điều đã triển khai, điều đã kiểm chứng và hướng phát triển.'),
]

browser=json.loads((ROOT/'app/evidence/external_v1/browser_query_result.json').read_text(encoding='utf8'))
for b in eval_blocks:
    if b['type']=='table' and b['caption'].startswith('Bảng 4.6.'):
        b['rows']=[[str(r['rank']),r['filename'],*[f"{r['distance_'+k]:.9f}" for k in ('a','b','c1','c2')],f"{r['D']:.9f}"] for r in browser['modes']['fusion']]

paths=[
'app/README.md','app/EXTERNAL_IMAGE_DEMO.md','docs/EXTERNAL_IMAGE_SEARCH_IMPLEMENTATION_REPORT.md',
'docs/WEB_APPLICATION_IMPLEMENTATION_REPORT.md','app/server.py','app/external.py','app/external_worker.py','app/external_config.py',
'app/evidence/external_v1/regression_tests.json','app/evidence/external_v1/app_final_tests.json','app/evidence/external_v1/uniface_tests.log',
'app/evidence/external_v1/numerical_verification.json','app/evidence/external_v1/browser_verification.json',
'app/evidence/external_v1/crop_browser_verification.json','app/evidence/external_v1/final_manifest.json',
'app/evidence/external_v1/real_query_verification.json','app/evidence/external_v1/browser_query_result.json',
'app/evidence/verification.json','app/evidence/browser_verification.json',
'database/four_feature_v1/data/portrait_four_features_v1.sqlite3',
'reports/_build/captured_external_state.json',
'reports/_build/benchmark_environment.json','reports/_build/database_fusion_evidence.json','reports/_build/test_independence_audit.json',
]
screens={
'reports/assets/web_import_ready.png':['page','import selector'],
'app/evidence/external_v1/screenshots/crop_zoom_pan.png':['crop','authoritative256preview'],
'app/evidence/external_v1/screenshots/confirmed_256.png':['confirmed preview'],
'reports/assets/web_extracting_real.png':['real extraction busy','cleared results'],
'app/evidence/external_v1/screenshots/external_fusion.png':['completed','Top5','raw distances'],
}
paths+=list(screens)
evidence={
'sources':[{ 'path':n,'sha256':hashlib.sha256((ROOT/n).read_bytes()).hexdigest(),'bytes':(ROOT/n).stat().st_size} for n in paths],
'source_app_files_read':[str(n.relative_to(ROOT)).replace('\\','/') for n in (ROOT/'app').rglob('*') if n.is_file() and ('__pycache__' not in n.parts) and n.suffix in ('.py','.js','.mjs','.css','.html','.md','.ps1') and 'runtime' not in n.parts and 'evidence' not in n.parts],
'screenshots':screens,
'architecture':{'frontend':'HTML/CSS/JavaScript','backend':'Python stdlib ThreadingHTTPServer','SQL':'mode=ro;query_only=ON; query persist=False; gallery startup RAM cache','worker_ac1c2':'.venv311','worker_b':'.venv-uniface;retrieval.ab_query_worker_v2','face_gate':'same locked MediaPipe model IMAGE cap5, reject count!=1; descriptor cap1 478x2 float32','vectors':{'a':[150,'float64'],'b':[144,'float64'],'c1':[236,'float64'],'c2':[324,'float64']},'input':'256x256x3 uint8 BGR worker; RGB PNG preview','ranking':'shared1437 intersection, finalPNG-SHA duplicate exclusion; sort(score,image_id)','missing':'all modes empty if any vector absent; nozero/no reweight'},
'tests':{'tests':{'run':196,'pass':194,'skip':2},'database':{'run':36,'pass':36},'app_final':{'run':28,'pass':28},'uniface':{'run':8,'pass':8,'newlycovered':2,'duplicates':6},'unique_python_pass':260,'gallery_historical':{'python190':'notadded','browser12':'separate historical'},'external_browser_groups':8,'crop_browser_groups':8},
'timing':'SQLite load+validation:1warmup+5runs median624.306ms; cached query returns5modesxTop5:2warmups+10runs median15.893ms. Source database_fusion_evidence.benchmark. Concurrent report workload; no isolated-machine control. Per A/B/C1/C2 and external end-to-end latency remain unmeasured. Suite seconds are not request latency.',
'external_scope':'reencoded gallery image and recropped gallery image only; no truly unseen natural query evidence',
'numeric_external':json.loads((ROOT/'app/evidence/external_v1/numerical_verification.json').read_text(encoding='utf8')),
'actual_crop':browser['crop'],'actual_crop_top5':browser['modes']['fusion'],
'known_limits':['No complete relevance or identity GT','A mapping endpoints UNVERIFIED and illustration deviations','C1ROI anatomyPROVISIONAL','C2 fixed ROI convention','manual crop not historical alignment','HF00209 missingB','HF333/HF561 secondary faces','HF722 occlusion','407CFD Persons !=1135verified persons','external naturally unseen data not tested','no partialresults/historyloginhosting'],
}
# Reading all source files ensures the audit inventory is grounded in this snapshot.
for name in evidence['source_app_files_read']:
    (ROOT/name).read_bytes()
for name,blocks in [('web_intro_blocks.json',intro),('web_evaluation_blocks.json',eval_blocks),('web_evidence.json',evidence)]:
    (OUT/name).write_text(json.dumps(blocks,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'intro_blocks':len(intro),'evaluation_blocks':len(eval_blocks),'sources':len(evidence['sources'])},ensure_ascii=False))
