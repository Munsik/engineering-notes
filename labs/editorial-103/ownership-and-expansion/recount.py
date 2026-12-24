"""Read the first three duration comparisons and the archived rule validation."""
import json
from pathlib import Path

labs = Path(__file__).resolve().parents[2]
for run, group in enumerate(json.loads((labs/'repeat-96/ech-ml.json').read_text()), 1):
    for minutes, result in zip((5, 15, 60), group[1:4]):
        rows = result['records']
        assert result['count'] == len(rows) == 60 // minutes
        assert not any(x['is_interim'] for x in rows)
        assert sorted(x['timestamp'] for x in rows) == list(range(1797444000000, 1797447600000, minutes * 60000))
        print(run, minutes, len(rows), min(rows, key=lambda x:x['timestamp'])['actual'],
              *(round(max(x[key] for x in rows), 2) for key in ('initial_record_score', 'record_score')))
data = json.loads((labs/'search/synonyms/results/exp_e.json').read_text())
for k in ['r2', 'r3', 'r4', 'r5']:
    print(k, data[k]['valid'], data[k]['rule'] in data['prod_set_after'])
