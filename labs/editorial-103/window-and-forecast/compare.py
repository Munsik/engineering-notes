"""Two independent nodes, with the isolated runner from forecast-and-limits."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / 'forecast-and-limits'))
import trial

original = trial.sequence
trial.CASES = [('day', [trial.MEAN], 16), ('extra', [trial.MEAN], 16)]


def sequence(request, run, pause=trial.time.sleep):
    def send(method, path, body=None, tag=None):
        if path.endswith('/_forecast') and tag == 'extra':
            body = {'duration': '25h'}
        return request(method, path, body, tag)

    original(send, run, pause)
    request('PUT', 'logs-test', {'settings': {'number_of_replicas': 0},
            'mappings': {'properties': {'host': {'type': 'keyword'},
            'dataset': {'type': 'keyword'}, 'received': {'type': 'date'}}}})
    for i, (dataset, minute) in enumerate([('a', 45), ('b', 59), ('a', 59)]):
        request('PUT', f'logs-test/_doc/{i}?refresh=true',
                {'host': 'h', 'dataset': dataset, 'received': f'2026-01-01T23:{minute}:00Z'})
        if i == 0:
            continue
        for fields in ['host', 'host, dataset']:
            query = f"""FROM logs-test
            | WHERE received >= TO_DATETIME("2026-01-01T00:00:00Z")
            | STATS last_seen = MAX(received) BY {fields}
            | WHERE DATE_DIFF("minutes", last_seen, TO_DATETIME("2026-01-02T00:00:00Z")) >= 15"""
            request('POST', '_query', {'query': query}, f'{i}-{fields}')


trial.sequence = sequence


def check(data, run):
    assert data['input'] == trial.DATA and data['run'] == run
    calls = iter(data['calls'])
    results = {}

    def replay(method, path, body=None, tag=None):
        row = next(calls)
        assert row[:4] == [method, path, body, tag] and row[4] in (200, 201)
        value = row[5]
        if not path:
            assert value['version']['number'] == '9.6.0'
        if path.startswith('_license'):
            assert value['license'] == {'type': 'trial', 'status': 'active'}
        if '_bulk' in path:
            assert not value['errors']
        if path == trial.STATS:
            job, = [j for j in value['jobs'] if j['job_id'] == tag]
            assert job['data_counts']['processed_record_count'] == 336
        if '_search' in path:
            assert not value['_shards']['failed']
            hits = value['hits']
            rows = [h['_source'] for h in hits['hits']]
            assert hits['total'] == {'relation': 'eq', 'value': len(rows)}
            assert all(r['detector_index'] == 0 and r['job_id'] == tag for r in rows)
            times = sorted((r['timestamp'] - trial.START) / trial.HOUR for r in rows)
            results[tag] = [len(rows), min(times), max(times), sorted(set(range(168, 192)) - set(times))]
        if path == '_query':
            assert not value.get('is_partial')
            results[tag] = value['values']
        return value

    sequence(replay, run, lambda seconds: None)
    assert next(calls, None) is None
    print(run, results)
    return results


if __name__ == '__main__':
    if not __debug__ or sys.argv[1:] not in ([], ['--capture']):
        raise SystemExit('python3 -B compare.py [--capture]')
    outputs = []
    for run in (1, 2):
        path = root / f'run{run}.json'
        if sys.argv[1:]:
            data = trial.capture(run)
            with path.open('x') as f:
                print(json.dumps(data, indent=2), file=f)
        outputs.append(check(json.loads(path.read_text()), run))
    assert outputs[0] == outputs[1]
