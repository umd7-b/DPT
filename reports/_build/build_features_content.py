"""Read-only audit of feature artifacts; create report-only figures and blocks."""
from pathlib import Path
import sys, csv, json, hashlib, platform, importlib.metadata as md
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
from features.C1_lbp.src.full_v04 import V04Context
from features.C1_lbp.src.lbp236 import REGIONS
from features.C2_hog.src.root_hog import extract_c2

OUT = ROOT/'reports/_build'
ASSETS = ROOT/'reports/assets'
OUT.mkdir(parents=True, exist_ok=True)
ASSETS.mkdir(parents=True, exist_ok=True)
def read(p): return json.loads((ROOT/p).read_text(encoding='utf-8'))
def rows(p):
    with (ROOT/p).open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def arr(p): return np.load(ROOT/p,allow_pickle=False)
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fmt(v): return f'{float(v):.9f}'

source_paths=[
 'outputs/A_geometry/features/features_A_raw.npy',
 'outputs/A_geometry/features_report_v2/features_A_normalized.npy',
 'outputs/A_geometry/features_report_v2/metadata.csv',
 'outputs/A_geometry/features_report_v2/normalization_stats.npz',
 'outputs/B_color/color_features_report_v2/features_B_raw.npy',
 'outputs/B_color/color_features_report_v2/features_B_after_moments.npy',
 'outputs/B_color/color_features_report_v2/features_B_normalized.npy',
 'outputs/B_color/color_features_report_v2/feature_rows.csv',
 'outputs/B_color/color_features_report_v2/manifest.csv',
 'outputs/B_color/color_features_report_v2/moment_normalization_stats.npz',
 'outputs/B_color/color_features_report_v2/final_normalization_stats.npz',
 'outputs/C1_lbp/full_v04/features_C1.npy','outputs/C1_lbp/full_v04/counts.npy',
 'outputs/C1_lbp/full_v04/eligible_centres.npy','outputs/C1_lbp/full_v04/feature_rows.csv',
 'outputs/C1_lbp/full_v04/extraction_status.csv','outputs/C1_lbp/full_v04/verification.json',
 'outputs/C1_lbp/roi_remediation_v0_4/candidate_contract_v0_4.json',
 'outputs/C2_hog/full_v1/features_C2.npy','outputs/C2_hog/full_v1/raw_cells.npy',
 'outputs/C2_hog/full_v1/raw_blocks.npy','outputs/C2_hog/full_v1/root_blocks.npy',
 'outputs/C2_hog/full_v1/feature_rows.csv','outputs/C2_hog/full_v1/verification.json',
 'outputs/C2_hog/full_v1/hand_calculation.json','docs/audits/evidence/dataset_landmarks478.npz',
 'outputs/A_geometry/landmarks_478/cfd_final_00001_478.png',
 'outputs/A_geometry/landmarks_68/cfd_final_00001_68.png',
 'outputs/B_color/uniface_full/masks/skin/cfd_final_00001_skin_mask.png',
 'outputs/B_color/uniface_full/masks/hair/cfd_final_00001_hair_mask.png',
 'outputs/C2_hog/evidence/cfd_final_00001_pipeline.png',
 'features/A_geometry/src/geometry_features.py','features/A_geometry/src/report_v2.py',
 'features/B_color/src/color_features.py','features/B_color/src/report_v2.py',
 'features/C1_lbp/src/lbp236.py','features/C1_lbp/src/full_v04.py',
 'features/C2_hog/src/root_hog.py',
 'docs/audits/AB_V2_IMPLEMENTATION_REPORT.md','docs/audits/A150_FORMULA_VERIFICATION.md',
 'docs/audits/B144_FORMULA_VERIFICATION.md','docs/C1_FULL_IMPLEMENTATION_REPORT.md',
 'docs/audits/C1_FULL_NUMERICAL_VERIFICATION.md','docs/C1_lbp_236_feature_spec.md',
 'docs/C1_final_roi_contract.md','docs/C2_FULL_IMPLEMENTATION_REPORT.md',
 'docs/C2_ROOT_HOG_324_SPEC.md','docs/audits/C2_NUMERICAL_VERIFICATION.md',
 '.venv311/pyvenv.cfg','.venv-uniface/pyvenv.cfg',
]
before = {p:sha(ROOT/p) for p in source_paths}
ar = rows('outputs/A_geometry/features_report_v2/metadata.csv')
br = rows('outputs/B_color/color_features_report_v2/feature_rows.csv')
bm = rows('outputs/B_color/color_features_report_v2/manifest.csv')
c1r = rows('outputs/C1_lbp/full_v04/feature_rows.csv')
c2r = rows('outputs/C2_hog/full_v1/feature_rows.csv')
identity='cfd_final_00001'
ia=int(next(r for r in ar if r['image_id']==identity)['a_row_index'])
ib=int(next(r for r in br if r['image_id']==identity)['feature_row_index'])
i1=int(next(r for r in c1r if r['image_id']==identity)['feature_row_index'])
i2=int(next(r for r in c2r if r['image_id']==identity)['feature_row_index'])
A=arr('outputs/A_geometry/features/features_A_raw.npy')
Az=arr('outputs/A_geometry/features_report_v2/features_A_normalized.npy')
B=arr('outputs/B_color/color_features_report_v2/features_B_raw.npy')
Bp=arr('outputs/B_color/color_features_report_v2/features_B_after_moments.npy')
Bz=arr('outputs/B_color/color_features_report_v2/features_B_normalized.npy')
C1=arr('outputs/C1_lbp/full_v04/features_C1.npy')
counts=arr('outputs/C1_lbp/full_v04/counts.npy')
eligible=arr('outputs/C1_lbp/full_v04/eligible_centres.npy')
C2=arr('outputs/C2_hog/full_v1/features_C2.npy')
cells=arr('outputs/C2_hog/full_v1/raw_cells.npy')
blocks=arr('outputs/C2_hog/full_v1/raw_blocks.npy')
roots=arr('outputs/C2_hog/full_v1/root_blocks.npy')
assert A.shape==Az.shape==(1438,150) and B.shape==Bp.shape==Bz.shape==(1437,144)
assert C1.shape==(1438,236) and C2.shape==(1438,324)
assert all(x.dtype==np.float64 for x in [Az,B,Bp,Bz,C1,C2])
assert np.array_equal(counts.sum(axis=2),eligible)
assert np.array_equal(C1.reshape(-1,4,59), counts.astype(float)/eligible[:,:,None])
assert np.allclose(np.linalg.norm(C2,axis=1),1,rtol=0,atol=1e-12)
image_path=Path(next(r for r in ar if r['image_id']==identity)['image_path'])
source_paths.append(str(image_path)); before[str(image_path)]=sha(image_path)
bgr=cv2.imread(str(image_path)); rgb=cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)
assert bgr.shape==(256,256,3)

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':11,'figure.facecolor':'white'})
fig,axs=plt.subplots(2,2,figsize=(10,8.2),gridspec_kw={'height_ratios':[1,1]})
for ax,p,title in [(axs[0,0],image_path,'Ảnh gốc: cfd_final_00001.png'),
 (axs[0,1],ROOT/'outputs/A_geometry/landmarks_478/cfd_final_00001_478.png','478 landmarks đã lưu'),
 (axs[1,0],ROOT/'outputs/A_geometry/landmarks_68/cfd_final_00001_68.png','68 landmarks được chọn')]:
    ax.imshow(cv2.cvtColor(cv2.imread(str(p)),cv2.COLOR_BGR2RGB));ax.set_title(title);ax.axis('off')
