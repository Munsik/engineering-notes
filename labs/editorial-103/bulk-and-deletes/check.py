"""Replay saved responses by default. Use two fresh isolated nodes for capture."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / 'forecast-and-limits'))
import trial

trial.DATA = dict(A=10, B=20, C=30)
DAY = '2026-01-01'
NEXT = '2026-01-02'


def sequence(request, run):
    def send(method, path, body=None):
        return request(method, path, body)

    def setup(index):
        send('PUT', index, {'settings': {'number_of_shards': 1, 'number_of_replicas': 0},
                            'mappings': {'properties': {'day': {'type': 'date'}}}})

    def view(index):
        return send('GET', index + '/_search?filter_path=_shards,hits.total,hits.hits._id,hits.hits._source')

    send('GET', '')
    send('GET', '_license?filter_path=license.type,license.status')
    bulk = ''.join(json.dumps({'create': {'_id': k}}) + '\n' +
                   json.dumps({'amount': v}) + '\n' for k, v in trial.DATA.items())
    for index, amount in [('same', 20), ('other', 90)]:
        setup(index)
        send('PUT', index + '/_doc/B?refresh=true', {'amount': amount})
        send('POST', index + '/_bulk?refresh=true', bulk)
        view(index)

    for src in ('removed', 'corrected'):
        dest = src + '-copy'
        setup(src)
        setup(dest)
        for key in ('A', 'C'):
            send('PUT', src + '/_doc/' + key + '?refresh=true', {'day': DAY})
        body = {'source': {'index': src, 'query': {'range': {'day': {'gte': DAY, 'lt': NEXT}}}},
                'dest': {'index': dest}}
        send('POST', '_reindex?refresh=true', body)
        view(dest)
        if src == 'removed':
            send('DELETE', src + '/_doc/C?refresh=true')
        else:
            send('PUT', src + '/_doc/C?refresh=true', {'day': NEXT})
        view(src)
        send('POST', '_reindex?refresh=true', body)
        view(dest)
        if src == 'removed':
            send('DELETE', dest + '/_doc/C?refresh=true')
            view(dest)


trial.sequence = sequence


def check(data, run):
    assert data['run'] == run and data['input'] == trial.DATA
    calls = iter(data['calls'])
    states = {}
    totals = []

    def replay(method, path, body=None):
        m, p, b, tag, status, value = next(calls)
        assert [m, p, b, tag] == [method, path, body, None]
        assert status in (200, 201)
        if path == '':
            assert value['version']['number'] == '9.6.0'
        elif path.startswith('_license'):
            assert value['license'] == {'type': 'trial', 'status': 'active'}
        elif '_bulk' in path:
            assert status == 200 and value['errors']
            items = [v['create'] for v in value['items']]
            assert [(v['_id'], v['status']) for v in items] == [('A', 201), ('B', 409), ('C', 201)]
        elif '_search' in path:
            assert value['_shards']['failed'] == 0
            docs = {d['_id']: d['_source'] for d in value['hits']['hits']}
            assert value['hits']['total'] == dict(value=len(docs), relation='eq')
            states.setdefault(path.split('/')[0], []).append(docs)
        elif '_reindex' in path:
            assert not value['failures'] and not value['timed_out']
            totals.append((value['total'], value['created'], value['updated'], value['deleted']))
        return value

    sequence(replay, run)
    assert next(calls, None) is None
    assert totals == [(2, 2, 0, 0), (1, 0, 1, 0)] * 2
    for key, amount in [('same', 20), ('other', 90)]:
        assert states[key] == [{'A': {'amount': 10}, 'B': {'amount': amount}, 'C': {'amount': 30}}]
    first = {'A': {'day': DAY}, 'C': {'day': DAY}}
    after = {'A': {'day': DAY}}
    assert states['removed'] == [after]
    assert states['removed-copy'] == [first, first, after]
    assert states['corrected'] == [dict(after, C={'day': NEXT})]
    assert states['corrected-copy'] == [first, first]
    print(run, totals, states)
    return totals, states


if __name__ == '__main__':
    if not __debug__ or sys.argv[1:] not in ([], ['--capture']):
        raise SystemExit('python3 -B check.py [--capture]')
    observations = []
    for run in (1, 2):
        path = root / f'run{run}.json'
        if sys.argv[1:]:
            result = trial.capture(run)
            with path.open('x') as out:
                print(json.dumps(result, indent=2), file=out)
        observations.append(check(json.loads(path.read_text()), run))
    assert observations[0] == observations[1]
