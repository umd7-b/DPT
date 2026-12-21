"""Read-only source audit and report assets; writes only reports/."""
from pathlib import Path
import csv, hashlib, json, math, os, platform, sqlite3, sys, time
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUT = ROOT/'reports/_build'
ASSETS = ROOT/'reports/assets'
OUT.mkdir(parents=True,exist_ok=True); ASSETS.mkdir(parents=True,exist_ok=True)
DB = ROOT/'database/four_feature_v1/data/portrait_four_features_v1.sqlite3'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
evidence={'database_sha256_before':sha(DB),'source_files':{},'read_only':True}
source_files=['database/schema.sql','database/migrations/001_four_features_v1.sql','database/four_feature.py','database/store.py','database/FOUR_FEATURE_INTEGRATION_REPORT.md','docs/audits/FOUR_FEATURE_DATABASE_VERIFICATION.md','docs/FUSION_AB_C1_C2_IMPLEMENTATION_REPORT.md','docs/audits/FUSION_AB_C1_C2_NUMERICAL_VERIFICATION.md','retrieval/fusion_four.py','retrieval/search_fusion.py','database/four_feature_v1/evidence/verification.json','database/four_feature_v1/evidence/vector_roundtrip.csv','database/four_feature_v1/evidence/full_ranking_comparison.csv','database/four_feature_v1/evidence/tests.log','outputs/retrieval/fusion_ab_c1_c2_v1/evidence/verification.json','outputs/retrieval/fusion_ab_c1_c2_v1/evidence/final_tests.log','outputs/retrieval/fusion_ab_c1_c2_v1/calibration/median_params.json','outputs/retrieval/fusion_ab_c1_c2_v1/queries/cfd_final_00001/comparison.png','database/four_feature_v1/queries/cfd_final_00001.json']
for name in source_files:
 p=ROOT/name
 if p.exists():evidence['source_files'][name]={'sha256':sha(p),'bytes':p.stat().st_size}

