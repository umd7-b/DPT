from pathlib import Path
import sys, json, textwrap
ROOT=Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT/'reports/_build/vendor'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib import font_manager

OUT=ROOT/'reports/database_figures';OUT.mkdir(exist_ok=True)
font_path=Path('C:/Windows/Fonts/times.ttf')
font_manager.fontManager.addfont(str(font_path))
plt.rcParams.update({'font.family':'Times New Roman','font.size':11,'svg.fonttype':'none'})
NAVY='#163a53';BLUE='#eaf2f7';GRAY='#536574';TEAL='#e8f3ed'
def canvas(w=6.2,h=7.2):
    fig,ax=plt.subplots(figsize=(w,h));fig.subplots_adjust(left=.015,right=.985,top=.99,bottom=.015)
    ax.set(xlim=(0,w),ylim=(0,h));ax.axis('off');return fig,ax
def box(ax,x,y,w,h,title,body='',size=9.5):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.025,rounding_size=0.05',facecolor='white',edgecolor=NAVY,linewidth=1.05,zorder=3))
    if body:
        ax.add_patch(FancyBboxPatch((x,y+h-.38),w,.38,boxstyle='round,pad=0.015,rounding_size=0.035',facecolor=BLUE,edgecolor='none',zorder=4))
        ax.text(x+w/2,y+h-.19,title,ha='center',va='center',fontsize=size,fontweight='bold',color=NAVY,zorder=5)
        ax.text(x+.10,y+h-.48,body,ha='left',va='top',fontsize=size-.5,linespacing=1.25,zorder=5)
    else:ax.text(x+w/2,y+h/2,title,ha='center',va='center',fontsize=size+1,color=NAVY,zorder=5)
def arrow(ax,points,label='',pos=None):
    for a,b in zip(points[:-2],points[1:-1]):ax.plot([a[0],b[0]],[a[1],b[1]],color=GRAY,lw=1.05,zorder=1)
    ax.add_patch(FancyArrowPatch(points[-2],points[-1],arrowstyle='-|>',mutation_scale=10,color=GRAY,lw=1.05,zorder=1))
    if label:
        p=pos or ((points[-2][0]+points[-1][0])/2,(points[-2][1]+points[-1][1])/2)
        ax.text(*p,label,ha='center',va='center',fontsize=8.5,color=GRAY,bbox=dict(facecolor='white',edgecolor='none',pad=1.5),zorder=6)
def save(fig,name):
    fig.savefig(OUT/(name+'.png'),dpi=360,facecolor='white')
    fig.savefig(OUT/(name+'.svg'),facecolor='white');plt.close(fig)

# Architecture: arrows indicate reads/data transfer, not FK constraints.
fig,ax=canvas(h=6.25)
box(ax,.45,5.12,5.3,.8,'Người dùng / Web App','Gallery hoặc ảnh query tải lên tạm thời',11)
box(ax,.45,3.85,5.3,.8,'Backend Python','app/server.py • database/four_feature.py',11)
box(ax,.10,1.83,2.8,1.32,'SQLite: 27 bảng','Metadata • vector BLOB\nVersion • normalization\nCalibration • lịch sử đã lưu',10.5)
box(ax,3.30,1.83,2.8,1.32,'Kho file trên ổ đĩa','PNG gallery ngoài DB\nẢnh query tạm trong uploads\nModel / artifact cho extractor',10.5)
box(ax,.45,.23,5.3,.82,'Retrieval Engine: Python / NumPy','Khoảng cách → chuẩn hóa median → fusion → Top-5',11)
arrow(ax,[(3.1,5.12),(3.1,4.65)],'request / response',(4.3,4.89))
arrow(ax,[(1.5,3.85),(1.5,3.15)],'SELECT',(1.88,3.5))
arrow(ax,[(4.7,3.85),(4.7,3.15)],'đọc file',(5.12,3.5))
arrow(ax,[(1.5,1.83),(1.5,1.05)],'vector + tham số',(2.2,1.43))
arrow(ax,[(4.7,1.83),(4.7,1.05)],'query mới → vector',(4.95,1.43))
save(fig,'01_architecture')

