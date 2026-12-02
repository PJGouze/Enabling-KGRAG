from pathlib import Path
import hashlib,json,tarfile,zipfile,sys
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
base=Path('.')
tmp=Path(sys.argv[1])
bad=[]
total=0
for path in sorted(base.glob('essai-12*/**/manifest.json')):
    doc=json.loads(path.read_bytes())
    for key in ('artifact_sha256','artifacts_sha256','artifacts'):
        if key not in doc: continue
        rows=doc[key]
        for name,expected in rows.items():
            f=path.parent/name
            if not f.is_file() or sha(f)!=expected:
                bad.append(str(f))
        total+=len(rows)
        print(path.parent,len(rows),'artifact hashes')
    if 'capacity-aware' in str(path):
        checks=doc['inputs']
    elif 'verbalisation' in str(path):
        checks=doc['inputs']['sha256']
    else:
        checks={}
    for name,expected in checks.items():
        f=base/name
        if not f.is_file() or sha(f)!=expected:
            bad.append(str(f))
    if checks:
        print(path.parent,len(checks),'input hashes')
    total+=len(checks)
print('Total comparisons',total)
for path in sorted((tmp/'dist').iterdir()):
    if path.suffix=='.whl':
        with zipfile.ZipFile(path) as a: names=a.namelist()
    else:
        with tarfile.open(path) as a: names=a.getnames()
    for expected in ['evaluation/schema.json','verbalisation/schema.json','templates/instance.schema.json',
                     'sampling/capacity_composer.py','explorer/assets/graph.html']:
        if not any(n.endswith('/enabling_kgrag/'+expected) or n=='enabling_kgrag/'+expected for n in names):
            bad.append(path.name+':'+expected)
    print(path.name,sha(path))
for f in bad: print('MISMATCH',f)
print('Mismatches',len(bad))
sys.exit(bool(bad))
