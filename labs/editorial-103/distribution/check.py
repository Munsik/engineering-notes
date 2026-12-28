"""Compare deltas on individual copies. The query counter is cumulative."""
from pathlib import Path
import json

if not __debug__:
    raise SystemExit('Enable assertions')
for k in (1, 2):
    data = json.loads(Path(__file__).with_name(f'run{k}.json').read_text())
    assert data['version'] == '9.6.0' and data['license'] == 'basic' and data['run'] == k
    assert [x['name'] for x in data['arms']] == (['warm','case-1','case-2'] if k == 1 else ['warm','case-2','case-1'])
    for arm in data['arms']:
        p, n = arm['primaries'], arm['n']
        assert n == (3000 if arm['name'] == 'warm' else 20000)
        assert len(arm['bulk_took_ms'])*500 == n and arm['elapsed_ns'] > 0
        rows = arm['written']
        assert len(rows) == p == len({row[1] for row in rows})
        assert all(r[2] and r[3] == r[4] > 0 for r in rows) and sum(r[3] for r in rows) == n
        print(k, arm['name'], {r[1]:r[3] for r in rows}, round(n*1e9/arm['elapsed_ns']))
        if p != 1:
            assert {r[1]:r[3] for r in rows} == ({'a':9921,'b':10079} if k == 1 else {'a':10029,'b':9971})
            continue
        for replicas in (0, 1):
            s = arm[f'replicas_{replicas}']
            assert s['hits'] == [v*n//100 for v in range(1,33)]
            assert [r[:-1] for r in s['before']] == [r[:-1] for r in s['after']]
            assert len(s['before']) == 1+replicas
            assert all(row[0] == 0 and row[3] == n for row in s['before'])
            changes = {start[2]:end[-1]-start[-1] for start,end in zip(s['before'],s['after'])}
            assert sum(changes.values()) == 32 and changes[True] > 0
            if replicas:
                assert changes[False] > 0
                if n == 20000:
                    assert changes[False] == (19 if k == 1 else 13)
            print('replicas', replicas, 'primary', changes[True], 'replica', changes.get(False,0))
