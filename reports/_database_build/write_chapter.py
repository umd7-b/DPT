"""Compose the academic chapter from read-only audit evidence, then MD/DOCX."""
from pathlib import Path
import sys, json, re, textwrap, hashlib
ROOT=Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT/'reports/_build/vendor'))
BUILD=ROOT/'reports/_database_build';OUT=ROOT/'reports'
load=lambda n:json.loads((BUILD/n).read_text('utf8'))
S=load('summary_live.json');A=load('audit_live.json');I=load('schema_inventory_live.json');SRC=load('source_schema_live.json');SQL=load('sql_examples_live.json')
B=[];nt=0;nf=0
def p(text):B.append(dict(kind='p',text=text))
def h(text,level=2):B.append(dict(kind='h',text=text,level=level))
def table(title,heads,rows,widths=None,source='schema SQLite và kiểm tra chỉ đọc ngày 26/11/2026'):
    global nt
    nt+=1;cap=f'Bảng 3.{nt}. {title}'
    B.append(dict(kind='table',caption=cap,heads=heads,rows=rows,widths=widths,source=source));return f'Bảng 3.{nt}'
def figure(name,title,source):
    global nf
    nf+=1;cap=f'Hình 3.{nf}. {title}'
    B.append(dict(kind='figure',name=name,caption=cap,source=source));return f'Hình 3.{nf}'
def code(text,language='sql'):B.append(dict(kind='code',text=text,language=language))
def eq(text):B.append(dict(kind='equation',text=text))
def fmt(v):
    if v is None:return 'NULL'
    if isinstance(v,float):return format(v,'.16g')
    return str(v)

h('PHẦN 3: THIẾT KẾ, TRIỂN KHAI VÀ QUẢN TRỊ CƠ SỞ DỮ LIỆU ĐA PHƯƠNG TIỆN',1)
p('Đề tài: XÂY DỰNG HỆ CƠ SỞ DỮ LIỆU LƯU TRỮ VÀ TÌM KIẾM ẢNH CHÂN DUNG PHỤ NỮ. Chương này trình bày cấu trúc và cách vận hành cơ sở dữ liệu đã được triển khai trong repository portrait-retrieval, phục vụ trực tiếp yêu cầu số 3 về quản trị các đặc trưng ảnh và liên hệ với yêu cầu số 4 về tìm kiếm ảnh tương đồng. Nội dung có thể ghép tiếp sau phần mô tả bộ thuộc tính của báo cáo chính.')
p('Phạm vi khảo sát là snapshot SQLite bốn bộ đặc trưng, đối chiếu với database A/B đã bổ sung metadata mắt. Schema, mã nguồn, báo cáo gốc PDF và Word đều được đọc trực tiếp. Số liệu được kiểm tra lại ngày 26/11/2026, theo múi giờ Asia/Saigon, bằng kết nối SQLite mode=ro và PRAGMA query_only=ON. Kết quả 176 tests thuộc hồ sơ tích hợp ngày 24/11/2026 được phân biệt với các phép kiểm chỉ đọc thực hiện trong lần biên soạn này. [S1–S7]')

h('3.1. Mục tiêu xây dựng cơ sở dữ liệu')
p('Trong hệ thống tìm kiếm ảnh chân dung, mỗi ảnh vừa là một đối tượng đa phương tiện cần quản lý, vừa là một đối tượng cần biểu diễn bằng số để so sánh. Nếu chỉ lưu các tệp PNG, hệ thống có thể hiển thị ảnh nhưng chưa quản lý được quan hệ giữa ảnh, metadata, phương pháp trích xuất và vector. Nếu chỉ giữ ma trận đặc trưng rời rạc, việc ghép sai thứ tự hàng có thể dẫn đến trả về ảnh không tương ứng với khoảng cách đã tính. Vì vậy, nhóm đã xây dựng cơ sở dữ liệu để quản lý đồng thời ảnh, nguồn gốc dữ liệu và các biểu diễn đặc trưng của ảnh.')
p('CSDL phục vụ hai mục đích gắn bó với nhau. Thứ nhất, CSDL quản lý mã ảnh, tên tệp, đường dẫn, nguồn CFD/HF, kích thước, phiên bản dữ liệu và metadata có bằng chứng. Thứ hai, CSDL cung cấp vector và tham số chuẩn hóa, calibration cho thuật toán tìm kiếm. Việc tách hai mục đích giúp truy vấn metadata vẫn rõ nghĩa trong trường hợp một ảnh bị thiếu một bộ đặc trưng, đồng thời giữ được toàn bộ các bộ hợp lệ khác của ảnh đó.')
p('Yêu cầu quản trị quan trọng là khả năng truy vết. Một vector phải xác định được nó thuộc ảnh nào, phiên bản thuật toán nào, có số chiều và kiểu số gì, có hợp lệ không, được nhập từ hàng nào trong artifact nguồn và có hash nào. Ngược lại, từ image_id phải truy xuất được các phiên bản đặc trưng liên quan mà không suy diễn theo vị trí hàng trong kết quả SELECT. Những yêu cầu này được thể hiện bằng khóa chính, khóa ngoại ghép, ràng buộc UNIQUE và các bảng binding trong schema đã triển khai. [S2–S4]')
p('Ở mức truy vấn tương đồng, CSDL phải cung cấp nhất quán bốn vector A/B/C1/C2, tập ứng viên đủ điều kiện, median và epsilon đúng phiên bản. Với nhánh có lưu lịch sử, mỗi kết quả cần liên kết được với ảnh query, cấu hình trọng số, calibration, mode, thứ hạng và ảnh kết quả. Chương này tập trung vào cách quản trị và sử dụng các dữ liệu đó; chi tiết phép trích xuất hình học, màu sắc, LBP và Root-HOG thuộc Phần 2.')

h('3.2. Lựa chọn hệ quản trị CSDL')
p('Nhóm sử dụng SQLite, một hệ quản trị cơ sở dữ liệu quan hệ được tích hợp trực tiếp vào chương trình. Dữ liệu được lưu trong tệp .sqlite3; ứng dụng Python dùng module sqlite3 để mở kết nối và thực hiện SQL. Trong triển khai này, SQLite hỗ trợ các bảng có cấu trúc, khóa chính đơn và ghép, khóa ngoại, UNIQUE, CHECK, chỉ mục, view, trigger và transaction. Các khả năng được nêu ở đây đều có đối tượng hoặc câu lệnh tương ứng trong schema và mã nguồn hiện hành. [S2–S4]')
p('Lựa chọn SQLite phù hợp với phạm vi ứng dụng chạy cục bộ: kho hiện có 1.438 ảnh, bốn phiên bản đặc trưng và một tệp DB khoảng 67,37 MiB. Nhóm không phải vận hành một dịch vụ CSDL riêng; Python có thể đọc metadata và BLOB trong cùng một lớp lưu trữ. Đây là lý do phù hợp với quy mô đã khảo sát, không phải kết luận SQLite luôn ưu việt hơn MySQL hoặc PostgreSQL. Khả năng phục vụ lượng lớn người dùng đồng thời và dữ liệu lớn chưa được chứng minh bằng benchmark của dự án.')
p('SQLite là lựa chọn triển khai của nhóm. PDF yêu cầu xây dựng CSDL quản trị metadata và các bộ đặc trưng, nhưng không chỉ định SQLite hay một DBMS cụ thể. Tuy nhiên, PDF §2.5.1 có mô tả “ba cột riêng”; schema thực tế lưu mỗi vector thành một dòng gắn với feature_version. Hai cách biểu diễn cần được phân biệt rõ, như phân tích ở mục 3.4, thay vì tuyên bố cấu trúc vật lý đã trùng hoàn toàn với tài liệu gốc. [S1, S2]')
table('Các thành phần lưu trữ và phạm vi sử dụng',['Thành phần','Đường dẫn / cách dùng','Vai trò'],[
['DB bốn bộ','database/four_feature_v1/data/portrait_four_features_v1.sqlite3','Snapshot được web sử dụng; 70.639.616 byte.'],
['DB nguồn','database/data/portrait_ab_v2_eye_metadata_v1.sqlite3','Nguồn 19 bảng trước mở rộng C1/C2.'],
['Ảnh gallery','D:/TuNam4/dataset_HF_CFD_final/images/','Tệp PNG nằm ngoài DB; Images giữ đường dẫn và hash.'],
['Ảnh query ngoài','app/runtime/uploads/','Tệp và vector tạm theo phiên; không thêm vào gallery SQLite.']], [1.1,2.4,2.1])
p('Kiến trúc ở Hình 3.1 thể hiện sự phân công giữa kho file, SQLite và lớp tính toán. SQLite quản lý dữ liệu có cấu trúc; ảnh được phục vụ từ đường dẫn đã kiểm tra; Python/NumPy thực hiện các phép toán vector. Các mũi tên trong sơ đồ kiến trúc biểu diễn luồng truy cập dữ liệu, không thay thế quan hệ khóa ngoại trong ERD.')
figure('01_architecture','Kiến trúc lưu trữ và truy cập dữ liệu của ứng dụng','app/server.py; app/external.py; database/four_feature.py; database/store.py')

h('3.3. Phân tích dữ liệu cần quản lý')
h('3.3.1. Dữ liệu ảnh và metadata',3)
p('Dữ liệu ảnh được lưu tại Images, với image_id là định danh chính. Các thuộc tính filename, image_path, source, image_hash, width, height và dataset_version cho phép xác định đúng tệp, kiểm tra nội dung và truy vết nguồn. catalog_row_index và a_row_index được giữ để liên hệ artifact đã nghiệm thu, nhưng không thay thế image_id. metadata_json lưu metadata nguồn theo dạng TEXT JSON, không tự biến các trường chưa có bằng chứng thành dữ liệu đã được xác nhận.')
p('Thông tin người được tách vào Persons và liên kết bằng Images.person_id. Hiện có 407 bản ghi người trong namespace nguồn CFD; 728 ảnh HF giữ person_id=NULL. Đây không phải chứng cứ xác nhận số danh tính của toàn kho. Nhóm không suy đoán tuổi, giới tính hoặc danh tính còn thiếu từ nội dung ảnh. Tọa độ mắt được tách thành EyeCoordinates, kèm phương pháp, phiên bản model, hệ quy chiếu và provenance, để tránh trộn các phép đo có nguồn gốc khác nhau.')
p('PDF §1.3 yêu cầu lưu vị trí hai mắt sau tiền xử lý. Database hiện có 1.441 bản ghi tọa độ trên 1.438 ảnh: 1.438 phép đo audit bổ sung và ba phép đo audit lịch sử. Toàn bộ mang coordinate_role=audit_remeasurement; không có bản ghi chứng minh tọa độ alignment gốc. Có dữ liệu tọa độ hiện tại không đồng nghĩa đã khôi phục được tọa độ từng được sử dụng trong bước căn chỉnh lịch sử. [S1, S5, S7]')
h('3.3.2. Dữ liệu vector đặc trưng',3)
p('Ba nhóm thuộc tính A/B/C được quản lý bằng bốn vector độc lập, vì nhóm C gồm hai biểu diễn C1 và C2. Bảng 3.2 tổng hợp vai trò và kích thước được đọc từ FeatureVersions, đối chiếu với PDF. Tổng số chiều thiết kế là 854, song hệ thống không ghép thành một vector 854 chiều để áp dụng trực tiếp khoảng cách Euclid cho fusion.')
table('Bốn biểu diễn đặc trưng được lưu trong CSDL',['Bộ','Nội dung','Số chiều','Phiên bản đang lưu'],[
['A','Hình học khuôn mặt',150,'A150_report_v2.0.0'],['B','Màu da và tóc',144,'B144_report_v2.0.0'],
['C1','Histogram kết cấu LBP',236,'C1_LBP236_FULL_ROI_V04_v1'],['C2','Cấu trúc hướng biên Root-HOG',324,'C2_ROOT_HOG324_FULL_v1']],[.4,1.8,.65,2.4])
p('FeatureVersions lưu logical_group và feature_name; hai phiên bản C1/C2 đều có logical_group=C nhưng có feature_name khác nhau. Mỗi FeatureVectors có một payload, một dtype, một dimension và một trạng thái. Cách tổ chức này bảo toàn sự độc lập của các độ đo thành phần, đồng thời cho phép liên kết cùng ảnh với nhiều phiên bản đặc trưng.')
h('3.3.3. Dữ liệu chuẩn hóa, calibration và tìm kiếm',3)
p('Vector chỉ có ý nghĩa khi đi kèm quy tắc chuẩn hóa và phiên bản trích xuất. Dữ liệu cần quản lý vì vậy còn gồm schema_json, schema_hash, normalization_version, stats_hash và các stage chứa thống kê đã fit. A có một stage Z-score; B có stage Lab24 và final144. C1/C2 sử dụng chuẩn hóa nội bộ theo đặc tả đã lưu, không có tập mean/std mới được fit khi nhập vào SQLite.')
p('Calibration quản lý median, epsilon, tập cặp ảnh đại diện, khoảng cách từng bộ và fingerprint nguồn. Dữ liệu tìm kiếm gồm query_image_id, run_id, trọng số, phiên bản calibration, trạng thái, mode, rank, ảnh kết quả, khoảng cách thô, khoảng cách đã chuẩn hóa và D. Các dữ liệu này phục vụ giải thích và tái hiện một lần tìm kiếm; trong web hiện hành, lịch sử không được tự ghi thêm vì backend mở DB chỉ đọc. [S3, S4, S8]')

