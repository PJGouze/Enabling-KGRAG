"""Check replay outputs without changing historical files."""
from pathlib import Path
import gzip
import json
import re
import sys

source = Path.cwd()
instantiation, composition = map(Path, sys.argv[1:3])
audit = source / 'essai-13-implementation-gap-analysis'
instances = Path('essai-12-competency-questions/12-C-instantiation/instances')
files = sorted(instances.glob('*.jsonl'))
same = [p for p in files if p.read_bytes() == (instantiation / p).read_bytes()]
print(f'12-C: {len(same)}/{len(files)} instance JSONL files byte-identical after complete isolated replay.')
assert len(same) == len(files) == 24

def read(path):
    payload = path.read_bytes()
    if path.suffix == '.gz':
        payload = gzip.decompress(payload)
    return json.loads(payload)

from collections import Counter
import hashlib

def changed_fields(left, right, path=()):
    if isinstance(left, dict) and isinstance(right, dict) and left.keys() == right.keys():
        for key in sorted(left):
            yield from changed_fields(left[key], right[key], (*path, key))
    elif isinstance(left, list) and isinstance(right, list) and len(left) == len(right):
        for index, (a, b) in enumerate(zip(left, right)):
            yield from changed_fields(a, b, (*path, str(index)))
    elif left != right:
        yield '.'.join(path), left, right

prior = Path('essai-12-competency-questions')
for branch, replay in [('12-A-template-model', composition), ('12-B-role-assignment', composition),
                       ('12-C-instantiation', instantiation)]:
    folder = prior / branch
    artifacts = read(source / folder / 'manifest.json')['artifact_sha256']
    changed = [name for name, digest in artifacts.items()
               if hashlib.sha256((replay / folder / name).read_bytes()).hexdigest() != digest]
    print(branch, len(artifacts) - len(changed), '/', len(artifacts), 'manifest artifacts byte-identical.', flush=True)
    print(branch, 'changed artifacts:', changed)
    if branch.startswith('12-A'):
        assert not changed
    if branch.startswith('12-B'):
        assert changed == ['resultats.json']
    if branch.startswith(('12-B', '12-C')):
        path = folder / 'resultats.json'
        differences = list(changed_fields(read(source/path), read(replay/path)))
        timings = Counter(key.rsplit('.',1)[-1] for key, _, _ in differences if key.endswith(('elapsed_seconds','peak_rss_bytes')))
        others = [(key, a, b) for key, a, b in differences if not key.endswith(('elapsed_seconds','peak_rss_bytes'))]
        print(branch, 'variable runtime fields:', dict(timings))
        print(branch, 'other fields:', others)
        assert not others or (branch.startswith('12-B') and all('example_' in key for key, _, _ in others))

base = Path('essai-12-C-bis-benchmark-evaluation')
results_b = base / 'B-sensitivity/resultats.json'
archived_b, replayed_b = (read(root / results_b) for root in (source, composition))
by_key = lambda doc: {run['key']: run for run in doc['runs']}
assert len(archived_b['runs']) == len(replayed_b['runs']) == 360
assert by_key(archived_b) == by_key(replayed_b)
assert archived_b['summary'] == replayed_b['summary']
print('bis-B: 360 comparable run records and paired summaries identical; supplemental synthesis keys excluded.')

bis_c = base / 'C-capacity-aware-composer'
pairs = []
for name in 'bis-c-regenerate', 'bis-c-resume':
    raw = audit / 'outputs' / f'{name}.log'
    text = raw.read_text() if raw.is_file() else gzip.decompress(raw.with_suffix('.log.gz').read_bytes()).decode()
    pairs.extend((target, int(seed), int(unguided), int(deficit))
                 for target, seed, unguided, deficit in re.findall(r'^([ABC]) (\d+) (\d+) (\d+)$', text, re.M))
assert len(pairs) == len({(t, s) for t, s, _, _ in pairs}) == 15
history = read(source / bis_c / 'resultats.json')['runs']
for target, seed, unguided, deficit in pairs:
    for label, size in [('unguided', unguided), ('deficit', deficit)]:
        key = f'{target}-{seed}-{label}'
        assert size == history[key]['size'], key
        path = bis_c / 'populations' / f'{key}.json.gz'
        assert read(source/path) == read(composition/path), path
    for label in ('unguided', 'deficit', 'historical'):
        path = bis_c / 'evaluations' / f'{target}-{seed}-{label}.json.gz'
        assert read(source/path) == read(composition/path), path
assert read(source / bis_c / 'populations/nobel-template-scope.json.gz') == read(composition / bis_c / 'populations/nobel-template-scope.json.gz')
print('bis-C: all 15 target/seed cells, 30 generated populations, 45 evaluation reports and the frozen template scope match.')