# ERD overview: each arrow is a real FK path; intermediate nodes retained.
fig,ax=canvas(h=7.25)
nodes={
'DatasetVersions':(.10,6.20,2.78,.75,'PK dataset_version'),
'Persons':(3.32,6.20,2.78,.75,'PK person_id'),
'Images':(.10,4.60,2.78,1.0,'PK image_id\nFK dataset_version, person_id'),
'EyeCoordinates':(3.32,4.60,2.78,1.0,'PK image_id + method +\nmodel_version + coordinate_role'),
'FeatureVersions':(.10,2.78,2.78,.95,'PK feature_version\ndimension, dtype'),
'FeatureVectors':(3.32,2.78,2.78,.95,'PK/FK image_id +\nfeature_version'),
'FourFeatureRuns':(.10,.72,2.78,1.06,'PK run_id\nFK query_image_id\nFK calibration_id'),
'FourFeatureResults':(3.32,.72,2.78,1.06,'PK run_id + mode + rank\nFK run_id, image_id')}
for n,(x,y,w,h,b) in nodes.items():box(ax,x,y,w,h,n,b,9.5)
arrow(ax,[(1.45,6.2),(1.45,5.6)],'1 → 0..N')
arrow(ax,[(4.7,6.2),(4.7,5.93),(2.8,5.93),(2.8,5.6)],'0..1 người / ảnh',(3.05,6.03))
arrow(ax,[(2.88,5.08),(3.32,5.08)],'1:N',(3.1,5.38))
arrow(ax,[(.22,4.6),(.22,4.02),(4.7,4.02),(4.7,3.73)],'Images 1 → vectors N',(2.7,4.02))
arrow(ax,[(2.88,3.25),(3.32,3.25)],'1:N',(3.1,3.53))
arrow(ax,[(.1,4.8),(.035,4.8),(.035,1.22),(.1,1.22)])
arrow(ax,[(2.88,1.26),(3.32,1.26)],'1:N',(3.1,1.55))
arrow(ax,[(2.88,5.40),(3.1,5.40),(3.1,4.40),(6.17,4.40),(6.17,1.25),(6.1,1.25)],'Images → Results',(5.22,2.2))
ax.text(3.1,.27,'Mũi tên từ bảng cha đến bảng con. PK: khóa chính; FK: khóa ngoại.\nCác FK ghép và nhánh calibration được làm rõ ở Hình 3.3–3.4.',ha='center',fontsize=9,color=GRAY)
save(fig,'02_erd_overview')

# Vector detail: exact composite constraints are written, not inferred joins.
fig,ax=canvas(h=7.5)
box(ax,.10,6.12,2.78,1.06,'Images','PK image_id\nUQ (image_id, a_row_index)',9.5)
box(ax,3.32,6.12,2.78,1.06,'FeatureVersions','PK feature_version\nUQ (feature_version,\n      dtype, dimension)',9.5)
box(ax,.10,3.36,6.0,1.87,'FeatureVectors','PK (image_id, feature_version)\nFK (image_id, a_row_index) → Images\nFK (feature_version, dtype, dimension) → FeatureVersions\nvector_data BLOB; status; missing_reason; vector_sha256\nUQ (feature_version, feature_row_index)',10.2)
arrow(ax,[(1.48,6.12),(1.48,5.23)],'1 → 0..N')
arrow(ax,[(4.7,6.12),(4.7,5.23)],'1 → 0..N')
box(ax,.1,1.05,2.78,1.35,'FourFeatureVectorBindings','PK/FK (image_id,\n             feature_version)\nsource_row_index\nsource_vector_sha256',9.5)
box(ax,3.32,1.05,2.78,1.35,'NormalizationStages','PK (feature_version,\n      stage_index)\nFK feature_version\nstats_data BLOB',9.5)
arrow(ax,[(1.48,3.36),(1.48,2.4)],'1 → 0..1')
arrow(ax,[(6.1,6.6),(6.18,6.6),(6.18,1.7),(6.1,1.7)],'1 → 0..N',(5.4,2.83))
ax.text(3.1,.45,'UQ: UNIQUE. Mỗi vector thuộc đúng một ảnh và một phiên bản.\nFeatureVersions còn liên kết 1–0..1 với VersionLocks, 1–N với Artifacts.\nTên đầy đủ: FourFeatureVersionLocks; FourFeatureArtifacts.',ha='center',fontsize=9.2,color=GRAY)
save(fig,'03_erd_vectors')