axs[1,1].plot(np.arange(150),Az[ia],lw=1,color='#1565a3')
axs[1,1].axvline(135.5,color='#9c4630',ls='--',lw=1)
axs[1,1].set(xlabel='Chỉ số chiều (0-based)',ylabel='Giá trị sau Z-score v2',title='Vector A150 thực tế; vạch tách 136 + 14')
axs[1,1].grid(alpha=.2)
fig.tight_layout();fig.savefig(ASSETS/'feature_A_actual.png',dpi=180,bbox_inches='tight');plt.close(fig)

skin=cv2.imread(str(ROOT/'outputs/B_color/uniface_full/masks/skin/cfd_final_00001_skin_mask.png'),0)
hair=cv2.imread(str(ROOT/'outputs/B_color/uniface_full/masks/hair/cfd_final_00001_hair_mask.png'),0)
fig,axs=plt.subplots(1,4,figsize=(12,3.3))
for ax,data,title in zip(axs,[rgb,skin,hair,np.where((skin|hair)[...,None]>0,rgb,255)],['Ảnh gốc','Mask da thô: class 1','Mask tóc thô: class 17','Pixel dùng tính đặc trưng']):
    ax.imshow(data,cmap='gray',vmin=0,vmax=255);ax.set_title(title);ax.axis('off')
fig.tight_layout();fig.savefig(ASSETS/'feature_B_masks_actual.png',dpi=190,bbox_inches='tight');plt.close(fig)

with np.load(ROOT/'docs/audits/evidence/dataset_landmarks478.npz',allow_pickle=False) as z:
    lm = z['points'][list(z['image_names']).index(identity+'.png')]
context=V04Context(); polygons=context.polygons(lm)
colors=['#ffb000','#e04444','#33a060','#4274e0']
labels=['Trán / lông mày','Má trái (theo ảnh)','Má phải (theo ảnh)','Mũi / miệng']
fig,axs=plt.subplots(2,2,figsize=(11,8),gridspec_kw={'height_ratios':[1.15,.85]})
axs[0,0].imshow(rgb);axs[0,0].set_title('Ảnh đầu vào 256×256');axs[0,0].axis('off')
axs[0,1].imshow(rgb)
for name,color,label in zip(REGIONS,colors,labels):
    axs[0,1].add_patch(Polygon(polygons[name],closed=True,facecolor=color,alpha=.18,edgecolor=color,lw=2))
    axs[0,1].plot([],[],color=color,label=label)
