"""Check archived summaries only, without estimating missing timings."""
import json
from pathlib import Path

labs = Path(__file__).resolve().parents[2]
a = labs / 'data/tiers-and-retention/results/latency_ech_s3.jsonl'
rows = [json.loads(line) for line in a.read_text().splitlines()]
r = [x for x in rows if x.get('index') == 'partially_mounted' and x['query'] == 'fetch_100']
assert [x['run'] for x in r] == [1, 2], [(x.get('index'), x.get('query')) for x in rows]
for key in ('first_took', 'rep_took_p50'):
    first, second = (x[key] for x in r)
    print(key, first, second, 'absolute difference in ms', abs(first - second))

b = labs / 'search/query-dsl/results/exp_d.json'
d = json.loads(b.read_text())
for k, v in sorted(d.items()):
    print(k, v)
print('count difference', d['filter_plus_should'] - d['filter_plus_should_msm1'])
