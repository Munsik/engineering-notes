"""Read existing 9.5.5 downsample and Hosted 9.6.0 score responses only."""
from datetime import datetime, timezone
from pathlib import Path
import json

if not __debug__:
    raise RuntimeError('Enable assertions')
labs = Path(__file__).resolve().parents[2]
sample = json.loads((labs / 'data/time-series/results/exp_e_downsample.json').read_text())
assert sample['source']['docs'] == 72000 and sample['target']['docs'] == 2600
cpu = sample['target_sample_source']['cpu']['pct']
print(cpu)
assert cpu['value_count'] == 20 and cpu['max'] == .997
assert round(cpu['sum'] / cpu['value_count'], 4) == .4816
jobs = json.loads((labs / 'repeat-96/ech-ml.json').read_text())
assert len(jobs) == 2
start = int(datetime(2026, 12, 16, 18, tzinfo=timezone.utc).timestamp() * 1000)
for run in jobs:
    records = sorted(run[1]['records'], key=lambda r: r['timestamp'])
    assert [r['timestamp'] for r in records] == list(range(start, start + 3600000, 300000))
    assert all(not r['is_interim'] for r in records)
    assert [r['actual'][0] for r in records[:3]] == [200, 207, 203]
    for key, expected in [('initial_record_score', [90.65] * 3), ('record_score', [94.89, 94.89, 85.03])]:
        scores = [r[key] for r in records]
        assert [round(s, 2) for s in scores[:3]] == expected
        for level in (75, 90):
            minutes = [i * 5 for i, score in enumerate(scores) if score >= level]
            print(key, level, minutes)
            assert minutes == ([0, 5] if level == 90 and key == 'record_score' else [0, 5, 10])
