"""Recount saved inputs only. No model or search requests."""
from pathlib import Path
from math import log2
import json

labs = Path(__file__).resolve().parents[3]
def read(name):
    return json.loads((labs / name).read_bytes())

labels = set(read('search/retrieval-layer/corpus.json')['queries'][22]['relevant'])
assert labels == {'db-access#1', 'db-access#2'}
for i, job in enumerate(read('repeat-96/ech-ml.json'), 1):
    records = job[1]['records']
    assert len(records) == 12 and not any(r['is_interim'] for r in records)
    point, = [r for r in records if r['timestamp'] == 1797444600000]
    values = [point['actual'][0], point['typical'][0], point['initial_record_score'], point['record_score']]
    assert [round(v, 2) for v in values] == [203, 56.29, 90.65, 85.03]
    print(i, point['timestamp'], values)
    for threshold in (75, 90):
        sets = [{r['timestamp'] for r in records if r[k] >= threshold}
                for k in ('initial_record_score', 'record_score')]
        assert sets[1] <= sets[0]
        assert sets[0] - sets[1] == ({point['timestamp']} if threshold == 90 else set())
        print(i, threshold, [len(s) for s in sets], sorted(sets[0] - sets[1]))
    order = read(f'search/context-metrics/run{i}.json')['rankings']['s23'][2][:4]
    assert order == ['db-access#3','db-access#4','db-access#1','db-access#2']
    for rank in (order, order[:2] + order[2:][::-1]):
        for k, limit in ((3,3), (4,3), (4,4)):
            dcg = sum(1/log2(j+2) for j, p in enumerate(rank[:k]) if p in labels)
            print(i, rank, k, limit, len(labels.intersection(rank[:k]))/2,
                  round(dcg / (1+1/log2(3)), 6), sorted(labels.intersection(rank[:limit])))
