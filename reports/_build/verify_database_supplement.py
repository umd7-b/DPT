"""Fresh read-only calibration and full-ranking checks for final report evidence."""
from pathlib import Path
import csv,json,sys,hashlib
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from database import four_feature as four,store
EP=ROOT/'reports/_build/database_fusion_evidence.json'
e=json.loads(EP.read_text(encoding='utf8'))
path=ROOT/'database/four_feature_v1/data/portrait_four_features_v1.sqlite3'
before=hashlib.sha256(path.read_bytes()).hexdigest()
c=store.connect(path,readonly=True);c.execute('PRAGMA query_only=ON')
calid='FUSION_AB_C1_C2_v1:frozen_AB_v2_pairs'
with (ROOT/'outputs/retrieval/fusion_ab_c1_c2_v1/calibration/representative_pairs.csv').open(encoding='utf8',newline='') as f:pairs=list(csv.DictReader(f))
assert len(pairs)==20000
params=json.loads(c.execute('SELECT params_data FROM Calibrations WHERE calibration_id=?',(calid,)).fetchone()[0])
kindbyversion={v:k for k,v in params['feature_versions'].items()}
distances=0
for r in c.execute('SELECT * FROM CalibrationPairDistances WHERE calibration_id=?',(calid,)):
 assert r['distance']==float(pairs[r['pair_index']]['distance_'+kindbyversion[r['feature_version']]])
 distances+=1
e['fresh_calibration_scalar_rows_exact']=distances
g=four.SqlFourGallery(c)
queries=['cfd_final_00001','cfd_final_00069','hf_merged_00001','hf_merged_00198','hf_merged_00722']
actual={}
for q in queries:
 r=four.query(c,q,top_k=1436,persist=False,gallery=g)
 for mode,rr in r['modes'].items():
  for row in rr:actual[(q,mode,row['rank'])]=row
with (ROOT/'database/four_feature_v1/evidence/full_ranking_comparison.csv').open(encoding='utf-8-sig',newline='') as f:expected=list(csv.DictReader(f))
assert len(actual)==len(expected)==35900
for r in expected:
 a=actual[(r['query'],r['mode'],int(r['rank']))]
 assert a['image_id']==r['image_id'] and a['score']==float(r['file_score']) and a['D']==float(r['file_D'])
 for k in ['a','b','c1','c2']:
  assert a['distance_'+k]==float(r['distance_'+k]) and a['normalized_'+k]==float(r['normalized_'+k])
e['fresh_full_rankings']={'rows':len(actual),'all_fields_exact':True,'queries':queries,'persist':False,'maximum_absolute_error':0.0}
assert before==hashlib.sha256(path.read_bytes()).hexdigest()
e['database_sha256_after_supplement']=before
e['source_files']['reports/_build/verify_database_supplement.py']={'sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'bytes':Path(__file__).stat().st_size}
EP.write_text(json.dumps(e,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'calibration_distances_exact':distances,'fresh_full_ranking_rows_exact':len(actual),'database_unchanged':True}))
