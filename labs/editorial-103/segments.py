"""Recompute experiment A directly from the two retained ECH responses."""
from pathlib import Path
import json

if not __debug__:
    raise RuntimeError("Enable assertions")
root = Path(__file__).resolve().parents[2]
folder = root / 'labs/data/segments-and-merge/results'
checks = [('raw.json','A',45,45,19,796000,22312,218.0,35.0),
          ('raw_run2.json','A_r2',46,47,21,775188,21704,216.4,33.9)]
for file,key,peak,total,searchable,merged,ms,mb,excess in checks:
    source = json.loads((folder/file).read_text())
    trial = source[key]
    one = trial['1s']
    samples = one['timeline']
    assert [s[0] for s in samples] == list(range(50000,1000001,50000))
    assert max(s[2] for s in samples) == peak
    before = one['after_load']
    baseline = trial['30s']['after_load']
    assert before['docs'] == baseline['docs'] == 1000000
    assert before['merges_total'] == 2 and before['merges_docs'] == merged
    assert before['merges_throttled_ms'] == ms
    assert (before['cat_segments'],before['searchable'],before['committed']) == (total,searchable,27)
    # Row-level flags are not retained. Bound the overlap without asserting exact membership.
    lower = max(0, searchable + before['committed'] - total)
    assert lower == 1
    assert round(before['store']/1e6,1) == mb and round(baseline['store']/1e6,1) == 161.6
    assert round((before['store']/baseline['store']-1)*100,1) == excess
    if key == 'A':
        after = source['A_flush_1s']['after']
        assert after['cat_segments'] == 19 and round(after['store']/1e6,1) == 163.2
        assert after['flush_total'] > before['flush_total']
    print(file, 'peak sample',peak,'listed after load',total,'minimum overlap',lower,'vs 30s',excess,'%')
for lang in ('','en'):
    article=(root/'src/content/docs'/lang/'data/01-segments.md').read_text()
    for value in ('35.0%', '33.9%', '796,000', '775,188', '163.2', '45', '46'):
        assert value in article
    assert '27 pre-merge' not in article and 'segment 27개가' not in article
