"""Recount existing job captures, with no Elasticsearch requests."""
from pathlib import Path
import json


def read(name):
    return json.loads((Path(__file__).resolve().parents[2] / name).read_bytes())


for n in (1, 2):
    jobs = read(f'replay/results/web{n}.json')['jobs']
    assert all(v['stats']['data_counts']['processed_record_count'] == 14074 for v in jobs.values())
    for key, expected in [('advanced', 672), ('low', 168)]:
        result = jobs[key]['predictions']
        assert result['count'] == expected and result['_shards']['failed'] == 0
    assert jobs['population']['forecast_error'][1] == 400
    print(n, 'advanced', 672, 'low', 168, 'population HTTP 400')

for label, captures in [('ECH', read('repeat-96/ech-split.json')),
                        ('local', read('repeat-96/local-ml.json')['runs'])]:
    assert len(captures) == 2
    for n, capture in enumerate(captures, 1):
        hosts = {j['job_id'].split('-')[-1]: j for j in capture} if label == 'ECH' else capture
        rows = [hosts[f'h{i:02}'] for i in range(1, 51)]
        assert all(r['data_counts']['processed_record_count'] == 4032 for r in rows)
        usage = [r['model_size_stats'] for r in rows]
        assert not any({'model_bytes_memory_limit','peak_model_bytes'} & r.keys() for r in usage)
        values = [r['model_bytes'] for r in usage]
        above = sum(v > 16 * 1024**2 for v in values)
        assert above == (50 if label == 'ECH' else 0)
        print(label, n, min(values), max(values), 'above requested', above, 'of', len(values))