c=sqlite3.connect(DB.resolve().as_uri()+'?mode=ro',uri=True); c.row_factory=sqlite3.Row
c.execute('PRAGMA foreign_keys=ON');c.execute('PRAGMA query_only=ON')
tables=[r['name'] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
schema={}
for t in tables:
 schema[t]={'columns':[dict(r) for r in c.execute('PRAGMA table_info('+t+')')], 'foreign_keys':[dict(r) for r in c.execute('PRAGMA foreign_key_list('+t+')')], 'count':c.execute('SELECT COUNT(*) FROM '+t).fetchone()[0], 'sql':c.execute('SELECT sql FROM sqlite_master WHERE type=\'table\' AND name=?',(t,)).fetchone()[0]}
evidence['schema']=schema;evidence['table_count']=len(tables)
evidence['integrity_check']=c.execute('PRAGMA integrity_check').fetchone()[0]
evidence['foreign_key_check']=[list(r) for r in c.execute('PRAGMA foreign_key_check')]
coverage=[dict(r) for r in c.execute('SELECT * FROM FourFeatureCoverage ORDER BY feature_name,status')]
evidence['coverage']=coverage
calid='FUSION_AB_C1_C2_v1:frozen_AB_v2_pairs'
params=json.loads(c.execute('SELECT params_data FROM Calibrations WHERE calibration_id=?',(calid,)).fetchone()[0])
evidence['medians']=params['medians'];evidence['epsilon']=1e-8
evidence['calibration_counts']={name:c.execute('SELECT COUNT(*) FROM '+name+' WHERE calibration_id=?',(calid,)).fetchone()[0] for name in ['CalibrationPairs','CalibrationPairDistances','CalibrationComponents','CalibrationCandidates']}
vectors={}
for key in ['cfd_final_00001','cfd_final_00038']:
 vectors[key]={}
 for r in c.execute('SELECT f.feature_name,v.* FROM FeatureVectors v JOIN FeatureVersions f USING(feature_version) WHERE image_id=?',(key,)):
  v=np.frombuffer(r['vector_data'],dtype=r['dtype']).copy();vectors[key][r['feature_name'].lower()]=v
q=vectors['cfd_final_00001'];a=vectors['cfd_final_00038']
raw={k:float(.5*np.sum((q[k]-a[k])**2/(q[k]+a[k]+1e-8))) if k=='c1' else float(np.sqrt(np.sum((q[k]-a[k])**2))) for k in q}
norm={k:raw[k]/(params['medians'][k]+1e-8) for k in raw};D=sum(.25*norm[k] for k in ['a','b','c1','c2'])
sqltop="""SELECT x.rank,x.image_id,x.dA,x.dB,x.dC1,x.dC2,x.normalized_a,x.normalized_b,x.normalized_c1,x.normalized_c2,x.D
FROM FourFeatureRuns r JOIN FourFeatureResults x USING(run_id)
WHERE r.query_image_id='cfd_final_00001' AND x.mode='fusion'
ORDER BY x.rank;"""
top=[dict(r) for r in c.execute(sqltop)]
assert len(top)==5
first=top[0]
assert first['image_id']=='cfd_final_00038' and D==first['D']
assert all(raw[k]==first['d'+{'a':'A','b':'B','c1':'C1','c2':'C2'}[k]] for k in raw)
evidence['query_example']={'query':'cfd_final_00001','candidate':'cfd_final_00038','raw':raw,'normalized':norm,'D':D,'sql_top5':top,'recomputed_exact':True,'query_vector_selected':{k:{str(i):float(q[k][i]) for i in ([0,1,136,149] if k=='a' else [0,47,48,59,60,71,72,143] if k=='b' else [0,1,58,59,118,177,235] if k=='c1' else [0,1,35,36,323])} for k in q},'c1_L1':q['c1'].reshape(4,59).sum(axis=1).tolist(),'c2_L2':float(np.linalg.norm(q['c2']))}

# Compare every SQLite BLOB to its accepted source NPY row, not merely its own hash.
policy=json.loads((ROOT/'retrieval/fusion_four_policy.json').read_text(encoding='utf8'))
paths={k:Path(next(p for p in policy['input_files'] if Path(p).name==('features_'+k.upper()+('_normalized.npy' if k in ['a','b'] else '.npy')))) for k in ['a','b','c1','c2']}
matrices={k:np.load(p,allow_pickle=False,mmap_mode='r') for k,p in paths.items()}
roundtrip=0
for r in c.execute('SELECT f.feature_name,v.* FROM FeatureVectors v JOIN FeatureVersions f USING(feature_version) WHERE v.status=\'valid\''):
 k=r['feature_name'].lower(); source=matrices[k][r['feature_row_index']].tobytes(order='C')
 assert source==r['vector_data'] and hashlib.sha256(source).hexdigest()==r['vector_sha256'];roundtrip+=1
evidence['fresh_roundtrip_vectors_exact']=roundtrip
with (ROOT/'database/four_feature_v1/evidence/full_ranking_comparison.csv').open(encoding='utf8',newline='') as f:
 rows=list(csv.DictReader(f));assert all(r['all_fields_exact']=='True' for r in rows)
evidence['existing_full_ranking_rows_all_exact']=len(rows)
evidence['stored_fourway_runs']=schema['FourFeatureRuns']['count'];evidence['stored_fourway_top5_rows']=schema['FourFeatureResults']['count']

queries={
 'image_by_id':"SELECT image_id,filename,width,height,source FROM Images WHERE image_id='cfd_final_00001';",
 'vector_payload':"SELECT feature_version,status,dimension,dtype,length(vector_data) AS bytes FROM FeatureVectors WHERE image_id='cfd_final_00001' ORDER BY feature_version;",
 'image_vector_join':"SELECT i.filename,f.feature_name,v.dimension,v.status FROM Images i JOIN FeatureVectors v USING(image_id) JOIN FeatureVersions f USING(feature_version) WHERE i.image_id='hf_merged_00209' ORDER BY f.feature_name;",
 'missing':"SELECT image_id,feature_version,missing_reason FROM FeatureVectors WHERE status='missing';",
 'history':"SELECT r.query_image_id,r.status,COUNT(x.rank) AS saved_top5_rows FROM FourFeatureRuns r LEFT JOIN FourFeatureResults x USING(run_id) GROUP BY r.run_id ORDER BY r.query_image_id;",
 'fusion_top5':sqltop}
evidence['sql_examples']={k:{'sql':s,'rows':[dict(r) for r in c.execute(s)]} for k,s in queries.items()}
evidence['backups']=[]
for p in [ROOT/'database/four_feature_v1/backups/portrait_four_features_v1.backup.sqlite3',ROOT/'database/four_feature_v1/restored/portrait_four_features_v1.sqlite3']:
 b=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
 evidence['backups'].append({'path':str(p.relative_to(ROOT)),'sha256':sha(p),'integrity':b.execute('PRAGMA integrity_check').fetchone()[0],'foreign_key_violations':len(b.execute('PRAGMA foreign_key_check').fetchall())});b.close()

# Controlled read-only load and warm-query timings, separate from external extraction.
from database import four_feature as four
from database import store
cn=store.connect(DB,readonly=True);cn.execute('PRAGMA query_only=ON')
load_times=[]
for repeat in range(6):
 t=time.perf_counter();g=four.SqlFourGallery(cn);elapsed=time.perf_counter()-t
 if repeat:load_times.append(elapsed)
for _ in range(2):four.query(cn,'cfd_final_00001',persist=False,gallery=g)
query_times=[]
for _ in range(10):
 t=time.perf_counter();result=four.query(cn,'cfd_final_00001',persist=False,gallery=g);query_times.append(time.perf_counter()-t)
assert result['modes']['fusion'][0]['D']==D
cn.close()
evidence['benchmark']={'python':sys.version.split()[0],'numpy':np.__version__,'sqlite':sqlite3.sqlite_version,'platform':platform.platform(),'processor':os.environ.get('PROCESSOR_IDENTIFIER',platform.processor()),'logical_cpu_count':os.cpu_count(),'load_full_validation_seconds':load_times,'load_median_seconds':float(np.median(load_times)),'warm_query_seconds':query_times,'warm_query_median_seconds':float(np.median(query_times)),'warm_query_min_seconds':min(query_times),'method':'perf_counter; load:1 warmup+5 runs incl. 80k calibration verification and 5751 vector decode; query:2 warmups+10 runs, frozen cached SqlFourGallery; one query returns all 5 modes x Top5; persist=False; read-only SQLite; no extraction; no concurrent benchmark control'}

# Four sub-ERDs generated from live PK/FK definitions. Selected payload columns only.
plt.rcParams['font.family']='DejaVu Sans'
def keylines(t):
 cols=schema[t]['columns'];pk=[r['name'] for r in sorted(cols,key=lambda r:r['pk']) if r['pk']]
 lines=['PK '+', '.join(pk)]
 fks={}
 for r in schema[t]['foreign_keys']:fks.setdefault(r['id'],[]).append(r)
 for fk in fks.values():
  fk=sorted(fk,key=lambda x:x['seq']);lines.append('FK '+', '.join(x['from'] for x in fk))
 selected={'Images':['filename','image_hash','width','height'],'FeatureVectors':['vector_data BLOB','dtype, dimension','status, vector_sha256'],'FeatureVersions':['logical_group, feature_name','schema_hash, stats_hash'],'NormalizationStages':['stats_data BLOB, stats_sha256'],'FourFeatureResults':['dA,dB,dC1,dC2','normalized_*, D, score'],'Calibrations':['pair_count, epsilon','params_data, pairs_csv_data'],'EyeCoordinates':['left_x,left_y,right_x,right_y'],'FourFeatureRuns':['status, top_k, weight_*'],'RetrievalResults':['dA,dB,D_AB,score'],'FourFeatureArtifacts':['artifact_data, artifact_sha256'],'FourFeatureMigrations':['migration_sha256','source_database_sha256'],'FourFeatureVersionLocks':['version_record_sha256'],'SchemaInfo':['report_sha256']}
 lines+=selected.get(t,[])
 # wrap at comma boundaries while retaining exact names
 import textwrap
 return sum([textwrap.wrap(s,34,break_long_words=False,break_on_hyphens=False) for s in lines],[])

def erd(name,title,positions,figsize=(10,9)):
 fig,ax=plt.subplots(figsize=figsize);ax.set(xlim=(0,10),ylim=(0,10));ax.axis('off');ax.set_title(title,fontsize=15,pad=12,fontweight='bold')
 boxes={};width=2.9
 for t,(x,y) in positions.items():
  lines=keylines(t);height=max(1.15,.23*len(lines)+.55)
  boxes[t]=(x,y,width,height)
 # lines behind tables, actual FK group once; arrow parent -> child
 for child in positions:
  parents={r['table'] for r in schema[child]['foreign_keys']}
  for parent in parents & set(positions):
   x1,y1,w1,h1=boxes[parent];x2,y2,w2,h2=boxes[child]
   if abs(y1-y2)>abs(x1-x2):
    start=(x1,y1-np.sign(y1-y2)*h1/2);end=(x2,y2+np.sign(y1-y2)*h2/2)
   else:start=(x1-np.sign(x1-x2)*w1/2,y1);end=(x2+np.sign(x1-x2)*w2/2,y2)
   line=FancyArrowPatch(start,end,arrowstyle='-|>',mutation_scale=13,linewidth=1.3,color='#52687d',connectionstyle='arc3,rad=0.08',zorder=1);ax.add_patch(line)
   unique_fk=(parent=='FeatureVectors' and child=='FourFeatureVectorBindings') or child in ['FourFeatureVersionLocks','FourFeatureCalibrations']
   label='1 : 0..1' if unique_fk else '1 : N'
   xx=(start[0]+end[0])/2;yy=(start[1]+end[1])/2
   ax.text(xx,yy,label,fontsize=8.5,color='#24384a',ha='center',va='center',bbox=dict(facecolor='white',edgecolor='none',pad=1),zorder=2)
 for t,(x,y,w,h) in boxes.items():
  ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle='round,pad=.025',facecolor='#f2f6fa',edgecolor='#426078',linewidth=1.2,zorder=3))
  ax.text(x,y+h/2-.18,t,ha='center',va='top',fontsize=10.4,fontweight='bold',zorder=4)
  ax.plot([x-w/2+.05,x+w/2-.05],[y+h/2-.42]*2,color='#b0c1cf',linewidth=.8,zorder=4)
  ax.text(x-w/2+.10,y+h/2-.51,'\n'.join(keylines(t)),ha='left',va='top',fontsize=9.3,linespacing=1.25,zorder=4)
 ax.text(5,-.12,'PK: khóa chính; FK: khóa ngoại (khóa ghép ghi cùng dòng).\nMũi tên đi từ bảng cha đến bảng con; chỉ vẽ FK trong lược đồ con.\nTên cột chính xác theo PRAGMA; các cột dữ liệu phụ được rút gọn.',fontsize=9,ha='center',va='top')
 fig.savefig(ASSETS/name,dpi=220,bbox_inches='tight',facecolor='white');plt.close(fig)

