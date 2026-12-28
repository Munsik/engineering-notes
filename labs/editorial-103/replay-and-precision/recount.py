"""Recalculate saved observations. No writes to Elasticsearch."""
from pathlib import Path
import json

root = Path(__file__).resolve().parents[2]
for i in (1, 2):
    r = json.loads((root / f'replay/results/major{i}.json').read_text())
    print(i, r['restore'], r['same_uuid'], r['after'], r['9.6.0']['es_s'], r['9.6.0']['kb_s'])
    assert r['after']['seq'] == list(range(12))
r = json.loads((root / 'data/time-series/results/exp_b_duplicates.json').read_text())
print({k: v['status'] for k, v in r.items() if isinstance(v, dict) and 'status' in v})
for r in json.loads((root / 'controlled/results/modes.json').read_text())['rows']:
    last = r['reads'][-3:]
    assert len(last) == 3 and all(x['files'] == x['bytes'] == r['disk'] for x in last)
    print(r['tier'], r['mode'], r['run'], r['disk'], last[-1]['docs'], r['disk']/last[-1]['docs'])