h('3.4. Thiết kế mô hình dữ liệu quan hệ')
h('3.4.1. Phương pháp khảo sát và các lớp schema',3)
p('Nhóm khảo sát đối tượng bằng sqlite_master và các PRAGMA table_info, foreign_key_list, index_list, index_info. Bản inventory đầy đủ chứa DDL, tên cột, kiểu khai báo, vị trí cột trong khóa chính, khóa ngoại ghép và các chỉ mục được lưu cùng bộ bằng chứng. PRAGMA table_info không liệt kê toàn bộ CHECK; vì vậy các CHECK được đối chiếu thêm với DDL lấy trực tiếp từ sqlite_master, không suy luận chỉ từ tên cột.')
p('Database bốn bộ có 27 bảng: 16 bảng trong database/schema.sql, ba bảng mở rộng metadata mắt đã có trong DB nguồn, và tám bảng mở rộng mới trong migration 001_four_features_v1.sql. Tổng cộng có bốn chỉ mục tạo tường minh, hai trigger và ba view, chưa tính autoindex do PRIMARY KEY/UNIQUE sinh ra. So với DB nguồn 19 bảng, phần bốn bộ bổ sung đúng tám bảng, ba chỉ mục tường minh, một trigger và một view; không ALTER các cột cũ. user_version vẫn là 1, còn phiên bản mở rộng được quản lý riêng. [S2, S5, S7]')
purpose={
'SchemaInfo':'Thông tin schema gốc và hash báo cáo nguồn','DatasetVersions':'Phiên bản dataset, hash metadata, provenance','Persons':'ID người có namespace và bằng chứng nguồn','Images':'Catalog ảnh và liên kết dataset/người','EyeCoordinates':'Tọa độ mắt theo phương pháp/model/vai trò',
'FeatureVersions':'Phiên bản đặc trưng, schema, số chiều, kiểu và chuẩn hóa','NormalizationStages':'Thống kê chuẩn hóa theo stage, lưu NPZ BLOB','FeatureVectors':'Payload vector hoặc trạng thái thiếu theo ảnh/phiên bản',
'Calibrations':'Phiên bản calibration và artifact nguyên byte','CalibrationComponents':'Median của một feature version trong calibration','CalibrationCandidates':'Tập ứng viên và chỉ số thứ tự theo calibration','CalibrationPairs':'Cặp ảnh theo calibration và pair_index','CalibrationPairDistances':'Khoảng cách từng bộ trên mỗi cặp',
'RetrievalRuns':'Lịch sử truy vấn A/B/AB trước mở rộng','QueryVectors':'Vector query của lịch sử A/B cũ','RetrievalResults':'Kết quả xếp hạng A/B/AB cũ',
'EyeMeasurementBatches':'Lô đo mắt audit và provenance nguồn','EyeCoordinateSources':'Nguồn landmark của phép đo mắt','EyeMeasurementAttempts':'Trạng thái đo được/không đo được theo lô',
'FourFeatureMigrations':'Version mở rộng và hash nguồn/migration/policy','FourFeatureVersionLocks':'Khóa phiên bản và hash artifact của từng bộ','FourFeatureVectorBindings':'Ràng buộc vector với hàng/hash nguồn','FourFeatureArtifacts':'Schema, manifest và CSV nguồn C1/C2 dạng BLOB','FourFeatureCalibrations':'Phần mở rộng calibration bốn bộ','FourFeatureRuns':'Thông tin request tìm kiếm bốn bộ','FourFeatureRunComponents':'Phiên bản, weight, median của từng bộ trong run','FourFeatureResults':'Kết quả theo run/mode/rank, đủ khoảng cách thành phần'}
original16=['SchemaInfo','DatasetVersions','Persons','Images','EyeCoordinates','FeatureVersions','NormalizationStages','FeatureVectors','Calibrations','CalibrationComponents','CalibrationCandidates','CalibrationPairs','CalibrationPairDistances','RetrievalRuns','QueryVectors','RetrievalResults']
eyes=['EyeMeasurementBatches','EyeCoordinateSources','EyeMeasurementAttempts']
new=[n for n in I['tables'] if n not in SRC['tables']]
def pk(t):return ', '.join(c['name'] for c in sorted(t['columns'],key=lambda x:x['pk']) if c['pk'])
def parents(t):return ', '.join(dict.fromkeys(f['table'] for f in t['foreign_keys'])) or 'Không có FK'
for title,names in [('Các bảng thuộc schema gốc (16 bảng)',original16),('Các bảng metadata mắt đã có trong DB nguồn (3 bảng)',eyes),('Các bảng mở rộng bốn bộ đặc trưng (8 bảng)',new)]:
    num=nt+1;p(f'Bảng 3.{num} liệt kê tên bảng, chức năng, khóa chính và bảng cha mà khóa ngoại tham chiếu. Các tên trong bảng đều lấy từ schema đang tồn tại; quan hệ ghép được diễn giải chi tiết ở các mục tiếp theo.')
    table(title,['STT / Bảng','Chức năng','Khóa chính','Bảng cha qua FK'],[[f'{i+1}. {n}',purpose[n],pk(I['tables'][n]),parents(I['tables'][n])] for i,n in enumerate(names)],[1.65,1.8,1.55,1.6])
p('Trong các bảng trên, FeatureVersions, NormalizationStages và họ Calibration là dữ liệu quản trị phiên bản/tham số, không phải bảng người dùng. RetrievalRuns/QueryVectors/RetrievalResults giữ lịch sử A/B cũ; FourFeatureRuns/RunComponents/Results quản lý lịch sử bốn bộ. Hai nhóm cùng tồn tại để bảo toàn khả năng truy vết của các lần chạy trước.')
table('View, chỉ mục tường minh và trigger thực tế',['Loại','Tên đối tượng','Vai trò'],[
['View','ImageFeatureStatus','JOIN Images, FeatureVectors, FeatureVersions để xem trạng thái.'],
['View','EyeMetadataAuditV1','JOIN phép đo mắt với nguồn trong batch eye_mean6_saved478_v1.'],
['View','FourFeatureCoverage','Đếm vector theo feature_name, version và status.'],
['Index','Images_hash','Tra cứu hash ảnh.'],['Index','FourFeatureVectors_lookup','FeatureVectors(feature_version,status,image_id).'],
['Index','FourFeatureRuns_query','FourFeatureRuns(query_image_id,created_at).'],['Index','FourFeatureResults_image','FourFeatureResults(image_id,mode).'],
['Trigger','Result_contract','Kiểm soát kết quả A/B cũ.'],['Trigger','FourFeatureResult_contract','Chặn run unavailable, rank vượt top_k, self, thiếu 4 component và ứng viên ngoài pool.']],[.55,2.15,3.2])

h('3.4.2. Nhóm bảng ảnh, người và tọa độ mắt',3)
p('Images là bảng trung tâm của catalog. image_id kiểu TEXT là khóa chính NOT NULL. dataset_version là FK bắt buộc đến DatasetVersions; person_id là FK cho phép NULL đến Persons. Ràng buộc UNIQUE trên (dataset_version, filename), (dataset_version, catalog_row_index) và (dataset_version, a_row_index) ngăn trùng định danh nguồn trong cùng phiên bản. UNIQUE(image_id,a_row_index) còn là đích của FK ghép từ FeatureVectors. Width/height phải lớn hơn 0, các row index không âm và image_hash có độ dài 64 ký tự.')
table('Các trường chính của Images và Persons',['Bảng / cột','Kiểu','Khóa / ràng buộc','Ý nghĩa'],[
['Images.image_id','TEXT','PK, NOT NULL','ID ổn định để JOIN ảnh với vector và kết quả.'],
['Images.filename, image_path, source','TEXT','NOT NULL','Tên file, đường dẫn file ngoài DB, nguồn dữ liệu.'],
['Images.image_hash','TEXT','NOT NULL; length=64','Hash kiểm tra nội dung file ảnh.'],
['Images.width, height','INTEGER','NOT NULL; >0','Kích thước ảnh.'],
['Images.dataset_version / person_id','TEXT','FK; person_id nullable','Liên kết phiên bản dataset và người nếu có.'],
['Images.catalog_row_index, a_row_index','INTEGER','NOT NULL; >=0; UNIQUE theo dataset','Truy vết đúng hàng artifact; không dùng làm ID ảnh.'],
['Images.metadata_json','TEXT','NOT NULL','Metadata nguồn dạng JSON.'],
['Persons.person_id','TEXT','PK, NOT NULL','Mã người trong namespace nguồn.'],
['Persons.source_namespace, source_person_id','TEXT','NOT NULL; UNIQUE cặp','Ngăn trùng ID trong cùng namespace.'],
['Persons.evidence_json','TEXT','NOT NULL','Bằng chứng gán nhãn nguồn.']],[1.9,.65,1.8,2.15])
p('Quan hệ Persons–Images là một người có thể được tham chiếu bởi nhiều ảnh; một ảnh có thể chưa gắn người do FK nullable. EyeCoordinates có khóa chính ghép (image_id, method, model_version, coordinate_role), vì cùng ảnh có thể có nhiều phép đo hợp lệ về mặt lưu trữ. Bốn tọa độ left_x, left_y, right_x, right_y là REAL NOT NULL; coordinate_frame và provenance_json mô tả cách hiểu các giá trị. CHECK giới hạn coordinate_role vào audit_remeasurement hoặc original_preprocessing, nhưng dữ liệu thực tế mới có vai trò thứ nhất.')
table('Cấu trúc metadata mắt và nguồn gốc phép đo',['Bảng / trường chính','Kiểu','Khóa / liên kết','Nội dung quản lý'],[
['EyeCoordinates: image_id, method, model_version, coordinate_role','TEXT','PK ghép 4 cột; image_id FK → Images','Định danh từng phép đo; role được CHECK.'],
['EyeCoordinates: left_x, left_y, right_x, right_y','REAL','NOT NULL','Tọa độ mắt trong hệ quy chiếu được ghi nhận.'],
['EyeCoordinates: coordinate_frame, provenance_json','TEXT','NOT NULL','Quy ước trái/phải, model và bằng chứng.'],
['EyeMeasurementBatches: batch_id','TEXT','PK','Lô đo, thời điểm, nguồn DB/archive và model.'],
['EyeCoordinateSources: image_id, batch_id','TEXT','PK; FK batch; FK ghép 4 cột → EyeCoordinates','source_landmark_hash, archive_row_index, provenance.'],
['EyeMeasurementAttempts: batch_id, image_id','TEXT','PK; FK → batch và Images','status measured/unmeasurable; reason nhất quán với status.']],[2.25,.5,1.65,2.1])
p('EyeCoordinateSources liên kết đến đúng tổ hợp ảnh, phương pháp, model và vai trò đo, chứ không chỉ nối bằng image_id. UNIQUE(batch_id,archive_row_index) bảo vệ thứ tự landmark nguồn trong một lô. Các quan hệ này cho phép phân biệt phép đo audit bổ sung với ba phép đo audit lịch sử; số bản ghi tọa độ vì vậy có thể lớn hơn số ảnh.')