axs[0,1].legend(fontsize=8,loc='lower left',framealpha=.9)
axs[0,1].set_title('Bốn polygon ROI v0.4 thực tế');axs[0,1].axis('off')
axs[1,0].bar(np.arange(59),C1[i1,:59],width=.85,color=colors[0])
axs[1,0].set(title='Histogram vùng trán / lông mày',xlabel='Bin 0…58',ylabel='count / N');axs[1,0].grid(axis='y',alpha=.2)
for j,(label,color) in enumerate(zip(labels,colors)):
    axs[1,1].add_patch(Rectangle((j*59,0),59,1,facecolor=color,alpha=.8))
    axs[1,1].text(j*59+29.5,.6,f'{j*59}…{j*59+58}',ha='center',va='center',fontsize=10)
    axs[1,1].text(j*59+29.5,.22,f'59 bins\nL1 = {C1[i1,j*59:(j+1)*59].sum():.1f}',ha='center',va='center',fontsize=9)
axs[1,1].set(xlim=(0,236),ylim=(-.18,1.2),title='Bố cục vector: 4 × 59 = 236 chiều');axs[1,1].axis('off')
fig.tight_layout();fig.savefig(ASSETS/'feature_C1_v04_actual.png',dpi=180,bbox_inches='tight');plt.close(fig)

computed=extract_c2(bgr)
assert np.array_equal(computed['vector'],C2[i2])
fig,axs=plt.subplots(2,2,figsize=(11,7))
theta=computed['orientation']; mag=computed['magnitude']
im=axs[0,0].imshow(np.ma.masked_where(mag==0,theta),cmap='hsv',vmin=0,vmax=180)
axs[0,0].set_title('Hướng gradient unsigned (độ)');axs[0,0].axis('off');fig.colorbar(im,ax=axs[0,0],fraction=.046)
axs[0,0].add_patch(Rectangle((40,48),80,96,fill=False,edgecolor='white',lw=2,ls='--'))
axs[0,0].text(43,58,'Block 4',color='black',fontsize=10,bbox=dict(facecolor='white',alpha=.9,edgecolor='none'))
axs[0,1].bar(np.arange(9)*20+10,cells[i2,2,2],width=17,color='#4274e0')
axs[0,1].set(xlabel='Tâm bin hướng (độ)',ylabel='Tổng magnitude',title='Cell (row 2, col 2): 9 bins')
axs[1,0].bar(np.arange(36),blocks[i2,4],color='#33a060')
axs[1,0].set(xlabel='Component 0…35',ylabel='Tổng magnitude',title='Block 4: 2×2 cells, origin (1,1)')
axs[1,1].plot(np.arange(324),C2[i2],color='#9c4630',lw=1)
for k in range(1,9):axs[1,1].axvline(k*36-.5,color='gray',alpha=.25,lw=.6)
axs[1,1].set(xlabel='Chỉ số chiều (0-based)',ylabel='Root-HOG sau L2',title='Vector C2_324 thực tế; ‖v‖₂ = 1')
fig.tight_layout();fig.savefig(ASSETS/'feature_C2_hist_actual.png',dpi=180,bbox_inches='tight');plt.close(fig)