fig,ax=canvas(h=8.15)
box(ax,.1,6.92,2.78,.88,'Calibrations','PK calibration_id; epsilon',9.8)
box(ax,3.32,6.92,2.78,.88,'CalibrationComponents','PK (calibration_id,\n      feature_version); median',9.4)
box(ax,.1,4.87,2.78,1.0,'FourFeatureCalibrations','PK/FK calibration_id\nepsilon_c1; policy_sha256',9.4)
box(ax,3.32,4.87,2.78,1.0,'FeatureVersions','PK feature_version\ndimension; dtype',9.7)
box(ax,.1,2.65,2.78,1.2,'FourFeatureRuns','PK run_id\nFK calibration_id\nFK query_image_id → Images\nweights; top_k; status',9.4)
box(ax,3.32,2.65,2.78,1.2,'FourFeatureRunComponents','PK (run_id, kind)\nFK (run_id, calibration_id)\nFK (calibration_id,\n      feature_version)',9.0)
box(ax,.1,.55,2.78,1.0,'FourFeatureResults','PK (run_id, mode, rank)\nFK run_id; image_id → Images',9.4)
box(ax,3.32,.55,2.78,1.0,'FourFeatureVersionLocks','PK kind; UQ feature_version\nFK feature_version',9.4)
arrow(ax,[(2.88,7.36),(3.32,7.36)],'1:N',(3.10,7.65))
arrow(ax,[(1.48,6.92),(1.48,5.87)],'1 → 0..1')
arrow(ax,[(4.7,5.87),(4.7,6.92)],'1 → 0..N')
arrow(ax,[(1.48,4.87),(1.48,3.85)],'1 → 0..N')
arrow(ax,[(2.88,3.25),(3.32,3.25)],'1:N',(3.1,3.59))
arrow(ax,[(1.48,2.65),(1.48,1.55)],'1 → 0..N')
arrow(ax,[(4.7,1.55),(4.7,2.65)],'FK (kind, feature_version)',(4.7,2.1))
arrow(ax,[(6.1,7.36),(6.18,7.36),(6.18,3.35),(6.1,3.35)])
arrow(ax,[(6.1,5.3),(6.14,5.3),(6.14,1.0),(6.1,1.0)])
ax.text(3.1,.12,'N là số dòng được schema cho phép; ứng dụng tạo 4 component cho mỗi run.\nHai đường bên phải: Components → RunComponents; Versions → VersionLocks.',ha='center',fontsize=9,color=GRAY)
save(fig,'04_erd_queries')

fig,ax=canvas(h=7.5)
steps=[('Nguồn đã nghiệm thu','Metadata + vector A/B có sẵn; artifact C1/C2'),
('Validation','ID, row index, shape, dtype, finite, SHA-256'),
('Backup API → database đích mới','Từ chối file đích đã tồn tại; giữ nguyên DB nguồn'),
('BEGIN IMMEDIATE + migration additive','Thêm 8 bảng; giữ các bảng và dòng nguồn'),
('Version binding + serialization','Gắn phiên bản; C-order bytes; hash payload'),
('INSERT metadata, vector và calibration','C1/C2 mới; bindings bốn bộ; calibration bốn bộ'),
('FK check → COMMIT → SELECT kiểm chứng','Lỗi trong transaction → ROLLBACK')]
for i,(title,body) in enumerate(steps):
    y=6.57-i*1.04;box(ax,.25,y,5.7,.78,title,body,10.0)
    if i<6:arrow(ax,[(3.1,y),(3.1,y-.26)])
save(fig,'05_import_flow')

fig,ax=canvas(h=7.6)
steps=[('User / Web App','Chọn ảnh gallery hoặc xác nhận crop ảnh ngoài'),
('Backend Python','Gallery: lấy vector query; ảnh ngoài: extractor thật'),
('SQLite SELECT / cache đã kiểm chứng','Vector gallery + feature versions + calibration'),
('Retrieval Engine / NumPy','Euclid A/B/C2; Chi-square C1; loại self theo nhánh'),
('Median normalization + weighted fusion','d_k / (median_k + epsilon); D = tổng có trọng số'),
('Sắp xếp và lấy Top-5','Fusion: D tăng dần; hòa điểm: image_id tăng dần'),
('Trả kết quả và metadata cho Web','Web persist=False; CLI có thể lưu run khi được bật')]
for i,(title,body) in enumerate(steps):
    y=6.67-i*1.04;box(ax,.25,y,5.7,.78,title,body,10.0)
    if i<6:arrow(ax,[(3.1,y),(3.1,y-.26)])
save(fig,'06_search_flow')

fig,ax=plt.subplots(figsize=(6.2,3.0));fig.subplots_adjust(left=.12,right=.97,bottom=.20,top=.88)
names=['A (150)','B (144)','C1 (236)','C2 (324)'];values=[1438,1437,1438,1438]
bars=ax.bar(names,values,color=['#315775','#598674','#315775','#315775'],width=.56)
ax.set_ylim(0,1580);ax.set_ylabel('Số vector hợp lệ');ax.spines[['top','right']].set_visible(False)
for b,v in zip(bars,values):ax.text(b.get_x()+b.get_width()/2,v+25,f'{v:,}'.replace(',','.'),ha='center',fontsize=12)
ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
save(fig,'07_vector_coverage')
print('7 PNG (360 dpi) and 7 SVG figures created')
