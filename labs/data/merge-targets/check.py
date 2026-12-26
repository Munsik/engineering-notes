"""Check captured requests and compare independent observations. Run without -O."""
import json
from pathlib import Path

if not __debug__:
    raise SystemExit("Assertions required")

inputs = []
for run in (1, 2):
    rows = [json.loads(line) for line in (Path(__file__).parent / f'raw/run{run}.jsonl').read_text().splitlines()]
    assert len(rows) == 40 and all(r['status'] == (0 if r['method'] == 'ls' else 201 if '/_doc/' in r['route'] else 200) for r in rows)
    inputs.append([(r['method'], r['route'], r['body']) for r in rows])
    d = {r['step']: r['result'] for r in rows}
    assert len(d) == 40 and d['version']['version']['number'] == '9.6.0' and d['license']['license']['type'] == 'basic'
    for limit in (2, 1):
        name = f'target-{limit}'
        assert d[name + '-block']['acknowledged']
        assert d[name + '-merge']['_shards']['successful'] == 1
        assert ('POST', f'{name}/_forcemerge?max_num_segments={limit}', None) in inputs[-1]
        for n in range(1, 7):
            assert ('PUT', f'{name}/_doc/{n}?refresh=true', {'n': n}) in inputs[-1]
        for point, expected in [('before', 6), ('after', limit)]:
            key = f'{name}-{point}-'
            shard, = d[key + 'segments']['indices'][name]['shards']['0']
            segments = shard['segments']
            files = d[key + 'files']
            assert shard['routing']['primary'] and shard['num_search_segments'] == expected == len(segments)
            assert all(s['search'] and s['committed'] for s in segments.values())
            assert set(segments) == {f[:-3] for f in files if f.endswith('.si')}
            assert sum(s['num_docs'] for s in segments.values()) == 6
            stats = d[key + 'stats']['_all']['primaries']
            assert stats['docs']['count'] == 6 and stats['docs']['deleted'] == 0
            hits = d[key + 'search']['hits']
            assert hits['total'] == {'value': 6, 'relation': 'eq'}
            assert [h['_source']['n'] for h in hits['hits']] == list(range(1, 7))
            print(run, name, point, sorted(segments), len(files), stats['store']['size_in_bytes'])
assert inputs[0] == inputs[1]