blocks_out=[]
def h(t):blocks_out.append(dict(type='heading',level=2,text=t))
def p(t):blocks_out.append(dict(type='p',text=t))
def eq(t):blocks_out.append(dict(type='equation',text=t))
def table(c,headers,rr):blocks_out.append(dict(type='table',caption=c,headers=headers,rows=rr))
def figure(path,caption,w=6.1):blocks_out.append(dict(type='figure',path=path,caption=caption,width_inches=w))
h('3.1. Môi trường và công nghệ triển khai')
p('Hệ thống được triển khai bằng Python theo các mô-đun trích xuất, truy hồi và quản trị dữ liệu. Đầu vào của kho là ảnh chân dung 256×256 pixel; OpenCV đọc ảnh ở thứ tự kênh BGR uint8, còn giao diện và mô hình nhận RGB khi cần. Các vector dùng trong truy hồi hiện hành được lưu dưới dạng float64. Phiên bản trong Bảng 3.1 được đọc trực tiếp từ metadata các môi trường và đối chiếu với feature_schema.json; không suy ra từ tên thư mục.')
table('Bảng 3.1. Công nghệ và phiên bản được xác minh', ['Công nghệ','Phiên bản thực tế','Vai trò','Mô-đun'],[
 ['CPython','3.11.9, cả hai venv','Thực thi pipeline','A/B/C1/C2; workers'],
 ['NumPy','2.4.6','Mảng số, chuẩn hóa, khoảng cách','features/; retrieval/'],
 ['OpenCV','5.1.0; package 5.1.0.95','Đọc ảnh, đổi màu, ROI/mask','A_geometry; B_color; C1; C2'],
 ['MediaPipe','1.2.3, .venv311','Face Landmarker 478 điểm','geometry_features.py'],
 ['UniFace','4.3.0, .venv-uniface','BiSeNet RESNET18 face parsing','batch_uniface.py'],
 ['ONNX Runtime','1.32.0, .venv-uniface','Thực thi mô hình parsing','UniFace BiSeNet'],
 ['Pillow','13.0.0','Giải mã ảnh, EXIF, crop/resize','app/external.py'],
 ['SQLite','3.45.1, sqlite3 của Python 3.11.9','CSDL nhúng, BLOB và lịch sử','database/; app/'],
 ['http.server','Thư viện chuẩn Python 3.11.9','HTTP/API đa luồng; Web HTML/CSS/JS','app/server.py; app/static/app.js'],
])
p('Hai môi trường .venv311 và .venv-uniface đều dùng Python 3.11.9 nhưng tách các phụ thuộc suy luận: A/MediaPipe chạy ở môi trường thứ nhất; B/UniFace và ONNX Runtime chạy ở môi trường thứ hai. Worker giao tiếp bằng artifact và JSON để tránh trộn site-packages. C1 và C2 xử lý NumPy/OpenCV, không yêu cầu chạy lại hai mô hình trên toàn kho. Các môi trường .venv/.venv-1 dùng Python 3.15 không phải căn cứ để gán phiên bản cho các lượt trích xuất đã được kiểm chứng. Kiến trúc Web và thông tin môi trường chạy ứng dụng được trình bày ở Phần 4.')
h('3.2. Kiến trúc tổng thể hệ thống trích xuất')
p('Hình 3.1 mô tả luồng xử lý từ kho ảnh đến dữ liệu sẵn sàng truy vấn. Bộ đọc ảnh liên kết ảnh, metadata và hàng vector bằng image_id; không giả định thứ tự của catalog, mảng landmarks và ma trận đặc trưng trùng nhau. Nhánh A dùng các điểm mốc; nhánh B dùng mask phân vùng; C1 dùng bốn polygon ROI; C2 dùng crop đã khóa. Mỗi nhánh tạo vector và trạng thái hợp lệ/thiếu riêng. Ba nhóm thuộc tính trong thiết kế là A (hình học), B (màu) và C (kết cấu); nhóm C có hai cách biểu diễn độc lập C1 và C2. Vì vậy cài đặt quản trị bốn vector A/B/C1/C2. Cụm “lưu thành ba cột riêng” ở mục 2.5.1 được giữ nguyên như cách diễn đạt khái niệm của tài liệu gốc; schema SQLite thực tế dùng các hàng FeatureVectors khóa theo image_id và feature_version, không triển khai ba cột vật lý để chứa bốn vector. Mục 3.8 trình bày cấu trúc này mà không sửa định nghĩa hoặc công thức Phần 2.')
p('Mô-đun A_geometry nhận ảnh và tạo A150 thô, sau đó report_v2.transform áp dụng tham số Z-score đã fit trên kho. B_color nhận ảnh cùng raw masks da/tóc, tạo hai vùng 72 chiều, chuẩn hóa Lab24 trước khi ghép và chuẩn hóa final144. C1_lbp nhận ảnh cùng landmarks 478 điểm đã lưu, ràng buộc ROI v0.4 để tạo 4×59 histogram L1. C2_hog nhận ảnh và cắt vùng 160×192, tạo 324 thành phần Root-HOG rồi L2 toàn vector. SQLite lưu phiên bản, trạng thái, vector và tham số; hiệu chuẩn median dùng các cặp ID đại diện cố định. Trong cài đặt hiện tại calibration được tính từ artifact trước rồi nhập SQLite cùng các vector; sơ đồ thể hiện quan hệ dữ liệu, không khẳng định thứ tự giao dịch ngược với mã nguồn.')
h('3.3. Triển khai Bộ A — 150 chiều')
p('MediaPipe Face Landmarker trả 478 tọa độ (x,y) theo pixel. Danh sách INDICES trong geometry_features.py chọn 68 điểm gồm hàm 17, hai lông mày 5+5, mũi 9, hai mắt 6+6 và môi 20. Cài đặt lấy trung bình sáu điểm mí cho mỗi tâm mắt L và R; tâm chung E=(L+R)/2 và d=‖L−R‖₂. Mỗi điểm được biến đổi p′=(p−E)/d, rồi tuần tự hóa x0,y0,…,x67,y67 thành 136 giá trị. Mười bốn tỉ lệ/góc hình học được tính từ các mốc ban đầu và ghép phía sau để thành A150. Tâm hai mắt của ảnh cfd_final_00001.png cách nhau 80.790840 pixel theo metadata của extractor.')
eq('Araw = [x′0, y′0, …, x′67, y′67, r0, …, r13] ∈ R¹⁵⁰;   zAj = (Araw,j − μAj)/(σAj + 10⁻⁸), ddof = 0.')
p('A thô được giữ float32 ở artifact lịch sử; chuẩn hóa v2 thực hiện phép tính float64 và lưu mean, raw_sigma, epsilon, effective_divisor, fit_count=1438 cùng hash nguồn. Query sử dụng lại đúng thống kê này, không fit lại. Công thức v2 đã khắc phục quy tắc std_safe của bản cũ; báo cáo A150_FORMULA_VERIFICATION mô tả hiện trạng cũ nên phải đọc cùng AB_V2_IMPLEMENTATION_REPORT và verification_summary.json. Kết luận số học không thay thế xác minh giải phẫu: ánh xạ 478→68, định nghĩa tâm mắt và một số endpoint của 14 thành phần còn giới hạn đã ghi trong audit A.')
figure('reports/assets/feature_A_actual.png','Hình 3.2. Kết quả thực nghiệm A trên cfd_final_00001.png: ảnh gốc, 478 điểm, 68 điểm được chọn và vector A150 v2. Nguồn: outputs/A_geometry/landmarks_478, landmarks_68 và features_report_v2; đồ thị vẽ trực tiếp từ vector đã lưu.')
p('Hình 3.2 cho thấy dữ liệu trung gian của cùng một ảnh; Bảng 3.2 chọn các chiều tọa độ và hình học để minh họa. Mọi chỉ số chiều trong Phần 3 dùng quy ước 0-based; ảnh 68 mốc giữ nguyên nhãn hiển thị 1…68 của output gốc. Các chiều 0…135 là tọa độ xen kẽ x,y; 136…149 theo thứ tự FEATURE_NAMES trong geometry_features.py. Toàn bộ giá trị còn lại được xác định bằng image_id, a_row_index trong metadata.csv và ma trận features_A_normalized.npy.')
table('Bảng 3.2. Một số giá trị A thực tế của cfd_final_00001.png', ['Chiều','Ý nghĩa','A thô','A chuẩn hóa v2'],[
 [str(j),name,fmt(A[ia,j]),fmt(Az[ia,j])] for j,name in [(0,'x′ điểm 0'),(1,'y′ điểm 0'),(2,'x′ điểm 1'),(136,'Rộng mặt / cao mặt'),(137,'Khoảng cách mắt / cao mặt'),(142,'Rộng mũi / khoảng cách mắt'),(149,'Góc cằm (độ)')]])
