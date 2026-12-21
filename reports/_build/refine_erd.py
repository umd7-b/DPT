"""Legible orthogonal ERDs from read-only SQLite schema inventory."""
from pathlib import Path
import heapq,json,math,textwrap
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
ROOT=Path(__file__).resolve().parents[2]
schema=json.loads((ROOT/'reports/_build/database_fusion_evidence.json').read_text(encoding='utf8'))['schema']
ASSETS=ROOT/'reports/assets'
def lines(t):
 cols=schema[t]['columns'];pk=[r['name'] for r in sorted(cols,key=lambda r:r['pk']) if r['pk']]
 content=['PK '+', '.join(pk)]
 fks={}
 for r in schema[t]['foreign_keys']:fks.setdefault(r['id'],[]).append(r)
 for fk in fks.values():
  fk=sorted(fk,key=lambda r:r['seq']);content.append('FK '+', '.join(r['from'] for r in fk))
 return sum([textwrap.wrap(s,24,break_long_words=False,break_on_hyphens=False) for s in content],[])
def title(t):
 if len(t)<18:return t
 prefix='FourFeature' if t.startswith('FourFeature') else 'EyeMeasurement' if t.startswith('EyeMeasurement') else 'EyeCoordinate' if t.startswith('EyeCoordinate') else 'Calibration' if t.startswith('Calibration') else 'Normalization' if t.startswith('Normalization') else ''
 return prefix+'\n'+t[len(prefix):] if prefix else t
def erd(name,heading,positions,figsize=(9,9)):
 fig,ax=plt.subplots(figsize=figsize);ax.axis('off');boxes={};w=2.9
 for t,(x,y) in positions.items():
  n=len(lines(t));head=.72 if '\n' in title(t) else .48;h=max(1.1,head+.25*n+.18);boxes[t]=(x,y,w,h,head)
 miny=min(y-h/2 for x,y,w,h,_ in boxes.values())-.2
 maxy=max(y+h/2 for x,y,w,h,_ in boxes.values())+.2
 ax.set(xlim=(-.6,10.6),ylim=(miny-.65,maxy));ax.set_title(heading,fontsize=13,pad=15,fontweight='bold')
 step=.1
 def cell(p):return tuple(round(v/step) for v in p)
 def pos(p):return tuple(v*step for v in p)
 def blocked(p):
  x,y=pos(p)
  return any(abs(x-bx)<bw/2+.07 and abs(y-by)<bh/2+.07 for bx,by,bw,bh,_ in boxes.values())
 def ports(t):
  x,y,w,h,_=boxes[t]
  return [(cell((x-w/2-.18,y)),(x-w/2,y)),(cell((x+w/2+.18,y)),(x+w/2,y)),(cell((x,y-h/2-.18)),(x,y-h/2)),(cell((x,y+h/2+.18)),(x,y+h/2))]
 used=set();labelareas=[]
 for child in positions:
  for parent in sorted({r['table'] for r in schema[child]['foreign_keys']} & positions.keys()):
   starts=ports(parent);ends=ports(child);goal={p:e for p,e in ends};startmap={p:e for p,e in starts}
   queue=[];cost={};previous={}
   for p,_ in starts:cost[p]=0;heapq.heappush(queue,(0,p))
   endpoint=None
   while queue:
    g,p=heapq.heappop(queue)
    if g>cost[p]+1e-9:continue
    if p in goal:endpoint=p;break
    for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
     n=(p[0]+dx,p[1]+dy)
     if not(-2<=n[0]<=102 and math.floor((miny-.05)/step)<=n[1]<=math.ceil(maxy/step)):continue
     if blocked(n):continue
     edge=tuple(sorted((p,n)));nc=g+1+(1 if edge in used else 0)
     if nc<cost.get(n,float('inf')):cost[n]=nc;previous[n]=p;heapq.heappush(queue,(nc,n))
   if endpoint is None:raise RuntimeError((parent,child))
   chain=[endpoint]
   while chain[-1] in previous:chain.append(previous[chain[-1]])
   chain.reverse()
   used.update(tuple(sorted((a,b))) for a,b in zip(chain,chain[1:]))
   full=[startmap[chain[0]],*map(pos,chain),goal[endpoint]]
   # Collapse collinear route coordinates.
   reduced=[full[0]]
   for i in range(1,len(full)-1):
    a,b,z=full[i-1:i+2]
    if abs((b[0]-a[0])*(z[1]-b[1])-(b[1]-a[1])*(z[0]-b[0]))>1e-8:reduced.append(b)
   reduced.append(full[-1])
   ax.plot(*zip(*reduced),color='#52687d',linewidth=1.0,zorder=1)
   ax.annotate('',xy=reduced[-1],xytext=reduced[-2],arrowprops=dict(arrowstyle='-|>',color='#52687d',lw=1,mutation_scale=12),zorder=2)
   unique=child in ['FourFeatureCalibrations','FourFeatureVersionLocks','FourFeatureVectorBindings']
   label='1 : 0..1' if unique else '1 : N'
   segments=sorted(zip(reduced,reduced[1:]),key=lambda z:abs(z[0][0]-z[1][0])+abs(z[0][1]-z[1][1]),reverse=True)
   for aa,bb in segments:
    lx=(aa[0]+bb[0])/2;ly=(aa[1]+bb[1])/2
    if all(abs(lx-x)>.7 or abs(ly-y)>.18 for x,y in labelareas):break
   labelareas.append((lx,ly));rotation=90 if abs(aa[0]-bb[0])<.001 else 0
   ax.text(lx,ly,label,fontsize=8,ha='center',va='center',rotation=rotation,bbox=dict(facecolor='white',edgecolor='none',pad=.8),zorder=2)
 for t,(x,y,w,h,head) in boxes.items():
  ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle='round,pad=.015',facecolor='#f2f6fa',edgecolor='#426078',linewidth=1,zorder=3))
  ax.text(x,y+h/2-.12,title(t),ha='center',va='top',fontsize=10.3,fontweight='bold',linespacing=1.05,zorder=4)
  ax.plot([x-w/2+.05,x+w/2-.05],[y+h/2-head]*2,color='#b0c1cf',linewidth=.7,zorder=4)
  ax.text(x-w/2+.08,y+h/2-head-.10,'\n'.join(lines(t)),ha='left',va='top',fontsize=9.4,linespacing=1.26,zorder=4)
 ax.text(5,miny-.12,'PK: khóa chính; FK: khóa ngoại (cùng dòng = khóa ghép).\nMũi tên: bảng cha → bảng con. Chỉ vẽ FK có hai đầu trong lược đồ con.\nCột dữ liệu phụ được rút gọn; tên và quan hệ lấy từ PRAGMA SQLite.',fontsize=8.3,ha='center',va='top')
 fig.savefig(ASSETS/name,dpi=240,bbox_inches='tight',facecolor='white');plt.close(fig)