h('3.4.3. Nhóm bảng phiên bản, vector và normalization',3)
p('FeatureVersions mô tả một hợp đồng dữ liệu cho từng vector: feature_version là PK TEXT, dimension là INTEGER dương, dtype là TEXT thuộc một trong bốn dạng endian float32/float64 được hỗ trợ. logical_group chỉ nhận A/B/C; feature_name nhận A/B/C1/C2 và có CHECK bảo đảm nhóm C chỉ gồm C1 hoặc C2. schema_json, schema_hash, normalization_version, stats_hash, status và provenance_json giúp xác định đúng phiên bản biểu diễn.')
table('Các trường và ràng buộc trực tiếp của FeatureVectors',['Cột / nhóm cột','Kiểu','Ràng buộc thực tế','Vai trò'],[
['image_id, feature_version','TEXT','PK ghép; NOT NULL','Một bản ghi cho mỗi ảnh và phiên bản.'],
['image_id, a_row_index','TEXT + INTEGER','FK ghép → Images(image_id,a_row_index)','Chặn gán row index của ảnh khác.'],
['feature_version, dtype, dimension','TEXT + TEXT + INTEGER','FK ghép → FeatureVersions','Dimension/dtype phải khớp phiên bản.'],
['vector_data','BLOB','Valid: NOT NULL; missing: NULL','Byte vector nguyên độ chính xác.'],
['status, missing_reason','TEXT','status: valid hoặc missing; CHECK quan hệ NULL','Ghi rõ thiếu bộ đặc trưng.'],
['vector_sha256','TEXT','Valid: length=64; missing: NULL','Kiểm tra payload.'],
['feature_row_index','INTEGER','>=0 khi có; UNIQUE(feature_version,feature_row_index)','Truy vết hàng riêng của từng ma trận.'],
['provenance_json','TEXT','NOT NULL','Metadata nhập và hash nguồn.']],[1.7,.8,2.1,1.9])
p('CHECK của FeatureVectors phân biệt hai trạng thái. Với valid, payload, hash và feature_row_index phải có, missing_reason phải NULL và độ dài payload bằng dimension nhân số byte của dtype. Với missing, payload, hash và feature_row_index phải NULL, còn missing_reason phải là chuỗi không rỗng. SQLite kiểm được độ dài và quan hệ NULL này; việc xác minh SHA-256 và giá trị hữu hạn do mã Python thực hiện, không phải một CHECK tính hash bên trong SQL.')
p('NormalizationStages có PK(feature_version,stage_index), FK feature_version và UNIQUE(feature_version,stage_name). stage_index là INTEGER dương; stage_name, stats_sha256, source_path là TEXT; stats_data là BLOB NOT NULL. Bảng này lưu nguyên byte NPZ thay vì rải từng mean/std thành hàng SQL. Những mean, raw_sigma, effective_divisor, epsilon và thông tin fit nằm trong NPZ; không có các cột SQL mean hay std được tự bổ sung trong báo cáo.')
p('FourFeatureVectorBindings có PK(image_id,feature_version) đồng thời là FK ghép đến FeatureVectors. source_row_index là INTEGER không âm; source_vector_sha256 và source_image_sha256 là TEXT dài 64 ký tự. Mỗi vector có thể có tối đa một binding. Snapshot có 5.751 binding, tương ứng các vector hợp lệ; bản ghi B thiếu không có binding. Khi tải, chương trình đối chiếu hash payload, chỉ số hàng và hash ảnh với binding, giúp phát hiện payload bị sửa ngay cả khi trường hash tự khai báo trong FeatureVectors bị thay cùng lúc.')
p('FourFeatureVersionLocks sử dụng kind làm PK, CHECK kind thuộc a/b/c1/c2, feature_version là FK UNIQUE đến FeatureVersions và có UNIQUE(kind,feature_version). Các hash version_record_sha256, vector_artifact_sha256 khóa bản ghi phiên bản và artifact nguồn. Quan hệ từ một FeatureVersions đến bảng này là tối đa một dòng khóa, không phải một quan hệ một–nhiều tùy ý. FourFeatureArtifacts có PK(feature_version,artifact_name), FK phiên bản, artifact_data BLOB và hash/source_path TEXT; tám bản ghi hiện tại là bốn artifact nguồn cho mỗi bộ C1/C2.')

h('3.4.4. Nhóm calibration và quản trị mở rộng',3)
p('Calibrations dùng calibration_id làm PK TEXT. Bảng lưu schema_version, epsilon REAL dương, pair_count INTEGER dương, pair_ids_sha256, fingerprint_json và experiment, cùng params_data/pairs_csv_data dạng BLOB có hash. CalibrationComponents dùng PK(calibration_id,feature_version), hai FK đến Calibrations và FeatureVersions, và median REAL không âm. Đây là bảng liên kết thể hiện một calibration có nhiều bộ và một phiên bản đặc trưng có thể tham gia nhiều calibration.')
table('Các bảng quản lý calibration và mở rộng',['Bảng','PK / kiểu trường chính','FK và ràng buộc','Ý nghĩa'],[
['CalibrationCandidates','PK(calibration_id,candidate_index); index INTEGER','FK calibration, image; UNIQUE(calibration_id,image_id)','Ứng viên theo thứ tự đã khóa.'],
['CalibrationPairs','PK(calibration_id,pair_index); image IDs TEXT','FK calibration và 2 Images; UNIQUE cặp theo calibration; image_id_1 < image_id_2','Cặp ảnh không tự ghép, có thứ tự định danh.'],
['CalibrationPairDistances','PK(calibration_id,pair_index,feature_version); distance REAL','2 FK ghép → CalibrationPairs và CalibrationComponents; distance >=0','Đúng bộ, đúng cặp, đúng calibration.'],
['FourFeatureCalibrations','PK/FK calibration_id TEXT; epsilon_c1 REAL','0 < epsilon_c1 < 1; hash length=64','Policy, mapping phiên bản, cấu hình bốn bộ.'],
['FourFeatureMigrations','PK extension_version TEXT; authority_data/policy_data BLOB','Hash NOT NULL length=64; không có FK','Hash DB nguồn/migration, authority/policy và created_at.']],[1.35,1.65,2.2,1.3])
p('FourFeatureCalibrations bổ sung cho Calibrations theo quan hệ một–tối đa một bằng PK đồng thời là FK. Ngoài epsilon_c1, các trường policy_sha256, params_sha256, pairs_sha256, feature_versions_json và configuration khóa cấu hình bốn bộ. Không dùng riêng một JSON mapping như thay thế toàn bộ liên kết quan hệ: các median vẫn nằm ở CalibrationComponents và các run component tiếp tục tham chiếu bằng FK ghép.')
p('FourFeatureMigrations không có FK; vai trò của bảng là lưu bằng chứng phiên bản mở rộng qua extension_version, migration_sha256, source_database_sha256, authority_data/authority_sha256, policy_data/policy_sha256 và created_at. Loader kiểm tra các hash cùng nội dung BLOB khi mở gallery SQL. Đây là cơ chế kiểm tra ở lớp ứng dụng kết hợp dữ liệu quản trị, không phải trigger tự động chạy khi DB được mở bằng mọi công cụ.')

h('3.4.5. Nhóm lịch sử truy vấn bốn bộ',3)
table('Cấu trúc lịch sử truy vấn và kết quả',['Bảng / trường','Kiểu','Khóa / kiểm soát','Nội dung'],[
['FourFeatureRuns.run_id','TEXT','PK','UUID của một request.'],
['query_image_id, query_path, query_sha256','TEXT','query_image_id FK → Images; hash length=64','Định danh và dấu vết ảnh query gallery.'],
['calibration_id','TEXT','FK → FourFeatureCalibrations','Calibration dùng trong request.'],
['weight_a, weight_b, weight_c1, weight_c2','REAL','Không âm, giới hạn gần 1; tổng sai lệch <=1e-12','Giữ trọng số đã sử dụng.'],
['top_k, candidate_count, self_exclusion_count, ranked_candidate_count','INTEGER','top_k>0; số lượng nhất quán; pool=1437','Số ứng viên, self và số đã xếp hạng.'],
['status, missing_reason, provenance_json, created_at','TEXT','ok hoặc fusion_unavailable; NULL nhất quán','Trạng thái, nguồn cấu hình và thời điểm.'],
['FourFeatureRunComponents: run_id, kind','TEXT','PK; UNIQUE(run_id,feature_version)','Một dòng cho mỗi bộ trong run.'],
['calibration_id, feature_version; weight, median','TEXT; REAL','FK ghép đến run, VersionLocks, CalibrationComponents','Khóa bộ/phiên bản/calibration; lưu weight/median.'],
['FourFeatureResults: run_id, mode, rank','TEXT, TEXT, INTEGER','PK; FK run; rank>0; mode a/b/c1/c2/fusion','Thứ hạng riêng trong từng mode.'],
['image_id','TEXT','FK → Images; UNIQUE(run_id,mode,image_id)','Không lặp ảnh trong một mode của run.'],
['dA, dB, dC1, dC2; normalized_a/b/c1/c2; D, score','REAL','NOT NULL; >=0 và <1e308','Khoảng cách thô, chuẩn hóa, fusion và điểm xếp hạng.']],[2.05,.55,1.9,1.5])
p('Một FourFeatureRuns không chứa cột mode; năm mode được lưu tại FourFeatureResults và cùng thuộc một run. score là giá trị dùng để xếp hạng trong mode tương ứng: bằng D ở fusion, bằng khoảng cách thô của bộ tương ứng ở mode đơn. D vẫn được lưu ở mọi dòng để giải thích tổ hợp bốn bộ. Vì vậy score ở đây là khoảng cách càng nhỏ càng gần, không phải xác suất nhận dạng hoặc phần trăm tương đồng.')
p('Trigger FourFeatureResult_contract chạy trước INSERT kết quả. Trigger từ chối run không có trạng thái ok, rank vượt top_k, ảnh kết quả trùng query_image_id, run chưa có đúng bốn component, hoặc ứng viên không thuộc CalibrationCandidates của calibration trong run. FK và UNIQUE bảo đảm các liên kết nền tảng; trigger bổ sung quy tắc nghiệp vụ khi lưu kết quả. Schema không bảo đảm tự động mọi run luôn có đúng bốn component trong mọi thời điểm: ứng dụng tạo bốn dòng trong transaction, còn trigger kiểm số lượng tại lúc thêm result.')

h('3.4.6. Sơ đồ ERD và lực lượng quan hệ',3)
p('Hình 3.2 thể hiện các liên kết tổng quan của ảnh, người, tọa độ, phiên bản, vector và kết quả. Hình 3.3 chi tiết khóa ghép bảo vệ vector; Hình 3.4 mô tả nhánh calibration–run–result. Các sơ đồ chỉ thể hiện các bảng và khóa đang tồn tại. Quan hệ N trong hình là lực lượng tối đa schema cho phép, không có nghĩa mọi bản ghi cha đều đã có bản ghi con.')
figure('02_erd_overview','ERD tổng quan các thực thể trung tâm','sqlite_master, PRAGMA table_info và foreign_key_list của database bốn bộ')
figure('03_erd_vectors','ERD chi tiết lưu trữ vector và khóa ngoại ghép','FeatureVectors, Images, FeatureVersions, NormalizationStages và các bảng binding/lock thực tế')
figure('04_erd_queries','ERD chi tiết calibration và truy vấn bốn bộ','DDL migration 001_four_features_v1.sql và các FK ghép từ PRAGMA')
p('Images–FeatureVectors và FeatureVersions–FeatureVectors đều là 1–N; tổng thể Images–FeatureVersions được biểu diễn bằng bảng liên kết FeatureVectors. FeatureVectors–FourFeatureVectorBindings là 1–0..1. Calibrations–FourFeatureCalibrations là 1–0..1. FourFeatureRuns–FourFeatureResults là 1–N, còn một Images có thể xuất hiện trong nhiều result ở các run/mode khác nhau. Những quan hệ này có cơ sở từ PK, FK và UNIQUE, không dựa trên việc hai cột tình cờ có tên giống nhau.')

