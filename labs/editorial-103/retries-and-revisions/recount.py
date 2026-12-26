"""Recount archived samples separately from new captures."""
from pathlib import Path
import json

root = Path(__file__).resolve().parents[2]


def read(path):
    return json.loads((root / path).read_text())


for run in read('repeat-96/local-remote.json')['runs']:
    for i, step in enumerate(run['copies']):
        r, c = step['response'], step['check']
        assert (r['created'], r['version_conflicts']) == [(4500, 0), (0, 4500)][i]
        assert r['batches'] == 3 and not r['failures']
        assert c['hits']['total'] == {'value': 4500, 'relation': 'eq'}
        assert c['aggregations']['total']['value'] == sum(range(1, 4501))
        print(r['took'], r['created'], r['version_conflicts'])
hosted = read('repeat-96/ech-migration.json')
assert [s['values'] for s in hosted if 'values' in s] == [[[41, n]] for n in [219, 317, 219]*2]
assert [s['version_conflicts'] for s in hosted if 'version_conflicts' in s] == [0, 41, 0]*2
for key in ('pair-1', 'pair-2', 'stop-1', 'stop-2'):
    raw = read('editorial-103/delivery/' + key + '.json')
    rows = raw['samples']
    i = next(i for i, x in enumerate(rows) if x[3:5] == [4000, 0])
    print(key, rows[i][:2], rows[i+1][:2])
    assert rows[i+1][1] == raw['count'] == 4000 and not raw['missing'] and not raw['repeated']
