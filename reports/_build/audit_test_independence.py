from pathlib import Path
import re
import json
import hashlib

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'reports/_build'
paths={
'tests':'app/evidence/external_v1/tests_tests.log',
'database':'app/evidence/external_v1/database_tests_tests.log',
'app_final':'app/evidence/external_v1/app_tests_tests.log',
'uniface':'app/evidence/external_v1/uniface_tests.log',
}
data={}
for group,name in paths.items():
    b=(ROOT/name).read_bytes()
    encoding='utf-16' if b.startswith(bytes((255,254))) or b.startswith(bytes((254,255))) else 'utf8'
    text=b.decode(encoding).replace('\r\n','\n').replace('\r','\n')
    ids=[]
    for item in re.findall(r'\((test_[\w.\s]+)\)',text):
        full=''.join(item.split())
        # PowerShell NativeCommandError repeats a shortened identifier in its
        # wrapper; accept only complete module.Class.test_method identifiers.
        if re.fullmatch(r'test_\w+\.\w+\.test_\w+',full) and full not in ids:ids.append(full)
    summary=re.findall(r'Ran\s+(\d+)\s+tests?\s+in\s+([\d.]+)s',text)
    data[group]={'path':name,'sha256':hashlib.sha256(b).hexdigest(),'encoding':encoding,'summary':summary,'ids':ids,'unique_ids':len(ids)}
    print(group,len(ids),summary,repr(text[:350]))

skip=json.loads((ROOT/'app/evidence/external_v1/regression_tests.json').read_text(encoding='utf8'))[0]['skipped']
skipped_ids={r[0] for r in skip}
allsets={k:set(v['ids']) for k,v in data.items()}
union=set.union(*allsets.values())
overlaps={a+' & '+b:sorted(allsets[a]&allsets[b]) for a in allsets for b in allsets if a<b and allsets[a]&allsets[b]}
data.update({'overlaps':overlaps,'skipped_in_venv311':sorted(skipped_ids),
             'skips_covered_in_uniface':sorted(skipped_ids&allsets['uniface']),
             'unique_test_ids_all_logs':len(union),'unique_passed':len((allsets['tests']-skipped_ids)|allsets['database']|allsets['app_final']|allsets['uniface'])})
(OUT/'test_independence_audit.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({k:v for k,v in data.items() if k not in paths},ensure_ascii=False,indent=2))
