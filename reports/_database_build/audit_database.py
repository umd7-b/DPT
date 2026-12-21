"""Read-only evidence collection for the standalone database chapter."""
from pathlib import Path
from contextlib import closing
from collections import Counter
import sys, json, hashlib, csv, sqlite3, re

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.append(str(ROOT/'reports/_build/vendor'))
import numpy as np
from database import store as db, four_feature as four
from retrieval import fusion_four as fusion, search_fusion as files

OUT = ROOT/'reports/_database_build'
OUT.mkdir(exist_ok=True)
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(name, value): (OUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf8')
def quote(name): return '"'+name.replace('"','""')+'"'
def conn(p):
    c = db.connect(p, readonly=True)
    c.execute('PRAGMA query_only=ON')
    return c
def dictionary(c):
    objects = [dict(r) for r in c.execute("SELECT type,name,tbl_name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name")]
    tables = {}
    for r in objects:
        if r['type'] != 'table': continue
        n=r['name']
        indexes=[]
        for ix in c.execute('PRAGMA index_list('+quote(n)+')'):
            ix=dict(ix); ix['columns']=[dict(v) for v in c.execute('PRAGMA index_info('+quote(ix['name'])+')')];indexes.append(ix)
        tables[n]=dict(columns=[dict(x) for x in c.execute('PRAGMA table_info('+quote(n)+')')],
            foreign_keys=[dict(x) for x in c.execute('PRAGMA foreign_key_list('+quote(n)+')')],
            indexes=indexes, count=c.execute('SELECT count(*) FROM '+quote(n)).fetchone()[0], ddl=r['sql'])
    return dict(objects=objects,tables=tables,user_version=c.execute('PRAGMA user_version').fetchone()[0])

required=[ROOT/x for x in ['database/schema.sql','database/migrations/001_four_features_v1.sql','database/store.py',
    'database/four_feature.py','database/verify_four_feature.py','retrieval/fusion_four.py','retrieval/search_fusion.py',
    'app/server.py','app/external.py','app/external_worker.py','database/FOUR_FEATURE_INTEGRATION_REPORT.md',
    'docs/audits/FOUR_FEATURE_DATABASE_VERIFICATION.md','docs/FUSION_AB_C1_C2_IMPLEMENTATION_REPORT.md',
    'docs/audits/FUSION_AB_C1_C2_NUMERICAL_VERIFICATION.md','database/four_feature_v1/evidence/verification.json',
    'database/four_feature_v1/evidence/schema_inventory.json','database/four_feature_v1/evidence/sql_examples_results.json',
    'database/four_feature_v1/evidence/vector_roundtrip.csv','database/four_feature_v1/evidence/full_ranking_comparison.csv',
    'database/four_feature_v1/evidence/original_table_preservation.json','database/four_feature_v1/evidence/tests.log']]
pdf=Path('C:/Users/USER/Downloads/csdldpt.pdf');word=next((ROOT/'report').glob('*.docx'))
paths=set(required+[pdf,word,four.DEFAULT_DB,four.SOURCE_DB,
    four.BASE/'backups/portrait_four_features_v1.backup.sqlite3',four.BASE/'restored/portrait_four_features_v1.sqlite3'])
for directory in ['database','app','retrieval','features','shared','tests']:
    paths.update(p for p in (ROOT/directory).rglob('*') if p.is_file() and p.suffix in ('.py','.sql','.ps1','.js','.html','.css','.json') and '__pycache__' not in str(p) and 'runtime' not in p.parts)
before={str(p):sha(p) for p in sorted(paths)}
save('protected_before.json',before)
source_reads={str(p.relative_to(ROOT)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in required}
for p in required:
    if p.suffix not in ('.csv',):p.read_text('utf-8-sig')
print('Required sources read; protected files:',len(before),flush=True)

import fitz
doc=fitz.open(pdf)
(OUT/'original_pdf_text.txt').write_text('\n\n'.join(f'PAGE {i+1}\n'+p.get_text() for i,p in enumerate(doc)),encoding='utf8')
assert sha(pdf)=='8d390cbdbf888e0e51870eb2708531598cfdab852a85e87ecdb7a9e8f1d70c80'
from docx import Document
wd=Document(word)
(OUT/'original_word_text.txt').write_text('\n'.join(p.text for p in wd.paragraphs),encoding='utf8')
word_style=dict(path=str(word),sha256=sha(word),sections=[dict(width_cm=s.page_width.cm,height_cm=s.page_height.cm,
    left_cm=s.left_margin.cm,right_cm=s.right_margin.cm,top_cm=s.top_margin.cm,bottom_cm=s.bottom_margin.cm) for s in wd.sections])

with closing(conn(four.DEFAULT_DB)) as c, closing(conn(four.SOURCE_DB)) as src:
    inv=dictionary(c);si=dictionary(src);save('schema_inventory_live.json',inv);save('source_schema_live.json',si)
    added=[r for r in inv['objects'] if r['name'] not in {o['name'] for o in si['objects']}]
    save('schema_added_objects.json',added)
    checks=dict(integrity=[r[0] for r in c.execute('PRAGMA integrity_check')],foreign_keys=[list(r) for r in c.execute('PRAGMA foreign_key_check')],
        source_integrity=[r[0] for r in src.execute('PRAGMA integrity_check')],source_foreign_keys=[list(r) for r in src.execute('PRAGMA foreign_key_check')])
    preservation=[]
    for name,t in si['tables'].items():
        before_rows={tuple(r) for r in src.execute('SELECT * FROM '+quote(name))}
        after_rows={tuple(r) for r in c.execute('SELECT * FROM '+quote(name))}
        append=name in {'FeatureVersions','FeatureVectors','Calibrations','CalibrationComponents','CalibrationCandidates','CalibrationPairs','CalibrationPairDistances'}
        ok=before_rows<=after_rows if append else before_rows==after_rows
        assert ok,name
        preservation.append(dict(table=name,source_rows=len(before_rows),current_rows=len(after_rows),policy='append_only' if append else 'unchanged',exact_preserved=ok))
    save('preservation_live.json',preservation)
    summary=dict(counts={n:t['count'] for n,t in inv['tables'].items()},sources=[dict(r) for r in c.execute('SELECT source,count(*) AS n FROM Images GROUP BY source')],
        coverage=[dict(r) for r in c.execute('SELECT * FROM FourFeatureCoverage ORDER BY feature_name,status')],
        eye_roles=[dict(r) for r in c.execute('SELECT coordinate_role,count(*) AS n,count(DISTINCT image_id) AS images FROM EyeCoordinates GROUP BY coordinate_role')],
        null_person=c.execute('SELECT count(*) FROM Images WHERE person_id IS NULL').fetchone()[0],
        pool=c.execute("SELECT count(*) FROM (SELECT image_id FROM FeatureVectors WHERE status='valid' GROUP BY image_id HAVING count(DISTINCT feature_version)=4)").fetchone()[0],
        missing=[dict(r) for r in c.execute("SELECT image_id,feature_version,status,missing_reason,vector_data,feature_row_index FROM FeatureVectors WHERE status='missing'")],
        normalization=[dict(r) for r in c.execute('SELECT feature_version,stage_index,stage_name,length(stats_data) AS bytes,stats_sha256,source_path FROM NormalizationStages')],
        calibrations=[dict(r) for r in c.execute('SELECT c.calibration_id,c.pair_count,c.epsilon,f.feature_name,k.feature_version,k.median FROM Calibrations c JOIN CalibrationComponents k USING(calibration_id) JOIN FeatureVersions f USING(feature_version) ORDER BY c.calibration_id,f.feature_name')])
    example=[]
    for r in c.execute("SELECT f.feature_name,v.* FROM FeatureVectors v JOIN FeatureVersions f USING(feature_version) WHERE v.image_id='cfd_final_00001' ORDER BY f.feature_name"):
        a=db.decode_vector(r['vector_data'],r['dtype'],r['dimension'],r['vector_sha256'])
        example.append(dict(image_id=r['image_id'],feature_name=r['feature_name'],feature_version=r['feature_version'],dimension=r['dimension'],dtype=r['dtype'],bytes=len(r['vector_data']),shape=list(a.shape),sha256=r['vector_sha256'],first_values=[float(x) for x in a[:5]]))
    summary['vector_example']=example
    runs=[dict(r) for r in c.execute("SELECT r.*,count(x.image_id) AS result_rows FROM FourFeatureRuns r LEFT JOIN FourFeatureResults x USING(run_id) GROUP BY r.run_id ORDER BY query_image_id")]
    summary['runs']=runs
    run=next(r['run_id'] for r in runs if r['query_image_id']=='cfd_final_00001')
    statements=[
    ('1. Metadata ảnh',"SELECT image_id,filename,source,width,height,person_id,dataset_version FROM Images WHERE image_id='cfd_final_00001';"),
    ('2. Bốn vector của ảnh',"SELECT f.feature_name,v.feature_version,length(v.vector_data) AS payload_bytes FROM FeatureVectors v JOIN FeatureVersions f USING(feature_version) WHERE v.image_id='cfd_final_00001' ORDER BY f.feature_name;"),
    ('3. Kiểu và trạng thái',"SELECT f.feature_name,v.dimension,v.dtype,v.status FROM FeatureVectors v JOIN FeatureVersions f USING(feature_version) WHERE v.image_id='cfd_final_00001' ORDER BY f.feature_name;"),
    ('4. Ảnh thiếu bộ đặc trưng',"SELECT i.image_id,f.feature_name,coalesce(v.status,'absent_row') AS status,v.missing_reason FROM Images i CROSS JOIN FourFeatureVersionLocks l JOIN FeatureVersions f ON f.feature_version=l.feature_version LEFT JOIN FeatureVectors v ON v.image_id=i.image_id AND v.feature_version=l.feature_version WHERE v.image_id IS NULL OR v.status<>'valid' ORDER BY i.image_id,f.feature_name;"),
    ('5. Calibration bốn bộ',"SELECT f.feature_name,k.median,c.epsilon FROM FourFeatureCalibrations x JOIN Calibrations c USING(calibration_id) JOIN CalibrationComponents k USING(calibration_id) JOIN FeatureVersions f USING(feature_version) WHERE x.calibration_id='FUSION_AB_C1_C2_v1:frozen_AB_v2_pairs' ORDER BY f.feature_name;"),
    ('6. Lịch sử ảnh query',"SELECT run_id,query_image_id,status,top_k,candidate_count FROM FourFeatureRuns WHERE query_image_id='cfd_final_00001' ORDER BY created_at,run_id;"),
    ('7. Top-5 fusion của run',f"SELECT x.rank,i.filename,x.D,x.score FROM FourFeatureResults x JOIN Images i ON i.image_id=x.image_id WHERE x.run_id='{run}' AND x.mode='fusion' ORDER BY x.rank LIMIT 5;"),
    ('8. JOIN ảnh, kết quả và phiên bản',f"SELECT x.rank,i.image_id,i.source,k.kind,f.feature_version,k.weight FROM FourFeatureResults x JOIN Images i ON i.image_id=x.image_id JOIN FourFeatureRunComponents k ON k.run_id=x.run_id JOIN FeatureVersions f ON f.feature_version=k.feature_version WHERE x.run_id='{run}' AND x.mode='fusion' AND x.rank=1 ORDER BY k.kind;")]
    sql_examples=[]
    for title,statement in statements:
        rows=[dict(r) for r in c.execute(statement)]
        sql_examples.append(dict(title=title,sql=statement,rows=rows))
    save('sql_examples_live.json',sql_examples)
    (OUT/'verified_selects.sql').write_text('\n\n'.join('-- '+x['title']+'\n'+x['sql'] for x in sql_examples),encoding='utf8')
    print('Schema, all tables, constraints and 8 SQL examples inspected',flush=True)
    sql_gallery=four.SqlFourGallery(c)
    file_gallery=fusion.FourGallery()
    params=fusion.load_calibration(file_gallery)
    roundtrip=[]
    for kind in fusion.KINDS:
        version=params['feature_versions'][kind]
        for key,(index,_) in file_gallery.maps[kind].items():
            expected=file_gallery.sources[kind][1][index]
            actual=sql_gallery.valid[kind][key]
            payload,dtype,digest=db.encode_vector(actual,len(actual))
            r=c.execute('SELECT vector_data,vector_sha256,feature_row_index FROM FeatureVectors WHERE image_id=? AND feature_version=?',(key,version)).fetchone()
            assert payload==expected.tobytes()==r['vector_data'] and dtype==expected.dtype.str and digest==r['vector_sha256'] and r['feature_row_index']==index
            roundtrip.append(dict(image_id=key,kind=kind,sha256=digest,exact_bytes=True))
    assert len(roundtrip)==5751
    save('vector_roundtrip_live.json',roundtrip)
    ranking_rows=[];query_results={}
    for query in runs:
        key=query['query_image_id']
        expected=files.search(file_gallery,params,key,top_k=2000)
        actual=four.query(c,key,top_k=2000,persist=False,gallery=sql_gallery)
        assert expected['modes']==actual['modes']
        query_results[key]=actual
        for mode,rows in actual['modes'].items():
            for r in rows:
                ranking_rows.append(dict(query=key,mode=mode,rank=r['rank'],image_id=r['image_id'],score=r['score'],D=r['D']))
    assert len(ranking_rows)==35900
    save('query_parity_live.json',dict(rows=len(ranking_rows),queries=len(query_results),all_fields_exact=True,max_error=0,
        top5=query_results['cfd_final_00001']['modes']['fusion'][:5]))
    old_vec=list(csv.DictReader((four.BASE/'evidence/vector_roundtrip.csv').open(encoding='utf-8-sig')))
    old_rank=list(csv.DictReader((four.BASE/'evidence/full_ranking_comparison.csv').open(encoding='utf-8-sig')))
    assert len(old_vec)==5751 and all(r['exact_bytes']=='True' for r in old_vec)
    assert len(old_rank)==35900 and all(r['all_fields_exact']=='True' and float(r['file_score'])==float(r['sqlite_score']) and float(r['file_D'])==float(r['sqlite_D']) for r in old_rank)
    print('Live vector round-trip 5751 exact; full rankings 35900 exact',flush=True)
    backups=[]
    logical=db.sha_bytes(('\n'.join(c.iterdump())+'\n').encode('utf8'))
    for path in [four.BASE/'backups/portrait_four_features_v1.backup.sqlite3',four.BASE/'restored/portrait_four_features_v1.sqlite3']:
        with closing(conn(path)) as b:
            bg=four.SqlFourGallery(b)
            bh=db.sha_bytes(('\n'.join(b.iterdump())+'\n').encode('utf8'))
            assert bh==logical
            counts={n:b.execute('SELECT count(*) FROM '+quote(n)).fetchone()[0] for n in inv['tables']}
            assert counts==summary['counts']
            for key,expected in query_results.items():assert four.query(b,key,top_k=2000,persist=False,gallery=bg)['modes']==expected['modes']
            backups.append(dict(path=str(path.relative_to(ROOT)),sha256=sha(path),logical_sha256=bh,all_counts_equal=True,
                full_rankings_equal=True,integrity=b.execute('PRAGMA integrity_check').fetchone()[0],foreign_keys=[list(r) for r in b.execute('PRAGMA foreign_key_check')]))
    checks.update(vector_roundtrips=5751,ranking_rows=35900,ranking_max_error=0,backups=backups,logical_sha256=logical,
        added_objects=dict(Counter(x['type'] for x in added)),original_tables_preserved=len(preservation))
    save('summary_live.json',summary)

log=(four.BASE/'evidence/tests.log').read_text('utf8')
test_entries=re.findall(r'^(test_\S+) \(([^)]+)\) \.\.\. (\S+)',log,re.M)
test_groups=Counter('four_feature' if 'test_four_feature.' in x[1] else 'database_ab' if 'test_database.' in x[1] else 'regression' for x in test_entries)
checks['historical_tests']=dict(date='2026-11-24',total=len(test_entries),groups=dict(test_groups),all_ok=all(x[2]=='ok' for x in test_entries),tail=log[-220:])
assert len(test_entries)==176
checks['protected_changed']=[p for p,h in before.items() if not Path(p).is_file() or sha(p)!=h]
assert not checks['protected_changed']
checks.update(date='2026-11-26',timezone='Asia/Saigon',source_reads=source_reads,word_source=word_style,
    database_sha256=sha(four.DEFAULT_DB),source_database_sha256=sha(four.SOURCE_DB),pdf_sha256=sha(pdf),protected_files=len(before))
save('audit_live.json',checks)
print(json.dumps({k:v for k,v in checks.items() if k not in ('source_reads','word_source')},ensure_ascii=False,indent=2),flush=True)