erd('erd_3_7a.png','LƯỢC ĐỒ ẢNH VÀ TỌA ĐỘ MẮT',{'DatasetVersions':(1.7,8.8),'Persons':(8.3,8.8),'Images':(5,7.3),'EyeCoordinates':(1.7,4.9),'EyeMeasurementBatches':(8.3,4.9),'EyeCoordinateSources':(5,2.65),'EyeMeasurementAttempts':(8.3,1.1),'SchemaInfo':(1.7,1.1)})
erd('erd_3_7b.png','LƯỢC ĐỒ VECTOR, PHIÊN BẢN VÀ PROVENANCE',{'Images':(1.7,8.5),'FeatureVersions':(8.3,8.5),'FeatureVectors':(5,5.8),'NormalizationStages':(8.3,2.8),'FourFeatureArtifacts':(8.3,.95),'FourFeatureVectorBindings':(1.7,2.7),'FourFeatureVersionLocks':(5,1.1),'FourFeatureMigrations':(1.7,.7)},(10,10))
erd('erd_3_7c.png','LƯỢC ĐỒ HIỆU CHUẨN VÀ TRUY VẤN BỐN BỘ',{'Calibrations':(1.7,8.65),'FeatureVersions':(8.3,8.65),'CalibrationPairs':(1.7,5.9),'CalibrationComponents':(8.3,5.9),'CalibrationPairDistances':(5,3.95),'FourFeatureCalibrations':(1.7,2.6),'FourFeatureRuns':(1.7,.65),'FourFeatureRunComponents':(8.3,1.6),'FourFeatureResults':(5,.65)},(10,11))
erd('erd_3_7d.png','LƯỢC ĐỒ LỊCH SỬ A/B VÀ TẬP ỨNG VIÊN',{'Images':(1.7,8.5),'Calibrations':(5,8.5),'FeatureVersions':(8.3,8.5),'CalibrationCandidates':(1.7,5.7),'CalibrationComponents':(8.3,5.7),'RetrievalRuns':(5,3.5),'RetrievalResults':(1.7,1.1),'QueryVectors':(8.3,1.1)},(10,10))

