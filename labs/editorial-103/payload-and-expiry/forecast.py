"""Observe forecast expiry metadata in two fresh, isolated 9.6.0 trials."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / 'forecast-and-limits'))
import trial

original = trial.sequence
trial.CASES = [('standard', [trial.MEAN], 16), ('longer', [trial.MEAN], 16)]


def sequence(request, run, pause=trial.time.sleep):
    def send(method, path, body=None, tag=None):
        if path.endswith('/_forecast') and tag == 'longer':
            body = dict(body, expires_in='30d')
        result = request(method, path, body, tag)
        if '_search' in path:
            query = {'size': 2, 'query': {'bool': {'filter': [
                body['query']['bool']['filter'][0],
                {'term': {'result_type': 'model_forecast_request_stats'}}]}}}
            request('POST', '.ml-anomalies-*/_search?filter_path=_shards,hits', query, tag)
        return result
    original(send, run, pause)


trial.sequence = sequence


def check(data, run):
    assert data['run'] == run and data['input'] == trial.DATA
    calls = iter(data['calls'])
    ids, days = {}, {}

    def replay(method, path, body=None, tag=None):
        m, p, b, t, code, result = next(calls)
        assert [m, p, b, t, code] == [method, path, body, tag, 200]
        if not path:
            assert result['version']['number'] == '9.6.0'
        if '_license' in path:
            assert result['license'] == {'type': 'trial', 'status': 'active'}
        if path == trial.STATS:
            job, = [j for j in result['jobs'] if j['job_id'] == tag]
            assert job['data_counts']['processed_record_count'] == 336
        if path.endswith('/_forecast'):
            ids[tag] = result['forecast_id']
        if '_search' in path:
            assert not result['_shards']['failed']
            rows = [h['_source'] for h in result['hits']['hits']]
            assert all(r['forecast_id'] == ids[tag] and r['job_id'] == tag for r in rows)
            if body['size'] == 2:
                row, = rows
                days[tag] = (row['forecast_expiry_timestamp'] - row['forecast_create_timestamp']) / 86400000
            else:
                assert len(set(r['timestamp'] for r in rows)) == len(rows) == 24
        return result

    sequence(replay, run, lambda _: None)
    assert next(calls, None) is None
    print(run, days)
    assert days == {'standard': 14, 'longer': 30}


if __name__ == '__main__':
    if not __debug__ or sys.argv[1:] not in ([], ['--capture']):
        raise SystemExit('python3 -B forecast.py [--capture]')
    for i in (1, 2):
        path = root / f'run{i}.json'
        if sys.argv[1:]:
            data = trial.capture(i)
            with path.open('x') as out:
                print(json.dumps(data, separators=(',', ':')), file=out)
    for i in (1, 2):
        check(json.loads((root / f'run{i}.json').read_text()), i)