h('3.4. Triển khai Bộ B — 144 chiều')
p('UniFace BiSeNet RESNET18 phân loại pixel; mask da là class 1 và mask tóc là class 17. Luồng B hiện hành dùng raw masks, không erosion, không gộp class mũi và không lọc saturation để thay dữ liệu. Mỗi vùng phải có ít nhất 100 pixel. Chỉ pixel gốc được mask chọn mới tham gia thống kê, tránh đưa nền đen của ảnh hiển thị vào histogram. Hình 3.3 là mask dự đoán thật; mask hợp lệ về định dạng/hash không đồng nghĩa đã đạt kiểm định ngữ nghĩa bằng nhãn người gán.')
p('Mỗi vùng tạo 72 chiều: histogram HSV H–S 12×4=48 bins chuẩn hóa L1; ba kênh Lab, mỗi kênh mean, population std, skewness và Pearson kurtosis tạo 12 moments; phần Hue gồm histogram 10 bins chuẩn hóa L1, circular mean và circular std tạo 12 chiều. Thứ tự vùng là skin72 rồi hair72. Hai histogram dùng dữ liệu HSV OpenCV H∈[0,180), S∈[0,256); Lab được đổi từ ảnh BGR float32/255 sang CIE Lab, không dùng Lab uint8 làm cùng đại lượng.')
figure('reports/assets/feature_B_masks_actual.png','Hình 3.3. Kết quả thực nghiệm face parsing của cfd_final_00001.png; mask da thô có 24441 pixel, mask tóc thô có 16852 pixel. Nguồn: outputs/B_color/uniface_full/masks và receipt của ảnh; không dùng các mask clean để tính B v2.')
p('B v2 thực hiện hai giai đoạn riêng: fit mean/sigma trên 24 Lab moments, chuẩn hóa 12 moments khi mỗi vùng vẫn tách riêng; sau đó ghép skin72+hair72, fit bộ thống kê final144 trên dữ liệu sau bước moments và chuẩn hóa cả 144 chiều. Cả hai giai đoạn dùng population std (ddof=0), divisor=1 nếu sigma<10⁻⁸, ngược lại divisor=sigma. Đây là quy ước của B đã khóa, không thay bằng sigma+epsilon của A. Các HS/Hue giữ nguyên ở bước Lab, nhưng vẫn được chuẩn hóa tại bước final144. Query áp dụng đúng hai bộ thống kê đóng băng theo cùng thứ tự.')
table('Bảng 3.3. Mẫu B144 của cfd_final_00001.png qua hai giai đoạn', ['Chiều / nhóm','Raw','Sau Lab24','Final144'],[[str(j)+' / '+name,fmt(B[ib,j]),fmt(Bp[ib,j]),fmt(Bz[ib,j])] for j,name in [(0,'da HS bin0'),(48,'da Lab L mean'),(49,'da Lab L std'),(60,'da Hue bin0'),(70,'da Hue mean vòng'),(71,'da Hue std vòng'),(72,'tóc HS bin0'),(120,'tóc Lab L mean'),(132,'tóc Hue bin0')]])
p('Nguồn Bảng 3.3 là features_B_raw.npy, features_B_after_moments.npy và features_B_normalized.npy trong color_features_report_v2, liên kết bằng feature_rows.csv. Với hf_merged_00209.png, vùng tóc không đáp ứng điều kiện tối thiểu nên trạng thái là missing_B; không tạo vector giả bằng zero-fill. Bảng manifest giữ đủ 1438 ảnh để phân biệt thiếu vector với ảnh bị loại khỏi catalog. 1437 ảnh còn lại cung cấp vector B hợp lệ.')
h('3.5. Triển khai Bộ C1 — LBP 236 chiều')
p('Bộ C1 dùng ROI v0.4 gồm trán/lông mày, má trái và má phải theo người xem, mũi/miệng. Polygon được tính từ landmarks 478 điểm trong hệ tọa độ mắt, với endpoint và offset đã khóa trong candidate_contract_v0_4.json. ROI v0.4 là lựa chọn triển khai của nhóm, trạng thái giải phẫu vẫn PROVISIONAL. Biên FACE_OVAL phía trên không phải annotation chân tóc; mốc lông mày chỉ là proxy, và che khuất/tóc/kính vẫn có thể xuất hiện trong ROI. Việc đủ tâm hợp lệ không chứng nhận mọi vùng đúng giải phẫu tuyệt đối.')
p('Ảnh xám dùng quy ước số nguyên đã khóa: gray=(1868B+9617G+4899R+8192)//16384. LBP lấy P=8 lân cận, bán kính R=2; nội suy song tuyến tính float64 và so sánh neighbor≥center. Codebook giữ riêng 58 mẫu uniform và gộp 198 mẫu nonuniform vào bin58, tạo 59 bins. Mỗi tâm phải có toàn bộ footprint hỗ trợ 21 vị trí trong cùng raw ROI và ảnh; nếu vùng có dưới 64 tâm hợp lệ thì trả missing_C1. Các vùng chồng nhau vẫn pooling độc lập.')
eq('hr,b = count(r,b)/Nr, b=0…58;  Σb hr,b = 1;   C1 = [h0,h1,h2,h3] ∈ R²³⁶.')
p('Không áp global L1, L2 hoặc Z-score cho C1: tổng mỗi vùng bằng 1 và tổng cả vector xấp xỉ 4. Khoảng cách sử dụng Chi-square với hệ số 0.5, trình bày tại mục 4.3. Lớp V04Context trong full_v04.py ràng buộc ROI mới với kernel lbp236.py giữ nguyên; dependency ROI v0.2 của spec ban đầu được lưu như lịch sử, không âm thầm sửa thành v0.4. Mỗi hàng vector gắn feature version C1_LBP236_FULL_ROI_V04_v1 và hash ROI/spec.')
figure('reports/assets/feature_C1_v04_actual.png','Hình 3.4. Kết quả thực nghiệm C1 trên cfd_final_00001.png: polygon theo contract v0.4 và histogram trán/lông mày từ features_C1.npy. Ô bố cục 4×59 là sơ đồ nguyên lý biểu diễn thứ tự vector; không thay thế kiểm định giải phẫu ROI.')
table('Bảng 3.4. Histogram C1 thực tế của cfd_final_00001.png', ['Vùng / chiều','Tâm Nr','Bin0','Bin1','Bin58','Tổng L1'],[[labels[r]+' / '+str(r*59)+'…'+str(r*59+58),str(int(eligible[i1,r])),fmt(C1[i1,r*59]),fmt(C1[i1,r*59+1]),fmt(C1[i1,r*59+58]),f'{C1[i1,r*59:(r+1)*59].sum():.15f}'] for r in range(4)])
p('Kiểm tra trực tiếp counts.npy, eligible_centres.npy và features_C1.npy xác nhận counts.sum=N và từng histogram bằng count/N trên toàn bộ 5752 vùng của 1438 ảnh. Bảng 3.4 và Hình 3.4 cùng lấy một hàng đã xác minh bằng image_id. Hiện có 1438 vector float64(236), không missing_C1; kết quả này chỉ xác nhận các điều kiện hình học/hỗ trợ/số học đã định nghĩa, không xóa các giới hạn của ROI.')
h('3.6. Triển khai Bộ C2 — Root-HOG 324 chiều')
p('C2 nhận ảnh BGR uint8 256×256 và crop cố định bgr[32:224,48:208], tức ROI cao 192, rộng 160 pixel. Đây là quy ước triển khai đã khóa do thiếu provenance crop lịch sử; không gán tọa độ này thành yêu cầu nguyên văn của PDF hoặc chứng nhận giải phẫu. ROI chia 4×4 cells, mỗi cell rộng 40 và cao 48 pixel. Ảnh xám dùng cùng quy ước integer của C1; không thay gradient sai phân trung tâm bằng Sobel.')
eq('Gx(x,y)=I(x+1,y)−I(x−1,y); Gy(x,y)=I(x,y+1)−I(x,y−1); M=√(Gx²+Gy²); θ=atan2(Gy,Gx) mod 180°.')
p('Mỗi pixel bên trong ROI bỏ phiếu magnitude vào một trong 9 bins hướng [0°,20°),…,[160°,180°) của đúng cell chứa pixel; không nội suy hướng/không gian. Perimeter 1 pixel không góp vote, còn 30020 tâm gradient mỗi ảnh. Block 2×2 cells trượt một cell tạo 3×3=9 blocks; mỗi block ghép 4×9=36 giá trị theo row-major. Root normalization thực hiện sqrt(h/(sum_block+10⁻⁸)) trên từng block. Chín block ghép 324 chiều rồi chia L2 toàn vector, không cộng epsilon ở bước L2 cuối, không L2-Hys/clip hoặc L2 từng block. Final norm bằng 0 dẫn đến missing_C2 thay vì vector giả.')
figure('outputs/C2_hog/evidence/cfd_final_00001_pipeline.png','Hình 3.5. Kết quả thực nghiệm C2 có sẵn: ảnh nguồn và crop khóa, lưới 4×4, ảnh xám, magnitude và Gx/Gy. Nguồn: outputs/C2_hog/evidence/cfd_final_00001_pipeline.png. Magnitude/Gx/Gy được scale riêng để hiển thị, không đưa ảnh display vào extractor.')
p('Hình 3.6 bổ sung hướng gradient, histogram một cell/block và vector cuối, được vẽ trực tiếp từ raw_cells.npy, raw_blocks.npy và features_C2.npy. Ví dụ tại ROI(x=80,y=96), tương ứng pixel nguồn (128,128), cường độ trái/phải/trên/dưới là 201/205/199/201. Do đó Gx=4, Gy=2, magnitude=√20=4.472135955 và hướng 26.565051177° vào bin1. Tổng histogram của cell(2,2),bin1 là tổng nhiều pixel, không chỉ vote của pixel minh họa.')
figure('reports/assets/feature_C2_hist_actual.png','Hình 3.6. Kết quả thực nghiệm C2 của cfd_final_00001.png: hướng unsigned, histogram cell(2,2), block4 và vector324. Tái tạo từ ảnh nguồn bằng extractor hiện hành khớp bitwise vector đã lưu; không thay crop/thông số.')
hand=read('outputs/C2_hog/full_v1/hand_calculation.json')
table('Bảng 3.5. Trung gian Root-HOG trên cfd_final_00001.png', ['Đại lượng','Giá trị thực tế','Vị trí / diễn giải'],[
 ['Histogram h','2161.574536126979','cell(2,2), bin1'],['Tổng block S','119310.09760327979','block4, origin cell(1,1)'],
 ['Root component','0.134600448598410','sqrt(h/(S+10⁻⁸)); component28 của block4'],
 ['Final component','0.044866816199472','chiều 4×36+28=172 sau L2 toàn vector'],
 ['L2 final',f'{np.linalg.norm(C2[i2]):.15f}','324 chiều, float64'],
 ['C2[0…3]',', '.join(fmt(v) for v in C2[i2,:4]),'Bốn chiều đầu của vector cuối'],
])
p('Nguồn Bảng 3.5 là hand_calculation.json và các mảng full_v1. Tất cả 1438 vector C2 hữu hạn, không âm và L2 nằm trong [0.9999999999999998; 1.0000000000000002]. Phiên bản là C2_ROOT_HOG324_FULL_v1; crop, grayscale, border skip, hard bins, layout và epsilon là các chi tiết triển khai được công khai. C2 đo cấu trúc hướng biên trong crop, không cung cấp chứng nhận cùng danh tính.')
h('3.7. Kết quả trích xuất đặc trưng toàn kho')
table('Bảng 3.6. Kết quả trích xuất được đối chiếu trực tiếp với artifact', ['Bộ','Chiều','Hợp lệ','Thiếu','Dtype lưu','Phương pháp'],[
 ['A','150','1438','0','float64','Geometry + Z-score v2'],['B','144','1437','1','float64','Da/tóc + hai bước Z-score'],
 ['C1','236','1438','0','float64','LBP59 × 4, L1 mỗi vùng'],['C2','324','1438','0','float64','Root-HOG, L2 toàn vector'],
 ['Tổng','854','5751','1','float64','Bốn vector riêng biệt']])