h('3.4.7. Nguyên tắc tổ chức dữ liệu và giới hạn của phân tích chuẩn hóa',3)
p('Thiết kế tách metadata ảnh khỏi payload đặc trưng, tách mô tả phiên bản khỏi các vector dùng phiên bản đó, và dùng bảng liên kết để ghi median hoặc component của từng run. Nhờ đó, các thông tin như schema và chiều vector không phải lặp lại dưới dạng tài liệu độc lập cho từng ảnh. Một số trường dimension/dtype hoặc median/weight được lưu lặp có chủ đích để kiểm tra hợp đồng hoặc tái hiện cấu hình; FK ghép và kiểm tra ứng dụng giữ chúng nhất quán.')
p('Trong phạm vi khóa chính đã khai báo, image_id xác định dòng Images; feature_version xác định dòng FeatureVersions; cặp (image_id,feature_version) xác định một dòng FeatureVectors. Các phụ thuộc được hiện thực bằng PK/UNIQUE và là cơ sở để tách thực thể. Tuy nhiên, JSON và BLOB đóng gói những cấu trúc nội bộ mà SQL không phân rã; báo cáo này không suy ra toàn bộ phụ thuộc hàm của các metadata nguồn và không tuyên bố toàn bộ database đạt 3NF.')
p('PDF §2.5.1 mô tả bốn vector của ba nhóm và dùng cách diễn đạt “ba cột riêng”. Implementation dùng một bảng dạng hàng: logical_group phân biệt A/B/C và feature_name phân biệt A/B/C1/C2, còn feature_version là khóa phiên bản. Cách lưu thực tế đáp ứng việc quản lý, lấy từng vector và fusion riêng các bộ, nhưng khác cách mô tả cột vật lý trong PDF. Nếu tiêu chí chấm yêu cầu đúng ba cột vật lý, đây là điểm cần được giải trình với giảng viên; không có cơ sở khẳng định sự khác biệt cấu trúc này đã được chấp thuận. [S1–S3]')