erd('erd_3_7a.png','LƯỢC ĐỒ ẢNH VÀ TỌA ĐỘ MẮT',{'DatasetVersions':(1.7,8.8),'Persons':(8.3,8.8),'Images':(5,7.3),'EyeCoordinates':(1.7,4.9),'EyeMeasurementBatches':(8.3,4.9),'EyeCoordinateSources':(5,2.65),'EyeMeasurementAttempts':(8.3,.8),'SchemaInfo':(1.7,.8)})
erd('erd_3_7b.png','LƯỢC ĐỒ VECTOR, PHIÊN BẢN VÀ PROVENANCE',{'Images':(1.7,8.5),'FeatureVersions':(8.3,8.5),'FeatureVectors':(5,5.8),'NormalizationStages':(8.3,3.3),'FourFeatureArtifacts':(8.3,.8),'FourFeatureVectorBindings':(1.7,3.3),'FourFeatureVersionLocks':(5,.8),'FourFeatureMigrations':(1.7,.8)})
erd('erd_3_7c.png','LƯỢC ĐỒ HIỆU CHUẨN VÀ TRUY VẤN BỐN BỘ',{'Calibrations':(1.7,9.5),'FeatureVersions':(8.3,9.5),'CalibrationPairs':(1.7,6.8),'CalibrationComponents':(8.3,6.8),'CalibrationPairDistances':(5,4.35),'FourFeatureCalibrations':(1.7,3.7),'FourFeatureRuns':(1.7,.8),'FourFeatureRunComponents':(8.3,1.8),'FourFeatureResults':(5,.8)},(9,10))
erd('erd_3_7d.png','LƯỢC ĐỒ LỊCH SỬ A/B VÀ TẬP ỨNG VIÊN',{'Images':(1.7,8.5),'Calibrations':(5,8.5),'FeatureVersions':(8.3,8.5),'CalibrationCandidates':(1.7,5.8),'CalibrationComponents':(8.3,5.8),'RetrievalRuns':(5,3.4),'RetrievalResults':(1.7,.8),'QueryVectors':(8.3,.8)})
print('Four ERDs refined; no source DB writes.')