p('Nguồn Bảng 3.6 gồm metadata/feature_rows/extraction_status và các ma trận A/B v2, C1 full_v04, C2 full_v1; đã kiểm tra shape, dtype và tính hữu hạn. Kho gồm 710 ảnh CFD và 728 ảnh HF, tổng 1438 ảnh. 1437 ảnh có đủ bốn vector, tương ứng '+f'{1437/1438*100:.6f}'.replace('.',',')+'%; ảnh duy nhất thiếu B là hf_merged_00209.png. Với 1438×4=5752 trạng thái theo ảnh/bộ, số vector thực có là 5751. Một bộ thiếu không làm xóa các vector hợp lệ khác, và hệ thống không zero-fill.')
p('Tổng 854 là 150+144+236+324 chiều của bốn biểu diễn, không phải mô tả một vector ghép được đo Euclid trực tiếp. Các độ đo khác nhau, đặc biệt Chi-square cho C1, được giữ riêng và chỉ tổng hợp sau hiệu chuẩn median ở Phần 4. Các số liệu phủ dữ liệu đo khả năng tạo vector theo điều kiện triển khai; chúng không phải Precision@5, Recall@5 hoặc độ chính xác nhận diện.')
p('Các số liệu mô tả ban đầu ở Phần 1 được bảo toàn, đồng thời phân biệt với phép đo audit về sau. Tài liệu gốc nêu IPD trung vị 29,45% chiều rộng ảnh; audit DATASET_REPORT_COMPLIANCE đo trung vị 30,66187965% khi dùng tâm trung bình sáu điểm mí mỗi mắt, và 30,74760477% khi dùng mốc mống mắt MP468/473. Đây là phép đo bằng mô hình với định nghĩa tâm mắt khác nhau; thiếu định nghĩa/phép đo gốc nên chưa thể xem chênh lệch là sai số ground truth hoặc chỉnh scale ảnh để ép khớp. Các khẳng định “PNG chất lượng 95”, tuổi 18–60, yaw/pitch dưới 5° và lịch sử alignment/crop của kho vẫn thiếu provenance hoặc nhãn xác minh đầy đủ. Chúng không được tái chứng nhận chỉ từ 1438 ảnh giải mã được hoặc vector hợp lệ; các giới hạn dữ liệu tiếp tục được đánh giá ở mục 4.8.5.')

