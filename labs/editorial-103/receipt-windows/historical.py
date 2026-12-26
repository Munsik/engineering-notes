"""Recalculate archived observations only."""
import json
from pathlib import Path

labs = Path(__file__).resolve().parents[2]
fleet = labs / 'field-validation'
policy = json.loads((fleet / 'policy.json').read_text())
times = []
for r in policy:
    key = r['name']
    other = 'control' if key == 'canary' else 'canary'
    assert all(state[other][0] == r['before'][other][0] for _, state in r['polls'])
    times.append(next(t for t, state in r['polls'] if state[key][:2] == [r['target'], 'online']))
assert times == [3.378, 3.95, 4.41, 3.669, 3.758, 4.141, 3.717, 3.936]
print('policy seconds, absolute deltas', times, [round(abs(x-y), 3) for x,y in zip(times, times[4:])])
roll = json.loads((fleet / 'rollout.json').read_text())
assert sorted(n for n, _ in roll['received']) == list(range(1044))
assert all(r['same_id'] for r in roll['changes'])
elapsed = [round(r['observed'] - r['start'], 3) for r in roll['changes']]
print('replacement seconds', elapsed)
results = json.loads((labs / 'repeat-96/ech-ml.json').read_text())
assert len(results) == 2
for jobs, *groups in results:
    for job in jobs['jobs']:
        if job['job_id'].endswith(('-5m','-15m','-1h')):
            assert job['data_counts']['processed_record_count'] == 4032
    scores = []
    for group in groups[:3]:
        rows = sorted(group['records'], key=lambda r: r['timestamp'])
        assert all(not r['is_interim'] for r in rows)
        scores.append((len(rows), round(rows[0]['actual'][0], 2),
                       round(max(r['record_score'] for r in rows), 2)))
    print('returned records, first value and peak record score', scores)
    assert scores == [(12, 200, 94.89), (4, 203.33, 94.89), (1, 92.08, 92.49)]