# Query and first candidate use actual unchanged image pixels.
fig,axes=plt.subplots(1,2,figsize=(7,3.8))
for ax,key,label in zip(axes,['cfd_final_00001','cfd_final_00038'],['Ảnh truy vấn','Ứng viên hạng 1 Fusion']):
 p=Path(c.execute('SELECT image_path FROM Images WHERE image_id=?',(key,)).fetchone()[0]);ax.imshow(plt.imread(p));ax.axis('off');ax.set_title(label+'\n'+key+'.png',fontsize=11)
fig.tight_layout();fig.savefig(ASSETS/'query_candidate.png',dpi=220,bbox_inches='tight');plt.close(fig)

H=lambda text,level=2:{'type':'heading','level':level,'text':text}
P=lambda text:{'type':'p','text':text}
T=lambda cap,headers,rows:{'type':'table','caption':cap,'headers':headers,'rows':rows}
F=lambda path,cap,w=6.1:{'type':'figure','path':path,'caption':cap,'width_inches':w}
E=lambda text:{'type':'equation','text':text}
C=lambda text:{'type':'code','text':text}

dbblocks=[H('3.8. Thiết kế cơ sở dữ liệu'),
P('Hệ thống dùng SQLite để quản trị metadata ảnh, phiên bản đặc trưng, vector, tham số chuẩn hóa, hiệu chuẩn khoảng cách và lịch sử tìm kiếm. Ảnh được tham chiếu bằng đường dẫn và SHA-256; các vector được lưu trực tiếp dưới dạng BLOB có khai báo kiểu dữ liệu. Lựa chọn SQLite, tên bảng/cột và cơ chế migration là quy ước triển khai của nhóm; tài liệu nền tảng không bắt buộc một DBMS hoặc một thiết kế SQL cụ thể.'),
P('CSDL hiện hành là database/four_feature_v1/data/portrait_four_features_v1.sqlite3. Lược đồ được kiểm tra trực tiếp bằng sqlite_master, PRAGMA table_info và PRAGMA foreign_key_list. CSDL có '+str(len(tables))+' bảng: 19 bảng kế thừa và 8 bảng mở rộng bốn bộ. Migration bổ sung không ALTER cột cũ, giữ PRAGMA user_version=1 để tương thích luồng A/B; phiên bản mở rộng FOUR_FEATURE_SQLITE_v1 được quản lý riêng trong FourFeatureMigrations.'),
T('Bảng 3.7. Các nhóm bảng và số bản ghi kiểm trực tiếp từ SQLite',['Nhóm','Bảng và số dòng','Vai trò'],[
['Ảnh/người','Images: 1438; Persons: 407; DatasetVersions: 1','Metadata nguồn; person_id chỉ có khi có chứng cứ từ metadata'],
['Tọa độ mắt','EyeCoordinates: 1441; EyeCoordinateSources: 1438; EyeMeasurementAttempts: 1438; EyeMeasurementBatches: 1','Phép đo audit và nguồn đo; không đồng nhất với alignment lịch sử'],
['Đặc trưng','FeatureVersions: 4; FeatureVectors: 5752; NormalizationStages: 3','4 phiên bản; 5751 vector valid + 1 trạng thái missing'],
['Hiệu chuẩn','Calibrations: 2; CalibrationComponents: 6; CalibrationCandidates: 2874; CalibrationPairs: 40000; CalibrationPairDistances: 120000','Đồng thời giữ AB cũ và hiệu chuẩn bốn bộ'],
['Lịch sử AB','RetrievalRuns: 18; QueryVectors: 36; RetrievalResults: 80','Lịch sử kế thừa, tách với truy vấn bốn bộ'],
['Liên kết/khóa bốn bộ','FourFeatureVectorBindings: 5751; FourFeatureVersionLocks: 4; FourFeatureArtifacts: '+str(schema['FourFeatureArtifacts']['count'])+'; FourFeatureMigrations: 1','Khóa version, row index, hash vector và artifact nguồn'],
['Lịch sử bốn bộ','FourFeatureRuns: 6; FourFeatureRunComponents: 24; FourFeatureResults: 125; FourFeatureCalibrations: 1','Mỗi run có bốn tham chiếu thành phần; năm mode Top-5'],
['Thông tin schema','SchemaInfo: 1','Phiên bản và hash tài liệu nền tảng']]),
P('Bảng 3.7 mô tả snapshot được kiểm tra khi biên soạn, không phải số truy vấn tối đa của phần mềm. Ba nhóm thuộc tính A/B/C được ánh xạ thành bốn feature_name A/B/C1/C2; C1 và C2 cùng logical_group=C nhưng có dimension, schema và normalization riêng. Tổng 854 chiều chỉ là tổng kích thước bốn vector, không được ghép lại để tính một khoảng cách Euclid chung.'),
P('Hình 3.7a–d là bốn lược đồ con trích từ schema SQLite thật. PK và FK ghép được giữ nguyên, mũi tên nối bảng cha tới bảng con. Một số bảng neo xuất hiện lại để đọc quan hệ xuyên nhóm; đây là cùng một bảng vật lý. Những cột dữ liệu phụ được lược bớt trong hình để giữ khả năng đọc, không bổ sung bảng giả.'),
F('reports/assets/erd_3_7a.png','Hình 3.7a. ERD thực tế: ảnh, người, phiên bản dataset và phép đo mắt; dựng từ PRAGMA SQLite.'),
F('reports/assets/erd_3_7b.png','Hình 3.7b. ERD thực tế: vector độc lập, phiên bản, chuẩn hóa và liên kết provenance.'),
F('reports/assets/erd_3_7c.png','Hình 3.7c. ERD thực tế: hiệu chuẩn và lịch sử truy vấn bốn bộ; FK tới Images/VersionLocks được thể hiện ở lược đồ liên quan.'),
F('reports/assets/erd_3_7d.png','Hình 3.7d. ERD thực tế: ứng viên hiệu chuẩn và lịch sử A/B kế thừa.'),
P('Quan hệ Images–FeatureVersions là N–N thông qua FeatureVectors, có PK(image_id, feature_version). FK(image_id, a_row_index) trỏ tới Images; FK(feature_version, dtype, dimension) trỏ tới FeatureVersions. Vì vậy không thể chỉ đổi metadata dimension mà giữ payload cũ. UNIQUE(feature_version, feature_row_index) ngăn hai ảnh dùng chung một hàng vector trong cùng bộ. FourFeatureVectorBindings dùng cùng PK và FK tới FeatureVectors, là liên kết 0..1–1 để đối chiếu độc lập hash vector, hash ảnh và vị trí hàng nguồn.'),
P('Calibrations–FeatureVersions là N–N qua CalibrationComponents(calibration_id, feature_version), mỗi liên kết mang một median. CalibrationPairDistances tham chiếu đồng thời một cặp đã lấy mẫu và một thành phần hiệu chuẩn. FourFeatureRunComponents liên kết run với bốn version/weight/median đã dùng; FourFeatureResults có PK(run_id, mode, rank) và UNIQUE(run_id, mode, image_id). Trigger FourFeatureResult_contract từ chối self-match, ứng viên ngoài giao hiệu chuẩn, rank vượt top_k, run không khả dụng hoặc run chưa có đủ bốn tham chiếu thành phần.'),
P('Vector valid được tuần tự hóa bằng IEEE 754 float64 little-endian (<f8), thứ tự C, không đổi sang float32. BLOB có 8×dimension byte: A 1200, B 1152, C1 1888 và C2 2592 byte. vector_sha256 bảo vệ payload; schema_hash, stats_hash, feature_version và provenance_json mô tả công thức/chuẩn hóa/nguồn. Trạng thái B thiếu của hf_merged_00209 có vector_data=NULL, feature_row_index=NULL và lý do hair:missing_empty(0<100); không thay bằng vector 0.'),
P('NormalizationStages giữ nguyên ba artifact thống kê A/B. C1/C2 chuẩn hóa nội bộ theo từng vector nên không tạo thống kê fitted giả. Các bảng FourFeatureArtifacts và VersionLocks khóa byte artifact cùng định nghĩa phiên bản. Hai calibration AB và bốn bộ cùng tồn tại: tổng 40000 cặp và 120000 khoảng cách thành phần; riêng bốn bộ là 20000 cặp/80000 khoảng cách.'),
H('3.9. Quy trình nhập và quản trị dữ liệu'),
P('Luồng nhập bắt đầu bằng đọc metadata, đối chiếu image_id và hash ảnh, kiểm dimension/dtype/tính hữu hạn của vector, gắn đúng feature_version và kiểm hash artifact. Chương trình sử dụng SQLite backup API để tạo CSDL đích mới từ bản A/B đã có, thực hiện migration và INSERT trong transaction, từ chối ghi đè đích tồn tại. Các bộ được JOIN theo image_id; row index chỉ định vị trong đúng bộ và đúng version, không dựa vào ROWID hoặc thứ tự SELECT.'),
P('Sau INSERT, chương trình SELECT BLOB, kiểm chiều dài, SHA-256 và giải mã bằng numpy.frombuffer với dtype đã lưu, rồi đối chiếu bytes với vector nguồn. Khi truy vấn, SqlFourGallery đọc vector, thống kê và calibration từ SQLite, kiểm binding/version/nguồn và tái sử dụng các hàm số học đã nghiệm thu. Lịch sử bốn bộ được ghi atomically vào Runs, RunComponents và Results; truy vấn không lưu sử dụng persist=False hoặc tùy chọn --no-save.'),
P('Các câu SQL dưới đây đã chạy thành công trên kết nối read-only của CSDL hiện hành. Chúng lần lượt lấy ảnh, mô tả payload vector, JOIN trạng thái của ảnh thiếu, liệt kê dữ liệu thiếu và đọc lịch sử. SQL dùng đúng tên bảng/cột trong schema; kết quả đầy đủ được lưu trong bằng chứng biên soạn.'),
 C(queries['image_by_id']),P('Kết quả: cfd_final_00001, cfd_final_00001.png, 256×256, nguồn cfd.'),
 C(queries['vector_payload']),P('Kết quả: bốn hàng valid có dimension 150/144/236/324, dtype <f8; payload tương ứng 1200/1152/1888/2592 byte.'),
 C(queries['image_vector_join']),P('Kết quả: hf_merged_00209 có A150, C1_236, C2_324 valid; B144 missing.'),
 C(queries['missing']),P('Kết quả duy nhất: hf_merged_00209, B144_report_v2.0.0, hair:missing_empty(0<100).'),
 C(queries['history']),P('Kết quả: sáu runs; năm query đủ đặc trưng mỗi run có 25 dòng (năm chế độ × Top-5), query HF00209 không có kết quả xếp hạng. Không đồng nhất 125 dòng lưu với 35900 dòng đối chiếu thứ hạng đầy đủ.'),
P('Sao lưu sử dụng SQLite backup API vào một tệp đích mới, sau đó mở read-only để kiểm integrity_check, foreign_key_check, số dòng và toàn bộ kết quả truy vấn. Khôi phục không chỉ cần tệp mở được: phải bảo toàn payload, calibration và full ranking. Bản backup và restored nghiệm thu có cùng SHA-256 0d40f0fc248813e52590620d52bfe0a68efe8df5a2088c12714f38dae8050949.'),
H('3.10. Kiểm thử cơ sở dữ liệu'),
T('Bảng 3.8. Bằng chứng kiểm chứng cơ sở dữ liệu',['Phép kiểm','Quy mô/kết quả','Ý nghĩa'],[
['Round-trip IEEE','5751/5751 BLOB exact so với NPY nguồn','Không mất thông tin khi ghi/đọc float64'],
['Trạng thái vector','5752 hàng; 5751 valid + 1 missing','Bảo toàn thiếu dữ liệu, không zero-fill'],
['Calibration bốn bộ','20000 cặp; 80000 distance exact','Không nhầm calibration hoặc gán sai feature/version'],
['Full-ranking parity','35900 dòng = 5×1436×5; exact, maxabs=0 theo evidence nghiệm thu','Bảo toàn thứ tự ID và mọi trường số sau chuyển sang SQLite'],
['Lịch sử Top-5','6 runs; 24 component refs; 125 result rows','Lưu đúng kết quả và cả trạng thái không khả dụng'],
['Ràng buộc','FK/UNIQUE/CHECK/trigger và tamper tests PASS','Phát hiện ID/index/version/hash/payload không hợp lệ'],
['Backup/restore','Integrity ok; FK 0 lỗi; dump/full ranking exact','Khôi phục đầy đủ dữ liệu và hành vi truy vấn']]),
P('Bảng 3.8 kết hợp bằng chứng nghiệm thu với kiểm tra trực tiếp trong lần biên soạn: 5751 payload được so lại bytes với từng hàng NPY nguồn, integrity_check trả ok, foreign_key_check không có vi phạm và các số dòng khớp. Tệp full_ranking_comparison.csv hiện có đủ 35900 dòng all_fields_exact=True. Kiểm chứng thứ hạng này so adapter SQLite với luồng file trên cùng hàm số học; tính đúng số học độc lập được kiểm riêng bằng oracle scalar math.fsum của Fusion, tránh coi hai đường đọc dùng chung công thức là hai oracle độc lập.'),
P('Bộ nghiệm thu SQLite đã chạy 176 test PASS, gồm 140 regression A/B/C1/C2/Fusion, 19 test CSDL kế thừa và 17 test SQLite bốn bộ. Đây là một lần chạy gồm các nhóm có giao với báo cáo trước; không cộng 176 với 140 để quảng cáo số test độc lập. Các test hỏng payload/FK/UNIQUE và backup dùng bản sao RAM/tệp tạm, không sửa artifact đã nghiệm thu. Nguồn: database/four_feature_v1/evidence/tests.log; vector_roundtrip.csv; full_ranking_comparison.csv; verification.json; docs/audits/FOUR_FEATURE_DATABASE_VERIFICATION.md.')]