versions={'python':sys.version,'platform':platform.platform(),'numpy':np.__version__,'opencv_runtime':cv2.__version__,'sqlite3':__import__('sqlite3').sqlite_version,
 'uniface_venv_verified_separate_process':{'python':'3.11.9','numpy':'2.4.6','opencv-python':'5.1.0.95','uniface':'4.3.0','onnxruntime':'1.32.0','Pillow':'13.0.0'}}
for package in ['opencv-python','mediapipe','matplotlib','Pillow']:
    try:versions[package]=md.version(package)
    except md.PackageNotFoundError: pass
missing=[r for r in bm if r['status']!='valid']
evidence=dict(schema_id='REPORT_FEATURE_AUDIT_v1', source_sha256=before, source_unchanged=all(sha(Path(p) if Path(p).is_absolute() else ROOT/p)==v for p,v in before.items()),
 shapes={k:list(v.shape) for k,v in dict(A_raw=A,A=Az,B_raw=B,B_after_moments=Bp,B=Bz,C1=C1,C2=C2).items()},
 counts={'images':1438,'CFD':710,'HF':728,'A':len(Az),'B':len(Bz),'C1':len(C1),'C2':len(C2),'total_valid_vectors':len(Az)+len(Bz)+len(C1)+len(C2),'complete_images':1437},
 missing_B=missing,versions=versions,sample_image_id=identity,sample_rows={'A':ia,'B':ib,'C1':i1,'C2':i2},
 samples={'A':{str(j):{'raw':float(A[ia,j]),'normalized':float(Az[ia,j])} for j in [0,1,2,136,137,142,149]},
 'B':{str(j):{'raw':float(B[ib,j]),'after_moments':float(Bp[ib,j]),'normalized':float(Bz[ib,j])} for j in [0,48,49,60,70,71,72,120,132]},
 'C1':{'eligible':eligible[i1].tolist(),'region_sums':C1[i1].reshape(4,59).sum(axis=1).tolist(),'first_four_bins':C1[i1].reshape(4,59)[:,:4].tolist()},
 'C2':{'hand_calculation':hand,'first_four':C2[i2,:4].tolist(),'norm':float(np.linalg.norm(C2[i2]))}},
 C1_exact_count_reconstruction=True,C2_sample_reextraction_bitwise_equal=True,
 figure_paths=[b['path'] for b in blocks_out if b['type']=='figure'],
 limitations=['A mapping/eye centers/A2 endpoints anatomy remains partly UNVERIFIED','C1 ROI v0.4 project selected, ANATOMY_PROVISIONAL','C2 fixed crop implementation convention, anatomy/occlusion not certified','Missing B hf_merged_00209; no zero-fill','No full relevance/identity ground truth'],
 verification_sources=['docs/audits/v2_evidence/verification_summary.json','outputs/C1_lbp/full_v04/verification.json','outputs/C2_hog/full_v1/verification.json'])
(OUT/'features_blocks.json').write_text(json.dumps(blocks_out,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'features_evidence.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'blocks':len(blocks_out),'source_unchanged':evidence['source_unchanged'],'shapes':evidence['shapes'],'missing_B':[r['image_id'] for r in missing],'figures':evidence['figure_paths']},ensure_ascii=False,indent=2))
