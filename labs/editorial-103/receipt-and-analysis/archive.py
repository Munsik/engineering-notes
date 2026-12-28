"""Recount saved results. This does not start an ingest pipeline or upgrade."""
from collections import Counter
import base64
import json
from pathlib import Path
import zlib

ROOT = Path(__file__).resolve().parents[2] / 'replay' / 'results'
for i in (1, 2):
    u = json.loads((ROOT / f'udp-{i}-stop-500.json').read_bytes())
    ids = Counter(json.loads(zlib.decompress(base64.b64decode(u['ids']))))
    out = u['samples'][-1][2]['out']
    assert not u['sent']['errors'] and u['sent']['n'] == out['acked'] == 4000
    assert set(ids) == set(range(4000)) and sum(ids.values()) == u['stored']
    copies = sorted(k for k,n in ids.items() if n > 1)
    assert max(ids.values()) == i and copies == ([] if i == 1 else list(range(1950,2080)))
    assert [out['total'],out['failed'],u['stored']] == [[4130,130,4000],[4260,260,4130]][i-1]
    print(i, out['total'], out['failed'], u['stored'], len(ids), len(copies))
    m = json.loads((ROOT / f'major{i}.json').read_bytes())
    assert m['same_uuid'] and m['after']['seq'] == list(range(12))
    assert m['before'] == m['after']['title'] == 'fixture*'
    assert m['snapshot']['state'] == 'SUCCESS' and m['restore']['count'] == 12
    assert m['restore']['shards'] == dict(total=11,failed=0,successful=11)
    assert m['8.19.10']['version']['number'] == '8.19.10'
    assert m['9.6.0']['version']['number'] == '9.6.0'
    print(i,m['restore']['seconds'],m['9.6.0']['es_s'],m['9.6.0']['kb_s'])