h('3.5. Phương pháp lưu trữ vector đặc trưng')
h('3.5.1. Serialization và khôi phục vector',3)
p('Các vector trong snapshot hiện tại là NumPy array một chiều, float64 little-endian, được biểu diễn bằng dtype=<f8. Mỗi phần tử chiếm tám byte theo biểu diễn số thực IEEE-754. Hàm encode_vector trong database/store.py kiểm tra dtype, shape đúng (dimension,) và tất cả phần tử hữu hạn, sau đó dùng tobytes(order="C") để tạo dãy byte liên tục. Payload được lưu trực tiếp ở FeatureVectors.vector_data BLOB, không chuyển sang JSON số thực hoặc làm tròn thập phân. [S4]')
p('Khi đọc, decode_vector kiểm tra dtype được hỗ trợ, dimension dương, payload không NULL, độ dài bằng dimension nhân itemsize và SHA-256 khớp hash kỳ vọng. np.frombuffer(payload,dtype=np.dtype(dtype)).copy() khôi phục vector một chiều có đúng số phần tử; kiểm tra hữu hạn được thực hiện lần nữa. Với chiều D đã kiểm tra và dtype float64, độ dài byte 8D quyết định shape (D,), nên không cần đoán lại số chiều từ nội dung số.')
code('value = np.asarray(value)\npayload = value.tobytes(order="C")\nvector_hash = hashlib.sha256(payload).hexdigest()\n# Khi đọc: kiểm tra length và hash trước khi giải mã.\nvector = np.frombuffer(payload, dtype=np.dtype(dtype)).copy()', 'python')
p('Đoạn mã trên minh họa các thao tác có trong codec; validation đầy đủ nằm trong encode_vector/decode_vector. Lần biên soạn chỉ gọi codec để kiểm tra dữ liệu đã đọc, không INSERT thêm vector. Schema chấp nhận cả float32 và float64 có endian tường minh, nhưng dữ liệu thực tế của cả bốn bộ trong snapshot đều là <f8; không thể dùng khả năng tổng quát của codec để mô tả sai dtype đang lưu.')
h('3.5.2. Ví dụ thực tế: cfd_final_00001.png',3)
p('Ảnh ví dụ có image_id=cfd_final_00001. Câu SELECT dưới đây đã được thực hiện qua kết nối chỉ đọc để lấy metadata vector; payload sau đó được giải mã bằng codec hiện hành. Bảng 3.13 và các bảng tiếp theo ghi kết quả quan sát, không chứa toàn bộ BLOB. Các chữ số hiển thị ở bảng giá trị đầu được làm gọn để đọc; kiểm tra chính xác sử dụng toàn bộ byte, không sử dụng số đã định dạng trong báo cáo.')
blob_sql="""SELECT v.image_id, f.feature_name, v.feature_version,
       v.dimension, v.dtype, length(v.vector_data) AS bytes,
       v.vector_sha256
FROM FeatureVectors v
JOIN FeatureVersions f USING (feature_version)
WHERE v.image_id = 'cfd_final_00001'
ORDER BY f.feature_name;"""
code(blob_sql)
# Verify this additional report query too, always read-only.
with __import__('contextlib').closing(__import__('sqlite3').connect((ROOT/'database/four_feature_v1/data/portrait_four_features_v1.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)) as c:
    c.execute('PRAGMA query_only=ON');rows=c.execute(blob_sql).fetchall();assert len(rows)==4
    (BUILD/'blob_select_live.json').write_text(json.dumps(dict(sql=blob_sql,rows=rows),ensure_ascii=False,indent=2),encoding='utf8')
table('Metadata BLOB của ảnh cfd_final_00001',['Bộ','Feature version','Dimension','Dtype','Byte / shape'],[[r['feature_name'],r['feature_version'],r['dimension'],r['dtype'],f"{r['bytes']} / ({r['dimension']},)"] for r in S['vector_example']],[.35,2.4,.8,.6,1.2],source='SELECT metadata BLOB và decode trực tiếp ngày 26/11/2026')
table('SHA-256 đầy đủ của bốn payload ví dụ',['Bộ','vector_sha256'],[[r['feature_name'],r['sha256']] for r in S['vector_example']],[.35,5.8],source='FeatureVectors.vector_sha256; hashlib.sha256(payload) đã đối chiếu')
table('Năm phần tử đầu sau khi giải mã vector ví dụ',['Bộ','Các giá trị đầu, theo đúng thứ tự chỉ số 0–4'],[[r['feature_name'],', '.join(format(x,'.12g') for x in r['first_values'])] for r in S['vector_example']],[.35,5.8],source='database.store.decode_vector; giá trị trình bày 12 chữ số có nghĩa')
p('Độ dài tương ứng là 150×8=1.200 byte cho A, 144×8=1.152 byte cho B, 236×8=1.888 byte cho C1 và 324×8=2.592 byte cho C2. SHA-256 phát hiện sự thay đổi payload khi so với giá trị đã khóa, nhưng hash tự khai báo không tự chứng minh nguồn gốc nếu kẻ sửa dữ liệu có thể sửa cả payload và hash. Vì vậy loader còn đối chiếu binding nguồn, khóa phiên bản và authority; kiểm thử round-trip so sánh trực tiếp byte với ma trận artifact đã nghiệm thu.')

h('3.6. Quy trình nhập dữ liệu vào CSDL')
p('Quá trình nhập được triển khai theo hai giai đoạn lịch sử. store.import_v2 ban đầu đọc metadata và artifact A/B để tạo DB schema 1. Sau khi metadata mắt được bổ sung trên một bản riêng, four_feature.import_database lấy DB 19 bảng đó làm nguồn, kiểm tra và dùng SQLite backup API tạo DB đích mới. Phần mở rộng bốn bộ kế thừa A/B đã lưu, chỉ INSERT thêm C1/C2 và dữ liệu quản trị/calibration liên quan; không trích xuất lại hoặc ghi đè vector A/B. [S3, S4]')
p('Trước khi tạo bản sao, importer kiểm tra authority và fingerprint nguồn, hash migration, hash DB nguồn, tập image_id giữa SQL và gallery, độ phủ metadata mắt, các byte vector A/B đang có, chỉ số hàng và hash ảnh. Các loader nguồn kiểm tra ID duy nhất, shape, dtype, số chiều và dữ liệu hữu hạn. Version được lấy từ cấu hình đã khóa, không suy đoán dựa trên tên file. Đây là bước validation và version binding thực tế trước khi ghi dữ liệu mới.')
p('Sau khi backup sang đích chưa tồn tại, importer mở connection ghi trên bản đích và thực hiện BEGIN IMMEDIATE cùng migration additive. Các FeatureVersions C1/C2, artifact nguyên byte, vector đã serialize, binding của bốn bộ, version locks và calibration bốn bộ được thêm trong cùng transaction. Các bản ghi A/B thiếu/hợp lệ và metadata cũ giữ nguyên. Bản ghi B thiếu không được thay bằng vector zero; trạng thái thiếu đã có được kế thừa đúng lý do.')
p('Trước COMMIT, importer chạy foreign_key_check. Lỗi trong khối transaction được bắt và rollback, rồi phát sinh lại exception. Sau COMMIT, SqlFourGallery thực hiện SELECT để kiểm tra byte/version và trả thống kê. Phạm vi rollback cần được hiểu đúng: backup đã tạo file đích trước transaction, và validation sau COMMIT không nằm trong phạm vi rollback của migration. Do đó không mô tả sai rằng mọi lỗi ở bất kỳ giai đoạn nào đều xóa file đích hoặc khôi phục một transaction đã commit.')
p('Hình 3.5 tóm tắt quy trình nhập. Trong lần biên soạn này, nhóm chỉ đọc và kiểm tra lại các sản phẩm đã nhập; không chạy lại import hoặc migration. Việc bảo toàn 19 bảng nguồn được kiểm bằng so sánh tập bản ghi: bảng không thuộc phạm vi bổ sung phải giống hệt, còn bảy bảng append-only phải chứa nguyên tất cả bản ghi nguồn.')
figure('05_import_flow','Quy trình nhập trên bản sao và migration additive','database/four_feature.py: import_database; database/store.py: encode_vector, backup')

h('3.7. Kết quả lưu trữ dữ liệu thực tế')
p('Các số liệu ở Bảng 3.16 được tính trực tiếp từ database bốn bộ. Kho gồm 710 ảnh CFD và 728 ảnh HF, tổng 1.438 ảnh. Mỗi ảnh có bốn bản ghi trạng thái theo bốn phiên bản hiện hành, nên tổng FeatureVectors là 1.438×4=5.752. Trong đó một trạng thái không chứa payload hợp lệ, làm tổng vector hợp lệ còn 5.751.')
table('Thống kê dữ liệu thực tế tại thời điểm kiểm tra',['Thành phần','Số lượng','Cách xác minh'],[
['Ảnh',1438,'COUNT(*) FROM Images'],['Persons records',407,'COUNT(*) FROM Persons'],
['EyeCoordinates records',1441,'COUNT(*) FROM EyeCoordinates'],['Ảnh có tọa độ audit',1438,'COUNT(DISTINCT image_id) FROM EyeCoordinates'],
['Vector A hợp lệ',1438,'FeatureVectors JOIN FeatureVersions; A, valid'],['Vector B hợp lệ',1437,'FeatureVectors JOIN FeatureVersions; B, valid'],
['Vector C1 hợp lệ',1438,'FeatureVectors JOIN FeatureVersions; C1, valid'],['Vector C2 hợp lệ',1438,'FeatureVectors JOIN FeatureVersions; C2, valid'],
['Tổng vector hợp lệ',5751,"COUNT(*) WHERE status='valid'"],['Feature status records',5752,'COUNT(*) FROM FeatureVectors'],
['Ảnh đủ bốn vector',1437,'GROUP BY image_id; 4 version hợp lệ'],['Ảnh thiếu B',1,"status='missing'; feature_name='B'"],
['Feature versions',4,'COUNT(*) FROM FeatureVersions'],['Lịch sử bốn bộ / component / result','6 / 24 / 125','COUNT(*) trên FourFeatureRuns, FourFeatureRunComponents, FourFeatureResults']],[2.2,.75,3.05])
p('HF00209 là cách gọi ngắn của image_id=hf_merged_00209. Ảnh này thiếu bộ B với missing_reason=hair:missing_empty(0<100), thể hiện vùng tóc không có đủ pixel theo điều kiện trích xuất hiện hành. Dòng FeatureVectors vẫn tồn tại nhưng vector_data, vector_sha256 và feature_row_index đều NULL. Các vector A/C1/C2 của ảnh vẫn hợp lệ. Không dùng zero-fill vì một vector không thực sự được trích xuất sẽ tạo ra khoảng cách giả và làm thay đổi ý nghĩa phép so sánh.')
p('Giao các ảnh đủ A/B/C1/C2 có 1.437 ảnh. Nhánh tìm kiếm bốn bộ dùng cùng tập này cho cả năm mode để so sánh trên cùng điều kiện. Khi query đủ bốn bộ nằm trong gallery, loại chính ID query còn 1.436 ứng viên. Với query HF00209, nhánh bốn bộ trả fusion_unavailable, 0 ảnh được xếp hạng và không tự chia lại trọng số sang ba bộ. Số candidate_count=1.437 trong trường hợp này chỉ phản ánh pool sau loại self, không có nghĩa đã tính được 1.437 kết quả.')
p('Hình 3.7 ở cuối mục cho thấy số vector hợp lệ của B nhỏ hơn các bộ khác đúng một dòng. Đồng thời cần phân biệt 407 người có nhãn nguồn với tổng danh tính của toàn dataset, và 1.441 phép đo tọa độ với số ảnh khác nhau. Ba bản ghi đo bổ sung không tạo ra ba ảnh mới.')
# Figure numbering follows the order of appearance: this is 3.6, search is 3.7.
figure('07_vector_coverage','Số vector hợp lệ theo từng bộ đặc trưng','FourFeatureCoverage, SELECT chỉ đọc ngày 26/11/2026')

h('3.8. Quản lý chuẩn hóa và calibration')
h('3.8.1. Tham số chuẩn hóa vector',3)
p('Lưu payload vector là điều kiện cần nhưng chưa đủ để so sánh đúng. Ảnh query phải sử dụng cùng phép biến đổi với gallery; nếu tự fit lại mean/std theo query, các vector không còn nằm trên cùng hệ tọa độ số học. Vì vậy, DB giữ feature_version, schema và tham số chuẩn hóa đã dùng. A/B kế thừa các NPZ nguyên byte; loader kiểm hash và giải mã các stage theo thứ tự đã lưu.')
table('Các stage chuẩn hóa đang lưu trong NormalizationStages',['Feature version','Stage','Byte NPZ','Nội dung quản trị'],[[r['feature_version'],f"{r['stage_index']}: {r['stage_name']}",r['bytes'],'stats_data BLOB, stats_sha256 và source_path'] for r in S['normalization']],[1.85,1.1,.8,2.25])
p('A có stage zscore150, dùng thống kê kho cho từng chiều. B có stage Lab24 rồi final144 đúng thứ tự implementation. C1 có bốn histogram L1 riêng; C2 có Root-HOG và L2 toàn vector theo đặc tả hiện hành. Không có dòng NormalizationStages mới cho C1/C2, vì chúng không dùng fitted gallery stats mới. stats_hash của hai phiên bản này là hash định nghĩa chuẩn hóa/schema được ghi trong provenance; báo cáo không coi đó là hash của một NPZ mean/std chưa tồn tại. [S3, S5]')
h('3.8.2. Calibration khoảng cách theo phiên bản',3)
p('Độ đo và số chiều giữa các bộ khác nhau, vì vậy khoảng cách thô không thể được cộng mà bỏ qua thang đo. Database lưu calibration theo ID, mỗi component gắn với một feature_version và một median. Calibration bốn bộ có ID FUSION_AB_C1_C2_v1:frozen_AB_v2_pairs, khác calibration AB_report_v2:frozen_pairs_v1 cũ. Loader four-way từ chối calibration AB hoặc một ID khác; việc sử dụng chung một số bảng không đồng nghĩa có thể thay thế hai calibration cho nhau.')
meds=[r for r in S['calibrations'] if r['calibration_id'].startswith('FUSION_')]
table('Median và epsilon của calibration bốn bộ',['Bộ','Median từ SQL','Epsilon'],[[r['feature_name'],format(r['median'],'.17g'),r['epsilon']] for r in meds],[.5,3.2,1.0])
p('Giá trị A khi in đủ 17 chữ số có nghĩa là 16.441989840419168; biểu diễn repr ngắn của cùng số float64 là 16.44198984041917. Đây là hai cách biểu diễn thập phân của cùng giá trị lưu trữ, không phải hai lần fit median khác nhau. Epsilon chuẩn hóa khoảng cách là 1e-8; epsilon_c1=1e-8 được lưu riêng ở FourFeatureCalibrations để phục vụ độ đo C1.')
eq('d̃_k(Q, I) = d_k(Q, I) / (m_k + ε)')
eq('D(Q, I) = w_A d̃_A + w_B d̃_B + w_C1 d̃_C1 + w_C2 d̃_C2')
p('Trong calibration bốn bộ, 20.000 cặp ảnh giữ nguyên định danh và thứ tự từ bộ cặp đã nghiệm thu; mỗi cặp có bốn khoảng cách, tạo 80.000 component distances. Calibration AB cũ vẫn giữ 20.000 cặp và 40.000 khoảng cách. Do hai calibration cùng tồn tại, tổng toàn bảng là 40.000 CalibrationPairs và 120.000 CalibrationPairDistances, không được nhầm với riêng nhánh bốn bộ.')
p('Các candidate IDs được lưu trong CalibrationCandidates, cặp trong CalibrationPairs, khoảng cách trong CalibrationPairDistances; JSON tham số và CSV cặp gốc còn được giữ nguyên byte cùng hash tại Calibrations. Khi tải, chương trình kiểm số cặp, thứ tự, pair_ids_sha256, mapping feature versions, median, epsilon và khoảng cách quan hệ so với artifact đã khóa. Median được sử dụng lại cho mọi query, không fit theo query hoặc chọn lại để cải thiện Top-5.')
p('Trọng số mặc định bằng nhau, mỗi bộ 0,25, được ghi là EXPERIMENTAL_EQUAL_WEIGHTS, không phải trọng số bắt buộc từ PDF. Ứng dụng kiểm số hữu hạn, không âm và tổng bằng 1 với sai số tuyệt đối 1e-12; không tự chia lại trọng số. Cấu hình có lưu lịch sử được ghi ở FourFeatureRuns và FourFeatureRunComponents để giải thích đúng một lần chạy.')

h('3.9. Truy vấn dữ liệu bằng SQL')
p('Tám ví dụ dưới đây đã được chạy thành công trên kết nối mode=ro, PRAGMA query_only=ON của snapshot bốn bộ. Các câu lệnh chỉ SELECT; không có INSERT/UPDATE/DELETE vào DB nghiệm thu. Kết quả đầy đủ, đúng giá trị số thực và SQL nguyên bản được lưu ở reports/_database_build/sql_examples_live.json và verified_selects.sql. Bảng trong báo cáo chỉ định dạng lại để phù hợp trang A4. [S7]')
sql_pretty=[
"""SELECT image_id, filename, source, width, height,
       person_id, dataset_version
FROM Images
WHERE image_id = 'cfd_final_00001';""",
"""SELECT f.feature_name, v.feature_version,
       length(v.vector_data) AS payload_bytes
FROM FeatureVectors v
JOIN FeatureVersions f USING (feature_version)
WHERE v.image_id = 'cfd_final_00001'
ORDER BY f.feature_name;""",
"""SELECT f.feature_name, v.dimension, v.dtype, v.status
FROM FeatureVectors v
JOIN FeatureVersions f USING (feature_version)
WHERE v.image_id = 'cfd_final_00001'
ORDER BY f.feature_name;""",
"""SELECT i.image_id, f.feature_name,
       coalesce(v.status, 'absent_row') AS status,
       v.missing_reason
FROM Images i
CROSS JOIN FourFeatureVersionLocks l
JOIN FeatureVersions f ON f.feature_version = l.feature_version
LEFT JOIN FeatureVectors v
  ON v.image_id = i.image_id
 AND v.feature_version = l.feature_version
WHERE v.image_id IS NULL OR v.status <> 'valid'
ORDER BY i.image_id, f.feature_name;""",
"""SELECT f.feature_name, k.median, c.epsilon
FROM FourFeatureCalibrations x
JOIN Calibrations c USING (calibration_id)
JOIN CalibrationComponents k USING (calibration_id)
JOIN FeatureVersions f USING (feature_version)
WHERE x.calibration_id =
      'FUSION_AB_C1_C2_v1:frozen_AB_v2_pairs'
ORDER BY f.feature_name;""",
"""SELECT run_id, query_image_id, status, top_k, candidate_count
FROM FourFeatureRuns
WHERE query_image_id = 'cfd_final_00001'
ORDER BY created_at, run_id;""",
"""SELECT x.rank, i.filename, x.D, x.score
FROM FourFeatureResults x
JOIN Images i ON i.image_id = x.image_id
WHERE x.run_id = '58e4aed0-260b-4963-99db-940e5cf3176a'
  AND x.mode = 'fusion'
ORDER BY x.rank
LIMIT 5;""",
"""SELECT x.rank, i.image_id, i.source,
       k.kind, f.feature_version, k.weight
FROM FourFeatureResults x
JOIN Images i ON i.image_id = x.image_id
JOIN FourFeatureRunComponents k ON k.run_id = x.run_id
JOIN FeatureVersions f ON f.feature_version = k.feature_version
WHERE x.run_id = '58e4aed0-260b-4963-99db-940e5cf3176a'
  AND x.mode = 'fusion' AND x.rank = 1
ORDER BY k.kind;"""
]
meanings=[
('Lấy metadata ảnh theo image_id','Bảng sử dụng: Images. Câu lệnh lấy metadata của đúng ảnh query ví dụ, không cần mở file PNG để biết nguồn, kích thước hoặc liên kết người.','Ảnh thuộc nguồn cfd, kích thước 256×256. person_id là nhãn nguồn có namespace; dataset_version chỉ rõ snapshot metadata, không phải tên tự suy ra từ file.'),
('Lấy danh sách bốn vector của một ảnh','Bảng sử dụng: FeatureVectors và FeatureVersions. JOIN theo feature_version giúp đọc được tên bộ bên cạnh phiên bản và độ dài payload.','Bốn dòng tương ứng bốn bộ, không phải bốn ảnh. Độ dài BLOB khác nhau vì số chiều khác nhau; chưa in payload thô.'),
('Kiểm tra dimension, dtype và trạng thái','Bảng sử dụng: FeatureVectors và FeatureVersions. Câu lệnh đọc metadata dùng để giải mã vector đúng kiểu và số chiều.','Cả bốn dòng của ảnh ví dụ đều valid và <f8. FK ghép đảm bảo dimension/dtype khớp với FeatureVersions; kiểm SHA-256 và finite tiếp tục do Python thực hiện.'),
('Tìm ảnh thiếu một hoặc nhiều bộ đặc trưng','Bảng sử dụng: Images, FourFeatureVersionLocks, FeatureVersions và FeatureVectors. CROSS JOIN tạo các tổ hợp ảnh–phiên bản đang khóa, LEFT JOIN phát hiện cả dòng vắng lẫn trạng thái missing.','Chỉ có hf_merged_00209 thiếu B. absent_row là nhãn kết quả do COALESCE tạo ra nếu một dòng hoàn toàn vắng, không phải trạng thái được phép INSERT vào FeatureVectors; snapshot hiện tại không có trường hợp đó.'),
('Truy xuất calibration và median đang dùng','Bảng sử dụng: FourFeatureCalibrations, Calibrations, CalibrationComponents và FeatureVersions. WHERE xác định calibration bốn bộ, tránh đọc lẫn hai median AB lịch sử.','Bốn median khớp Bảng 3.18. Epsilon ở Calibrations là epsilon median; epsilon của C1 được quản lý riêng trong bảng mở rộng.'),
('Truy xuất lịch sử của một ảnh query','Bảng sử dụng: FourFeatureRuns. Câu lệnh đọc lịch sử đã lưu của ảnh gallery, không tạo thêm một run.','Run có top_k=5, status=ok và 1.436 ứng viên sau khi loại query. Timestamp được lưu ở created_at nhưng không cần đưa thêm vào bảng kết quả ngắn.'),
('Lấy năm ảnh gần nhất của một run cụ thể','Bảng sử dụng: FourFeatureResults và Images. Điều kiện mode=fusion cần thiết vì mỗi run có nhiều mode; ORDER BY rank lấy đúng thứ tự đã lưu.','Ảnh đứng đầu là cfd_final_00038.png với D=0.5382964544079022. Trong mode fusion, score bằng D; đây là khoảng cách, không phải độ tin cậy định danh.'),
('JOIN kết quả, metadata và phiên bản đặc trưng','Bảng sử dụng: FourFeatureResults, Images, FourFeatureRunComponents và FeatureVersions. Chọn rank=1 của fusion rồi JOIN component và phiên bản để truy vết cấu hình của lần chạy.','Bốn dòng cùng ảnh kết quả hạng 1 là do mỗi run có bốn component. Đây không phải bốn kết quả khác nhau và không phải cột feature_version nằm trực tiếp trong FourFeatureResults.')]
import sqlite3
from contextlib import closing
with closing(sqlite3.connect((ROOT/'database/four_feature_v1/data/portrait_four_features_v1.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)) as c:
    c.row_factory=sqlite3.Row;c.execute('PRAGMA query_only=ON')
    for j,(q,(title,intro,meaning),pretty) in enumerate(zip(SQL,meanings,sql_pretty),1):
        rows=[dict(r) for r in c.execute(pretty)];assert rows==q['rows']
        h(f'3.9.{j}. {title}',3);p(intro);code(pretty)
        if j==1:
            heads=['Trường','Giá trị'];data=[[k,fmt(v)] for k,v in rows[0].items()];widths=[1.4,4.6]
        elif j==6:
            heads=['Trường','Giá trị'];data=[[k,fmt(v)] for k,v in rows[0].items()];widths=[1.4,4.6]
        elif j==8:
            p('Metadata chung: rank=1, image_id=cfd_final_00038, source=cfd. Các cột phiên bản và trọng số tương ứng được trình bày dưới đây; JSON bằng chứng giữ đủ sáu cột của SELECT.')
            heads=['kind','feature_version','weight'];data=[[r['kind'],r['feature_version'],r['weight']] for r in rows];widths=[.6,4.5,.9]
        else:
            heads=list(rows[0]);data=[[fmt(r[k]) for k in heads] for r in rows];widths=None
        table(f'Kết quả SQL ví dụ {j}',heads,data,widths,source=f'SELECT read-only ví dụ {j}; sql_examples_live.json')
        p(meaning)

h('3.10. CSDL phục vụ tìm kiếm Top-5 như thế nào?')
h('3.10.1. Truy vấn ảnh đã có trong gallery',3)
p('Với ảnh gallery, backend phân giải image_id hoặc tên file đã có, lấy vector query từ cùng dữ liệu SQL đã nạp và dùng calibration đúng phiên bản. Không cần trích xuất lại đặc trưng cho một ảnh đã có. SqlFourGallery đọc metadata, BLOB, binding, version và calibration từ SQLite; sau validation, các ma trận được giữ trong RAM. Web thực hiện bước nạp này một lần khi khởi động và dùng cache qua các request, đồng thời kiểm tra snapshot có thay đổi hay không. [S3, S8]')
p('Python/NumPy tính các khoảng cách thành phần bằng các hàm component_distances và combine hiện có. Euclid được sử dụng cho A/B/C2, Chi-square có hệ số 0,5 cho C1; khoảng cách được chia median và cộng theo trọng số. Sau đó rank_indices loại ID query, sắp xếp tăng theo khoảng cách của mode và dùng image_id làm điều kiện phân xử khi bằng điểm. Fusion lấy năm khoảng cách D nhỏ nhất. Cả năm mode dùng chung giao 1.437 ảnh đầy đủ, nên query đủ bốn bộ có 1.436 ứng viên sau loại self.')
p('Điểm phân công cần nhấn mạnh là SQLite quản lý và cung cấp dữ liệu; Python thực hiện phép tính vector. Các chỉ mục SQL giúp truy xuất metadata/version/run, không phải chỉ mục tìm kiếm vector chuyên dụng. Câu SELECT Top-5 ở mục 3.9.7 đọc lại thứ hạng đã lưu; nó không chứng minh rằng Euclid hoặc Chi-square được tính hoàn toàn bằng SQL. [S3, S4, S8]')
p('Hình 3.7 mô tả luồng truy vấn. Nhánh gallery sử dụng vector query sẵn có; nhánh ảnh ngoài thêm bước trích xuất trước khi dùng cùng gallery và calibration. Cả hai nhánh hội tụ ở các phép tính khoảng cách, chuẩn hóa và fusion hiện hành.')
figure('06_search_flow','Luồng SELECT dữ liệu, tính khoảng cách và trả Top-5','app/server.py; app/external.py; retrieval/fusion_four.py; database/four_feature.py')
h('3.10.2. Truy vấn ảnh ngoài dataset',3)
p('Ứng dụng web hiện hỗ trợ upload PNG/JPEG/WebP, crop vuông và xác nhận preview 256×256. Ảnh query và sản phẩm trích xuất được quản lý tạm theo UUID tại app/runtime/uploads/. Worker trong .venv311 trích A/C1/C2, worker trong .venv-uniface trích B; backend đối chiếu phiên bản và hash thống kê với SQLite. Gallery và calibration phục vụ xếp hạng vẫn được nạp từ DB, không thay bằng một gallery file khác.')
p('Nhánh ảnh ngoài không ghi image_id mới vào Images và không INSERT vector query vào FeatureVectors. Kết quả trả query.image_id=None cùng định danh phiên tạm ở lớp ứng dụng. Nếu thiếu một vector thì full fusion không được tạo. Loại self của nhánh này dùng SHA-256 của PNG crop cuối so với hash gallery; nhánh gallery dùng image_id đã phân giải. Hai cơ chế khác nhau về đầu vào định danh, nên không mô tả cả hai như một câu lệnh SQL duy nhất.')
p('Các worker ảnh ngoài vẫn cần model, môi trường và một số artifact nguồn để trích xuất/xác thực normalization; vì vậy việc gallery đọc từ SQLite không đồng nghĩa toàn bộ quá trình ảnh mới không cần file ngoài DB. Crop thủ công không được trình bày như bằng chứng đã tái hiện alignment lịch sử. Đây là đặc điểm của phiên bản web hiện hành, được đọc từ app/external.py; hồ sơ tích hợp SQLite ngày 24/11/2026 chỉ đánh giá gallery-only và không phải bằng chứng tự thân cho tính năng ảnh ngoài. [S8, S11]')
h('3.10.3. Lưu lịch sử và giải thích kết quả',3)
p('Ở API database.four_feature.query, persist=True tạo run_id UUID và ghi FourFeatureRuns, bốn FourFeatureRunComponents, sau đó các FourFeatureResults trong cùng context transaction. Một run hợp lệ có thể lưu Top-5 ở năm mode, tức 25 dòng kết quả. Query thiếu B vẫn có thể lưu run unavailable và bốn component tham chiếu phiên bản/calibration, nhưng không có result. Trong snapshot có năm run hợp lệ và một run thiếu B, tổng 6 run, 24 component và 125 result.')
p('Web hiện gọi persist=False qua connection mode=ro và query_only=ON, nên không phát sinh lịch sử mới. CLI/database API có thể lưu trên một DB working khi được mở ghi, còn snapshot mà web khóa hash cần giữ ổn định. Query ID của gallery chính là query_image_id tham chiếu Images; không có bảng QueryImages riêng. QueryVectors trong schema là lịch sử A/B cũ, không được sử dụng để tuyên bố các vector query ngoài web hiện đã được lưu bền vững.')

h('3.11. Kiểm thử tính đúng đắn và toàn vẹn CSDL')
h('3.11.1. Kiểm tra cấu trúc và dữ liệu hiện tại',3)
p('Quá trình biên soạn đã mở DB chính, DB nguồn và hai bản backup/restore bằng kết nối chỉ đọc, kiểm integrity_check và foreign_key_check, khảo sát đầy đủ metadata schema, đối chiếu 19 bảng nguồn, giải mã toàn bộ vector hợp lệ và chạy lại các truy vấn so sánh. Các thao tác này không tạo bản ghi hoặc sửa baseline. Báo cáo lưu trước/sau SHA-256 của 194 tệp được bảo vệ, gồm các DB khảo sát, nguồn chương trình, schema, bằng chứng bắt buộc, PDF và Word gốc; không phát hiện thay đổi trong tập đó. [S7]')
table('Kết quả kiểm tra chỉ đọc thực hiện ngày 26/11/2026',['Nội dung','Phương pháp / phạm vi','Kết quả'],[
['Cấu trúc','sqlite_master + table_info + foreign_key_list + index_list/index_info','27 bảng; thêm 8 bảng, 3 index, 1 trigger, 1 view so với nguồn.'],
['Integrity / FK','PRAGMA trên DB chính, nguồn, backup và restore','integrity=ok; không có dòng vi phạm FK.'],
['Khóa và duplicate','PK/UNIQUE trong DDL; bộ ID khi loader nạp','1.438 image_id; bộ ID không trùng khi nạp.'],
['Bảo toàn nguồn','So sánh dòng đầy đủ theo chính sách unchanged/append_only','19 bảng nguồn giữ nguyên mọi dòng đã có.'],
['Vector BLOB','Decode; finite; dtype/shape; hash; encode lại; so với artifact nguồn','5.751 vector khớp chính xác byte.'],
['Dữ liệu thiếu','SELECT status, missing_reason và payload NULL','Một B thiếu đúng HF00209; không có payload giả.'],
['SQL minh họa','Chạy 8 SELECT và câu SELECT BLOB bổ sung','Tất cả thực thi được; bảng kết quả lưu JSON.'],
['SQLite/file parity','6 query gallery; so sánh toàn modes; 5 query có kết quả','35.900 dòng; mọi trường result bằng nhau, max error=0.'],
['Backup/restore','SQL dump hash; count tất cả bảng; full rankings','Hai bản khớp logic, số dòng và kết quả.'],
['Bảo toàn tệp','SHA-256 trước/sau trên 194 tệp được chọn','0 thay đổi; không tuyên bố kiểm mới toàn bộ 17.915 baseline lịch sử.']],[1.15,2.15,2.7])
p('Việc khảo sát DDL xác nhận PK, FK, UNIQUE, indexes, trigger và view đang có. Các tình huống cố ý ghi dữ liệu sai để thử ràng buộc thuộc bộ tests lịch sử sử dụng bản sao RAM/temp; lần viết báo cáo không thử INSERT lỗi vào DB nghiệm thu. Giới hạn này giúp phân biệt bằng chứng quan sát schema hiện tại với bằng chứng thực thi các nhánh từ chối dữ liệu sai.')
h('3.11.2. Kiểm chứng round-trip và xếp hạng',3)
p('Kiểm tra mới so sánh từng vector SQL với vector artifact qua ánh xạ image_id và chỉ số riêng của từng bộ. dtype, shape và payload byte đều phải bằng nhau. Kết quả 5.751/5.751 exact xác nhận tính bảo toàn biểu diễn số khi nhập và giải mã; đây không phải phép đánh giá chất lượng nhận dạng hoặc độ đúng giải phẫu của ROI.')
p('Với năm query đầy đủ, mỗi query có 1.436 ứng viên và năm mode, tạo 5×1.436×5=35.900 dòng xếp hạng được đối chiếu. Query thứ sáu là HF00209, không có kết quả do thiếu B. Các result dictionary của nhánh dùng file và nhánh SQL khớp về ID, rank, score, khoảng cách thô, khoảng cách chuẩn hóa và D. Max error=0 chỉ áp dụng cho phép so sánh hai nhánh tái sử dụng cùng hàm số học này. [S6, S7]')
p('Hồ sơ numerical oracle độc lập của fusion sử dụng phép tính scalar math.fsum và có sai số rất nhỏ khác 0 trong một số đại lượng, ví dụ D tối đa khoảng 4,44×10⁻¹⁶. Vì vậy không được suy rộng kết quả exact SQLite/file thành khẳng định mọi cách tính số thực đều sai số 0. Đồng thời 35.900 là số dòng được so sánh trong evidence, không phải số result đang lưu trong DB: FourFeatureResults chỉ có 125 dòng Top-5. [S10]')
h('3.11.3. Đối chiếu bộ tests nghiệm thu',3)
table('Phạm vi 176 tests trong log tích hợp ngày 24/11/2026',['Nhóm','Số tests','Nguồn và ý nghĩa'],[
['Regression thuật toán / pipeline',140,'Các test_report_v2, A/B/color, C1, C2 và fusion; không phải toàn bộ tests riêng SQLite.'],
['Database A/B cũ',19,'database/tests/test_database.py; codec, import, query, backup và ràng buộc cũ.'],
['Database bốn bộ mới',17,'database/tests/test_four_feature.py; version, binding, FK, corruption, query và missing.'],
['Tổng',176,'tests.log: Ran 176 tests in 32.877s; OK; 0 skip/failure/error.']],[1.7,.65,3.65],source='Đếm trực tiếp các dòng test trong database/four_feature_v1/evidence/tests.log; verification.json')
p('Các kiểm thử bốn bộ bao phủ payload bị sửa kể cả cập nhật hash tự khai báo, schema/artifact sai hash, dtype/dimension, FK/UNIQUE, thứ tự metadata bị đảo, calibration AB dùng sai, missing_B, trọng số không hợp lệ, self/pool/top_k và truy vấn không đọc lại vector/calibration file. Đây là bằng chứng lịch sử được đối chiếu với log và mã tests; không ghi rằng 176 tests đã được chạy lại ngày 26/11/2026. Các phép kiểm mới trong Bảng 3.27 là một đợt kiểm chỉ đọc riêng, không thay thế bộ regression đó.')

h('3.12. Sao lưu và phục hồi CSDL')
p('Hàm database.store.backup dùng SQLite backup API: mở nguồn chỉ đọc, tạo connection đích và gọi original.backup(target), sau đó kiểm integrity_check. Hàm từ chối đích đã tồn tại; nếu lỗi trong quá trình tạo backup thì chỉ xóa file đích mới của chính lần gọi đó. Cách thực hiện này sao lưu qua cơ chế SQLite thay vì sao chép tùy ý một file đang có transaction. [S4]')
p('Hai sản phẩm nghiệm thu hiện có là database/four_feature_v1/backups/portrait_four_features_v1.backup.sqlite3 và database/four_feature_v1/restored/portrait_four_features_v1.sqlite3. File restore là một snapshot phục hồi trong hồ sơ đã có; lần biên soạn không tạo lại hay ghi đè hai file. Các kiểm tra mới mở trực tiếp cả hai chỉ đọc để xác minh tính toàn vẹn và khả năng dùng lại dữ liệu.')
table('Kiểm tra database chính, backup và restore',['Bản dữ liệu','Integrity / FK','Số dòng / kết quả','SHA-256 file'],[
['DB chính','ok / 0 vi phạm','27 bảng; 6 run; 125 result',A['database_sha256']],
['Backup nghiệm thu','ok / 0 vi phạm','Tất cả count và full rankings khớp chính',A['backups'][0]['sha256']],
['Restore nghiệm thu','ok / 0 vi phạm','Tất cả count và full rankings khớp chính',A['backups'][1]['sha256']]],[1.0,1.0,1.8,2.2])
p('Ba bản có cùng SHA-256 của SQL dump logic: '+A['logical_sha256']+'. Hash file DB chính khác hash file backup/restore, nhưng hash biểu diễn logic giống nhau. Điều này cho thấy không thể chỉ dựa vào byte file SQLite để suy ra khác biệt bản ghi; kiểm chứng cần xét thêm schema, dữ liệu và truy vấn. Các kiểm tra mới đã so sánh count của đủ 27 bảng và toàn bộ modes của sáu query giữa ba bản.')
p('Snapshot backup/restore là bằng chứng của thời điểm nghiệm thu, không phải cơ chế sao lưu tự động theo lịch. Nếu một database working được mở ghi để lưu thêm run, số bản ghi và hash có thể thay đổi; muốn bảo vệ lịch sử mới cần tạo một backup mới với đường dẫn khác. Web hiện khóa hash snapshot và chỉ đọc, vì vậy việc cho CLI lưu thêm vào chính file snapshot cũng sẽ khiến điều kiện hash khởi động web không còn khớp. Không có bằng chứng hệ thống đã triển khai lịch backup, chính sách lưu nhiều thế hệ hoặc quy trình phục hồi vận hành nhiều người dùng.')

h('3.13. Đánh giá cơ sở dữ liệu đã xây dựng')
h('3.13.1. Những kết quả đạt được',3)
p('Nhóm đã xây dựng một CSDL quan hệ thực có dữ liệu ảnh, metadata, bốn biểu diễn đặc trưng, phiên bản và calibration. Vector được quản trị bằng BLOB có kiểu/số chiều, khóa ảnh/phiên bản và hash; dữ liệu thiếu được biểu diễn tường minh. SQL gallery adapter cung cấp dữ liệu cho pipeline tìm kiếm hiện hành, đồng thời cho phép lưu run/component/result khi bật persistence. Snapshot web sử dụng chế độ chỉ đọc, giữ được sự ổn định của kho đã nghiệm thu.')
p('Các bằng chứng mới xác nhận bảo toàn byte của 5.751 vector, bảo toàn các dòng trong 19 bảng nguồn và tính đồng nhất xếp hạng giữa nhánh SQL và file trên tập query khảo sát. Backup/restore đọc được, không có vi phạm FK và giữ nguyên nội dung logic. Những kết quả này trả lời cụ thể yêu cầu xây dựng CSDL để quản trị các đặc trưng đã có; chúng không tự khẳng định toàn bộ yêu cầu dataset, alignment hoặc chất lượng nhận dạng đều đã được đáp ứng.')
h('3.13.2. Ưu điểm và hạn chế dựa trên implementation',3)
table('Đánh giá ưu điểm và hạn chế của CSDL hiện hành',['Khía cạnh','Ưu điểm đã có','Hạn chế / giới hạn bằng chứng'],[
['Tổ chức quan hệ','Ảnh, phiên bản, vector và run được tách rõ; có PK/FK/UNIQUE.','Không tuyên bố toàn schema đạt 3NF; JSON/BLOB chứa cấu trúc bên trong.'],
['Truy vết','image_id, row binding, hash nguồn và version locks; không ghép theo thứ tự file.','Policy chứa đường dẫn tuyệt đối; chuyển máy cần kế hoạch phiên bản/xác minh.'],
['Tính đúng lưu trữ','5.751 vector byte exact; payload missing NULL và có lý do.','Tính đúng byte không chứng minh ROI giải phẫu hoặc tính phân biệt danh tính.'],
['Tìm kiếm','Gallery/calibration đọc từ SQLite; dùng lại công thức Python đã kiểm chứng.','Quét vector bằng NumPy trong RAM; chưa có vector index hay benchmark mở rộng.'],
['Tích hợp cục bộ','sqlite3 trong Python, một file DB; web đã cache gallery khi khởi động.','Chưa chứng minh hiệu năng rất nhiều người dùng đồng thời.'],
['Metadata','407 nhãn người nguồn; 1.438 ảnh có phép đo mắt audit.','728 person_id NULL; audit không chứng minh tọa độ alignment gốc.'],
['Độ phủ đặc trưng','Bốn bộ được lưu độc lập và quản lý đúng version.','Một B thiếu; full fusion unavailable với query thiếu bộ.'],
['Vận hành','Backup/restore đã có và được đối chiếu truy vấn.','Chưa có lịch backup tự động, retention hoặc triển khai đa người dùng.'],
['Đánh giá chất lượng','Có parity kiểm số học và xếp hạng giữa SQL/file.','Chưa có relevance ground truth đầy đủ để kết luận accuracy nhận diện.']],[.95,2.5,2.55])
h('3.13.3. Hướng phát triển',3)
p('Về hiệu năng, cần đo riêng thời gian startup/validation, bộ nhớ cache, thời gian tính khoảng cách và độ trễ theo số query đồng thời trước khi lựa chọn tối ưu. Web đã cache vector khi khởi động; hướng tiếp theo là định lượng lợi ích, quản lý invalidation và chia sẻ dữ liệu đọc khi có nhiều worker. Khi quy mô tăng, có thể nghiên cứu vector indexing hoặc DBMS khác, nhưng phải đánh giá tính tương thích với độ đo C1, chuẩn hóa median và fusion hiện tại; đây chưa phải chức năng đã triển khai.')
p('Về dữ liệu, cần bổ sung metadata định danh có nguồn kiểm chứng, nhãn relevance và tập đánh giá độc lập. Phép đo mắt audit phải tiếp tục giữ provenance và vai trò riêng; muốn khẳng định alignment gốc cần bằng chứng từ pipeline lịch sử hoặc một phiên bản tiền xử lý mới được nghiệm thu. Trường hợp thiếu B cần được xử lý ở nguồn trích xuất và được quản trị theo phiên bản, không điền vector giả chỉ để đủ số lượng.')
p('Về vận hành, cần xây dựng chính sách backup theo lịch, lưu nhiều thế hệ, diễn tập phục hồi và đo thời gian khôi phục. Nếu mở rộng sang nhiều người dùng, cần thêm cơ chế quản lý quyền, kiểm soát ghi lịch sử và tách database working khỏi snapshot dùng để kiểm chứng. Những đề xuất này là hướng phát triển; sản phẩm hiện tại đã chứng minh lưu trữ, truy xuất và tính toàn vẹn trong phạm vi cục bộ được khảo sát.')

h('Nguồn tài liệu và bằng chứng của chương',2)
refs=[
('S1','PDF gốc csdldpt.pdf, SHA-256 '+A['pdf_sha256']+'; §1.3 tại trang vật lý 5, §2.5 tại trang vật lý 16–18; Word khung report/Báo Cáo.docx được đọc và giữ nguyên.'),
('S2','database/schema.sql; database/migrations/001_four_features_v1.sql; docs/audits/eye_c1_tools/eye_metadata_extension.sql.'),
('S3','database/four_feature.py: import_database, load_calibration, SqlFourGallery, query.'),
('S4','database/store.py: connect, encode_vector, decode_vector, import_v2, backup.'),
('S5','database/FOUR_FEATURE_INTEGRATION_REPORT.md; docs/audits/FOUR_FEATURE_DATABASE_VERIFICATION.md.'),
('S6','database/verify_four_feature.py và database/four_feature_v1/evidence/: verification.json, schema_inventory.json, sql_examples_results.json, vector_roundtrip.csv, full_ranking_comparison.csv, original_table_preservation.json, tests.log.'),
('S7','Kiểm tra mới ngày 26/11/2026: reports/_database_build/audit_live.json, schema_inventory_live.json, summary_live.json, sql_examples_live.json, preservation_live.json, vector_roundtrip_live.json, query_parity_live.json; tổng hợp tại reports/DATABASE_REPORT_EVIDENCE.md.'),
('S8','retrieval/fusion_four.py; retrieval/search_fusion.py; app/server.py; app/external.py; app/external_worker.py.'),
('S9','docs/FUSION_AB_C1_C2_IMPLEMENTATION_REPORT.md; database/tests/test_database.py; database/tests/test_four_feature.py.'),
('S10','docs/audits/FUSION_AB_C1_C2_NUMERICAL_VERIFICATION.md; outputs/retrieval/fusion_ab_c1_c2_v1/evidence/verification.json.'),
('S11','app/README.md; docs/EXTERNAL_IMAGE_SEARCH_IMPLEMENTATION_REPORT.md; app/external_config.py. Tính năng web/ảnh ngoài là phạm vi hiện hành sau giai đoạn gallery-only của hồ sơ tích hợp DB.')]
for key,text in refs:p(f'[{key}] {text}')

# Avoid brittle manually typed table/figure references: resolve semantic captions.
caption_map={b['caption'].split('. ',1)[1]:b['caption'].split('. ',1)[0] for b in B if b['kind']=='table'}
fixes={
'Bảng 3.13 và các bảng tiếp theo':caption_map['Metadata BLOB của ảnh cfd_final_00001']+' và các bảng tiếp theo',
'Bảng 3.16 được tính':caption_map['Thống kê dữ liệu thực tế tại thời điểm kiểm tra']+' được tính',
'Bảng 3.18. Epsilon':caption_map['Median và epsilon của calibration bốn bộ']+'. Epsilon',
'Bảng 3.27 là':caption_map['Kết quả kiểm tra chỉ đọc thực hiện ngày 26/11/2026']+' là',
'Hình 3.7 ở cuối mục':'Hình 3.6 ở cuối mục',
}
for b in B:
    if b['kind']=='p':
        for old,newtext in fixes.items():b['text']=b['text'].replace(old,newtext)

# Ensure every table has an explicit reference in prose, as requested.
expanded=[]
for b in B:
    if b['kind']=='table':
        ref=b['caption'].split('. ',1)[0]
        if not any(x['kind']=='p' and re.search(re.escape(ref)+r'(?!\d)',x['text']) for x in B):
            title=b['caption'].split('. ',1)[1]
            expanded.append(dict(kind='p',text=f'{ref} trình bày {title[0].lower()+title[1:]}, làm rõ các dữ liệu và ràng buộc được sử dụng trong phần phân tích này.'))
    expanded.append(b)
B=expanded

(BUILD/'chapter_blocks.json').write_text(json.dumps(B,ensure_ascii=False,indent=2),encoding='utf8')

def md_cell(x):return str(x).replace('|','\\|').replace('\n','<br>')
md=[]
for b in B:
    kind=b['kind']
    if kind=='h':md.append('#'*b['level']+' '+b['text'])
    elif kind=='p':md.append(b['text'])
    elif kind=='table':
        md.append('**'+b['caption']+'**\n\n'+'| '+' | '.join(map(md_cell,b['heads']))+' |\n| '+' | '.join(['---']*len(b['heads']))+' |\n'+'\n'.join('| '+' | '.join(md_cell(v) for v in r)+' |' for r in b['rows'])+'\n\n*Nguồn: '+b['source']+'.*')
    elif kind=='figure':md.append(f"![{b['caption']}](database_figures/{b['name']}.png)\n\n*{b['caption']}. Nguồn: {b['source']}.*")
    elif kind=='code':md.append('```'+b['language']+'\n'+b['text']+'\n```')
    elif kind=='equation':md.append('> '+b['text'])
(OUT/'DATABASE_REPORT.md').write_text('\n\n'.join(md)+'\n',encoding='utf8')

from docx import Document
from docx.shared import Pt, Cm, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.style import WD_STYLE_TYPE

doc=Document()
sec=doc.sections[0];sec.page_width=Cm(21);sec.page_height=Cm(29.7)
sec.left_margin=Cm(3);sec.right_margin=Cm(2);sec.top_margin=Cm(2);sec.bottom_margin=Cm(2)
sec.header_distance=Cm(.8);sec.footer_distance=Cm(.9)
def font(run,size=13,bold=None,italic=None,name='Times New Roman'):
    run.font.name=name;run.font.size=Pt(size)
    if bold is not None:run.bold=bold
    if italic is not None:run.italic=italic
    rf=run._element.get_or_add_rPr().find(qn('w:rFonts'))
    if rf is None:rf=OxmlElement('w:rFonts');run._element.get_or_add_rPr().append(rf)
    for k in ['ascii','hAnsi','eastAsia','cs']:rf.set(qn('w:'+k),name)
    run.font.color.rgb=RGBColor.from_string('000000')
def style(name,size):
    s=doc.styles[name] if name in doc.styles else doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
    s.font.name='Times New Roman';s.font.size=Pt(size)
    s.paragraph_format.space_after=Pt(6);s.paragraph_format.line_spacing=1.15;s.paragraph_format.widow_control=True
    return s
style('Normal',13)
for n,size in [('Heading 1',16),('Heading 2',14),('Heading 3',13),('DB Caption',11),('DB Source',9.5),('DB Code',9.3),('DB Equation',13)]:style(n,size)
doc.styles['Normal'].paragraph_format.first_line_indent=Cm(.7)
for level in [1,2,3]:
    s=doc.styles[f'Heading {level}'];s.font.bold=True;s.paragraph_format.keep_with_next=True
    s.paragraph_format.space_before=Pt(12);s.paragraph_format.first_line_indent=Cm(0)
header=sec.header.paragraphs[0];header.alignment=WD_ALIGN_PARAGRAPH.RIGHT
font(header.add_run('CƠ SỞ DỮ LIỆU ĐA PHƯƠNG TIỆN • THIẾT KẾ VÀ TRIỂN KHAI'),9)
footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
font(footer.add_run(''),10)
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');footer._p.append(fld)
doc.core_properties.title='Phần 3: Thiết kế, triển khai và quản trị cơ sở dữ liệu đa phương tiện'
doc.core_properties.subject='Portrait Retrieval — SQLite bốn bộ A/B/C1/C2'
doc.core_properties.author='Nhóm thực hiện đề tài'
def wrap_token(text):
    # Permit line breaks in long actual identifiers without shrinking the whole table.
    text=str(text)
    out=[]
    for token in re.split(r'(\s+)',text):
        if len(token)>22:
            if re.fullmatch('[0-9a-f]{64}',token):token='\n'.join(token[i:i+32] for i in range(0,64,32))
            else:
                token=re.sub(r'([_/:.])',lambda m:m[0]+'\u200b',token)
                token=re.sub(r'(?<=[a-z])(?=[A-Z])','\u200b',token)
        out.append(token)
    return ''.join(out)
def para(text,style_name='Normal',align=None,size=13):
    pp=doc.add_paragraph(style=style_name)
    pp.alignment=align if align is not None else WD_ALIGN_PARAGRAPH.JUSTIFY
    font(pp.add_run(text),size)
    return pp
def cap(text,above=False):
    pp=para(text,'DB Caption',WD_ALIGN_PARAGRAPH.CENTER,11)
    pp.paragraph_format.first_line_indent=Cm(0);pp.paragraph_format.keep_with_next=above
    for r in pp.runs:r.italic=True
    return pp
def source(text):
    pp=para('Nguồn: '+text+'.','DB Source',WD_ALIGN_PARAGRAPH.LEFT,9.5)
    pp.paragraph_format.first_line_indent=Cm(0);return pp
def add_table(b):
    cap(b['caption'],True)
    heads=b['heads'];n=len(heads);weights=b['widths']
    if weights is None:
        weights=[max(5,min(30,max(len(str(r[i])) for r in [heads]+b['rows'])**.70)) for i in range(n)]
    widths=[16*x/sum(weights) for x in weights]
    if 'Kiểu' in heads:
        idx=heads.index('Kiểu')
        if widths[idx]<1.85:
            old=widths[idx]
            widths=[1.85 if j==idx else w*(16-1.85)/(16-old) for j,w in enumerate(widths)]
    t=doc.add_table(rows=1,cols=n);t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    for col,w in zip(t.columns,widths):col.width=Cm(w)
    for ri,row in enumerate([heads]+b['rows']):
        cells=t.rows[0].cells if ri==0 else t.add_row().cells
        for cell,value,w in zip(cells,row,widths):
            cell.width=Cm(w);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            margins=OxmlElement('w:tcMar')
            for edge in ['left','right']:
                item=OxmlElement('w:'+edge);item.set(qn('w:w'),'60');item.set(qn('w:type'),'dxa');margins.append(item)
            cell._tc.get_or_add_tcPr().append(margins)
            pp=cell.paragraphs[0];pp.paragraph_format.first_line_indent=Cm(0)
            pp.paragraph_format.space_after=Pt(3);pp.paragraph_format.space_before=Pt(3);pp.paragraph_format.line_spacing=1.03
            pp.paragraph_format.keep_with_next=False
            font(pp.add_run(wrap_token(value)),10.5,ri==0)
            if ri==0:
                shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E8EFF4');cell._tc.get_or_add_tcPr().append(shade)
        trpr=t.rows[ri]._tr.get_or_add_trPr();el=OxmlElement('w:cantSplit');trpr.append(el)
        if ri==0:el=OxmlElement('w:tblHeader');trpr.append(el)
    borders=OxmlElement('w:tblBorders')
    for edge in ['top','left','bottom','right','insideH','insideV']:
        el=OxmlElement('w:'+edge);el.set(qn('w:val'),'single');el.set(qn('w:sz'),'4');el.set(qn('w:color'),'9CAAB5');borders.append(el)
    t._tbl.tblPr.append(borders)
    for cell in t.rows[-1].cells:
        for pp in cell.paragraphs:pp.paragraph_format.keep_with_next=True
    source(b['source'])
for b in B:
    if b['kind']=='h':
        pp=doc.add_paragraph(style=f"Heading {b['level']}");font(pp.add_run(b['text']),16 if b['level']==1 else 14 if b['level']==2 else 13,True)
        pp.alignment=WD_ALIGN_PARAGRAPH.CENTER if b['level']==1 else WD_ALIGN_PARAGRAPH.LEFT
    elif b['kind']=='p':
        pp=para(b['text'])
        if re.match(r'^\[S\d+\]',b['text']):
            pp.alignment=WD_ALIGN_PARAGRAPH.LEFT;pp.paragraph_format.first_line_indent=Cm(0)
    elif b['kind']=='table':add_table(b)
    elif b['kind']=='code':
        pp=doc.add_paragraph(style='DB Code');pp.paragraph_format.first_line_indent=Cm(0)
        pp.paragraph_format.keep_together=True;pp.paragraph_format.line_spacing=1.02
        font(pp.add_run(b['text']),9.3,name='Consolas')
    elif b['kind']=='equation':
        pp=para(b['text'],'DB Equation',WD_ALIGN_PARAGRAPH.CENTER,13);pp.paragraph_format.first_line_indent=Cm(0)
    elif b['kind']=='figure':
        from PIL import Image
        path=OUT/'database_figures'/(b['name']+'.png')
        with Image.open(path) as im:w,hpx=im.size
        width=6.22;height=width*hpx/w
        if height>8.25:width*=8.25/height
        pp=doc.add_paragraph();pp.paragraph_format.first_line_indent=Cm(0);pp.alignment=WD_ALIGN_PARAGRAPH.CENTER
        pp.paragraph_format.keep_with_next=True;pp.paragraph_format.line_spacing=1
        pp.add_run().add_picture(str(path),width=Inches(width))
        cap(b['caption'],True);source(b['source'])
doc.save(OUT/'DATABASE_REPORT.docx')
print(json.dumps(dict(blocks=len(B),tables=nt,figures=nf,paragraphs=sum(b['kind']=='p' for b in B),markdown_bytes=(OUT/'DATABASE_REPORT.md').stat().st_size),ensure_ascii=False))
