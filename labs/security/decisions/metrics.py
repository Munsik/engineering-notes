"""Recalculate the derived quantities for 10 and 17 from both snapshots."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
for attempt in ['run1', 'run2']:
    folder = ROOT / '10-alert-exceptions'
    answers = json.loads((folder / 'plan.json').read_text())['answers']
    with (folder / attempt / 'observations.csv').open() as f:
        rows = list(csv.DictReader(f))
    actual = {k for k,v in answers.items() if v == '1'}
    for i, expected in enumerate([(4,4,1),(2,2,3),(4,2,1)], 1):
        alerts = {r['case'] for r in rows if r['rule'] == str(i) and r['decision'] == '1'}
        counts = (len(alerts & actual),len(alerts - actual),len(actual - alerts))
        assert counts == expected
        print(attempt, i, 'TP FP FN', counts, 'precision', counts[0]/len(alerts), 'recall', counts[0]/len(actual))

    # Conditional range if all pending violations actually ran.
    groups = json.loads((ROOT/'17-denominator/plan.json').read_text())['inputs']
    positive = [v for v in groups.values() if v[1]]
    known = sum(v[0] for v in positive if v[3] is not None)
    pending = sum(v[0] for v in positive if v[3] is None)
    distinct = sum(v[3] or 0 for v in positive)
    alerts = sum(v[2] or 0 for v in positive)
    assert (distinct,alerts,known,pending) == (19,21,20,5)
    print(attempt, 'known',distinct/known,'lower',distinct/(known+pending),
          'upper',(distinct+pending)/(known+pending))
