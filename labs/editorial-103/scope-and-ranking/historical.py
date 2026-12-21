"""Recount archived results without running inference or training."""
import json
from pathlib import Path

labs = Path(__file__).resolve().parents[2]


def read(path):
    return json.loads((labs / path).read_text())


if not __debug__:
    raise RuntimeError('Enable assertions')
previous = None
memory = []
for i, run in enumerate(read('repeat-96/ech-ml.json'), 1):
    jobs = [j for j in run[0]['jobs'] if j['job_id'].endswith('-15m')]
    assert len(jobs) == 1
    job, = jobs
    stats = job['model_size_stats']
    assert job['data_counts']['processed_record_count'] == 4032
    assert stats['memory_status'] == 'ok' and 'model_bytes_memory_limit' not in stats
    memory.append(stats['model_bytes'])
    lines = (labs / f'editorial-103/contracts/run{i}.ndjson').read_text().splitlines()
    requests = [json.loads(line) for line in lines[5:7]]
    for r, count, size in zip(requests, [500, 5000], ['26mb', '167mb']):
        assert r[2]['overall_cardinality']['host.name'] == count
        assert r[2]['max_bucket_cardinality']['host.name'] == 500
        assert r[-1]['model_memory_estimate'] == size
    data = read(f'replay/results/rank{i}.json')
    assert all(ok and n == 65 for _, ok, _, n in data['changes'])
    print('switch and return (ms)', [x[2] for x in data['changes'][1:]])
    for model, expected in [('bge-m3:latest', 36), ('embeddinggemma-2:270m', 32)]:
        rows = data['models'][model]['rows']
        assert len(rows) == 44
        labels = [(r['q'], r['gold']) for r in rows[:36]]
        assert all(gold for _, gold in labels)
        if previous is not None:
            assert labels == previous
        previous = labels
        misses = [j for j, r in enumerate(rows[:36], 1)
                  if not set(r['vec'][:3]).intersection(r['gold'])]
        print(i, model, 'missed rows (1-based)', misses)
        assert 36 - len(misses) == expected
assert memory == [27312128, 27570176]
print('15m recorded bytes', memory, 'delta', memory[1] - memory[0])
hosted = read('search/model-dependency/results/ech-9.5.5.json')
same = hosted['update_inference_id']['same_dims_v3_to_v5_small']
assert [same[k]['sec_hit1'] for k in ('search_before_update', 'search_after_update')] == [0.889, 0]
swap = hosted['alias_switch']
assert swap['new_index_direct'] == swap['alias_to_v5_small']
print('Hosted summary only', swap['alias_to_v5_small'])
