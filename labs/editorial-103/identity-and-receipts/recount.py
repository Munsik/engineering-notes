"""Read archived observations without starting services."""
import base64
import collections
import json
import zlib
from pathlib import Path

labs = Path(__file__).resolve().parents[2]
for i in (1, 2):
    doc = json.loads((labs/f'replay/results/udp-{i}-stop-500.json').read_text())
    counts = collections.Counter(json.loads(zlib.decompress(base64.b64decode(doc['ids']))))
    out = doc['samples'][-1][-1]['out']
    multiple = sorted(k for k,v in counts.items() if v > 1)
    print(i, doc['sent']['n'], out['acked'], out['total'], sum(counts.values()), len(counts),
          len(multiple), multiple[:1], multiple[-1:], max(counts.values()))
    assert set(counts)==set(range(4000))
    assert multiple == ([] if i == 1 else list(range(1950,2080)))
events = json.loads((labs/'detection/trustworthy-alerting/results/ech-9.5.5.json').read_text())
window = events['event_log_counts_07_19_to_08_10']
for k in ['lab-es-gap-host-b execute success', 'actions lab-broken-webhook execute failure']:
    print(k, window[k])