fusionblocks=[H('4.3. Tính toán độ tương đồng'),
P('Mỗi ảnh có bốn vector độc lập. A150 và B144 dùng vector sau chuẩn hóa v2; C1 là bốn histogram L1 gồm 59 bins/vùng; C2 là Root-HOG324 đã L2 toàn vector. Các khoảng cách được tính riêng theo công thức dưới đây, với εC1=10⁻⁸. Độ đo A/B/C2 là Euclid; C1 là Chi-square có hệ số 0,5.'),
E('dA(q,i) = √[Σj=1..150 (Aq,j − Ai,j)²];   dB(q,i) = √[Σj=1..144 (Bq,j − Bi,j)²]'),
E('dC1(q,i) = 0,5 Σj=1..236 [(C1q,j − C1i,j)² / (C1q,j + C1i,j + εC1)]'),
E('dC2(q,i) = √[Σj=1..324 (C2q,j − C2i,j)²]'),
P('Để đưa các khoảng cách về thang so sánh, nhóm giữ nguyên 20000 cặp đại diện đã đóng băng từ gallery giao 1437 ảnh. Mỗi median mk được tính trên các khoảng cách của đúng bộ k, không dùng khoảng cách của query để fit lại. Hai median A/B kế thừa AB v2; median C1/C2 tính trên đúng các cặp đó. Bảng 4.2 ghi các giá trị đang lưu trong SQLite và artifact hiệu chuẩn.'),
T('Bảng 4.2. Median hiệu chuẩn bốn độ đo',['Bộ','Khoảng cách','Median mk'],[[k.upper(),'Chi-square ×0,5' if k=='c1' else 'Euclid',format(params['medians'][k],'.17g')] for k in ['a','b','c1','c2']]),
E('d̃k(q,i) = dk(q,i) / (mk + ε),   ε = 10⁻⁸'),
E('D(q,i) = wA d̃A + wB d̃B + wC1 d̃C1 + wC2 d̃C2'),
P('Cấu hình thực nghiệm mặc định dùng (wA,wB,wC1,wC2)=(0,25;0,25;0,25;0,25). Bốn giá trị này là EXPERIMENTAL_EQUAL_WEIGHTS do nhóm lựa chọn; PDF không chỉ định chính xác chúng và không có bước tối ưu theo Top-5. Trọng số phải hữu hạn, không âm, tổng bằng 1 trong tolerance tuyệt đối 10⁻¹²; hệ thống không tự chia lại trọng số. Khoảng cách D càng nhỏ nghĩa là càng gần theo bốn đặc trưng đã thiết kế.'),
P('Các mode A-only/B-only/C1-only/C2-only xếp theo khoảng cách thô tương ứng; Fusion xếp theo D. Cả năm mode dùng cùng giao gallery đủ bốn vector để so sánh cùng tập ứng viên. Query gallery đủ đặc trưng có 1436 ứng viên sau khi loại chính image_id; ties được xử lý theo image_id. HF00209 thiếu B nên full fusion không khả dụng, không zero-fill hoặc chuyển trọng số sang ba bộ. Nguồn cài đặt: retrieval/fusion_four.py; retrieval/search_fusion.py; database/four_feature.py.'),
H('4.4. Ví dụ tính toán trung gian — đáp ứng yêu cầu 4b'),
P('Ví dụ chọn query cfd_final_00001.png và ứng viên đứng đầu Fusion cfd_final_00038.png. Hình 4.3 là ảnh thật từ đường dẫn metadata SQLite, không phải ảnh minh họa sinh ra. Tất cả giá trị dưới đây được SELECT từ SQLite hoặc tính lại read-only từ BLOB; kết quả thô, normalized và D khớp chính xác hàng đã lưu.'),
F('reports/assets/query_candidate.png','Hình 4.3. Kết quả thực nghiệm: query CFD00001 và ứng viên CFD00038 đứng hạng 1 Fusion.',5.7),
T('Bảng 4.3. Một số chiều của vector query cfd_final_00001 (chỉ số từ 0)',['Bộ','Chỉ số chiều','Giá trị lưu trong SQLite'],[[k.upper(),str(i),format(q[k][i],'.10f')] for k,indices in {'a':[0,1,136,149],'b':[0,48,60,72],'c1':[0,58,59,118],'c2':[0,35,36,323]}.items() for i in indices]),
P('Bảng 4.3 chỉ chọn một số chiều để đọc. Toàn bộ vector truy xuất bằng PK(image_id,feature_version), giải mã vector_data với dtype <f8 và dimension đã lưu. Trong B144, vùng da chiếm [0,71], vùng tóc [72,143]; mỗi vùng gồm HSV [0,47], Lab [48,59], Hue vòng [60,71] tính theo offset vùng. Các giá trị trong bảng là đầu ra chuẩn hóa B v2, không được diễn giải như xác suất HSV thô.'),
P('C1 gồm các đoạn [0,58], [59,117], [118,176], [177,235] theo thứ tự ROI đã khóa; tổng mỗi đoạn của query bằng 1,000000000000. C2 tổ chức chín block ×36 chiều, ví dụ block đầu [0,35] và block kế [36,71]; norm L2 toàn vector bằng '+format(np.linalg.norm(q['c2']),'.12f')+'. Histogram/cell và vector trung gian thực tế được minh họa ở Phần 3; các giá trị ở đây lấy từ cùng image_id để nối mạch trích xuất–lưu trữ–truy vấn.'),
P('Thay số ứng viên CFD00038 vào từng độ đo và chia cho median, thu được Bảng 4.4. Các phép tính nội bộ dùng float64 đầy đủ; bảng làm tròn 12 chữ số sau dấu thập phân.'),
T('Bảng 4.4. Khoảng cách CFD00001 → CFD00038 trước/sau median normalization',['Bộ','dk thô','mk + 10⁻⁸','d̃k','0,25 × d̃k'],[[k.upper(),f'{raw[k]:.12f}',f'{params["medians"][k]+1e-8:.12f}',f'{norm[k]:.12f}',f'{.25*norm[k]:.12f}'] for k in ['a','b','c1','c2']]),
*[E('d̃'+{'a':'A','b':'B','c1':'C1','c2':'C2'}[k]+' = '+format(raw[k],'.15g')+' / ('+format(params['medians'][k],'.17g')+' + 10⁻⁸) = '+format(norm[k],'.12f')) for k in ['a','b','c1','c2']],
E('D = 0,25 × ('+' + '.join(format(norm[k],'.12f') for k in ['a','b','c1','c2'])+')'),
E('D = '+' + '.join(format(.25*norm[k],'.12f') for k in ['a','b','c1','c2'])+' = '+format(D,'.12f')),
P('Sai khác ở chữ số cuối khi tự cộng các ô đã làm tròn là sai số trình bày; D trong SQLite và D tái tính từ bốn BLOB đầy đủ bằng nhau chính xác ở float64. Không thay đổi epsilon, median hoặc trọng số để khớp kết quả.'),
T('Bảng 4.5. Fusion Top-5 của cfd_final_00001 từ SQLite',['Rank','Image ID','dA','dB','dC1','dC2','D'],[[str(r['rank']),r['image_id'],f'{r["dA"]:.9f}',f'{r["dB"]:.9f}',f'{r["dC1"]:.9f}',f'{r["dC2"]:.9f}',f'{r["D"]:.9f}'] for r in top]),
P('Top-5 trong Bảng 4.5 tăng dần theo D, loại query khỏi kết quả. Câu SQL dùng để lấy chính bảng này là:'),C(sqltop),
H('4.5. Minh họa năm phương pháp truy vấn'),
P('Hình 4.4 sử dụng comparison.png có sẵn của dự án: năm hàng tương ứng A, B, C1, C2 và Fusion; mỗi hàng gồm query cùng năm ảnh trả về. Đây là output thực nghiệm đã được kiểm tra các tile ảnh/nhãn và đối chiếu với CSV/JSON, không dựng lại thứ hạng để tạo cảm giác tốt hơn.'),
F('outputs/retrieval/fusion_ab_c1_c2_v1/queries/cfd_final_00001/comparison.png','Hình 4.4. Kết quả thực nghiệm năm chế độ Top-5 của CFD00001; nguồn comparison.png đã nghiệm thu.'),
P('Với cùng query, A xếp hf_merged_00136 đầu tiên theo hình học, B xếp cfd_final_00439 theo màu, C1 xếp cfd_final_00429 theo cấu trúc texture và C2 xếp cfd_final_00724 theo hướng biên. Fusion xếp CFD00038 vì ứng viên này cân bằng hơn trên tổng bốn khoảng cách đã chuẩn hóa, dù không đứng hạng 1 ở từng mode đơn. Do đó các ảnh đầu danh sách khác nhau phản ánh đặc trưng và thang đo khác nhau.'),
P('Ở ví dụ này B Top-5 và Fusion Top-5 có hai image_id chung (CFD00038 và CFD00029); các mode A/C1/C2 không có image_id chung với Fusion Top-5. Đây là mô tả khác biệt tập kết quả, không phải phép đo chất lượng retrieval. Khi chưa có relevance labels, không thể suy ra Fusion chính xác hơn các mode đơn hoặc khẳng định các ảnh trả về cùng danh tính. Nguồn số liệu: database/four_feature_v1/queries/cfd_final_00001.json và SQLite; nguồn hình: outputs/retrieval/fusion_ab_c1_c2_v1/queries/cfd_final_00001/comparison.png.')]

(OUT/'database_blocks.json').write_text(json.dumps(dbblocks,ensure_ascii=False,indent=2),encoding='utf8')
(OUT/'fusion_blocks.json').write_text(json.dumps(fusionblocks,ensure_ascii=False,indent=2),encoding='utf8')
evidence['database_sha256_after']=sha(DB);assert evidence['database_sha256_after']==evidence['database_sha256_before']
evidence['generated_figures']=[str(p.relative_to(ROOT)) for p in [*ASSETS.glob('erd_3_7*.png'),ASSETS/'query_candidate.png']]
(OUT/'database_fusion_evidence.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'tables':len(tables),'roundtrip':roundtrip,'raw':raw,'normalized':norm,'D':D,'top5':top,'benchmark':evidence['benchmark'],'assets':evidence['generated_figures']},ensure_ascii=False,indent=2))
