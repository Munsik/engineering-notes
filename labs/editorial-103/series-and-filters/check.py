import json
from pathlib import Path
import sys
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'field-visibility'))
import trial


def sequence(call, stamp):
    call('GET', '')
    call('GET', '_license?filter_path=license.type,license.status')
    settings = dict(number_of_shards=1, number_of_replicas=0)
    for name, dimension in [('single-key', False), ('two-keys', True)]:
        props = {'@timestamp': dict(type='date'),
                 'host': dict(type='keyword', time_series_dimension=True),
                 'device': dict(type='keyword', time_series_dimension=dimension),
                 'used': dict(type='long', time_series_metric='gauge')}
        call('PUT', '_index_template/' + name, {
            'index_patterns': [name], 'data_stream': {},
            'template': {'settings': {**settings, 'index.mode': 'time_series',
                                      'index.routing_path': ['host']},
                         'mappings': {'properties': props}}})
        call('PUT', '_data_stream/' + name)
        call('GET', name + '/_settings')
        payload = ''
        for device, value in [('a', 10), ('b', 25), ('b', 25)]:
            event = {'@timestamp': stamp, 'host': 'x', 'device': device, 'used': value}
            payload += '{"create":{}}\n' + json.dumps(event) + '\n'
        call('POST', name + '/_bulk?refresh=true', payload)
        call('GET', name + '/_search?request_cache=false', {'query': {'match_all': {}}})

    call('PUT', 'tickets', {'settings': settings, 'mappings': {'properties': {
        k: {'type': 'keyword'} for k in ['team', 'env']}}})
    for key, team, env in [('a', 'A', 'prod'), ('b', 'A', 'dev'), ('c', 'B', 'prod')]:
        call('PUT', 'tickets/_doc/' + key, {'team': team, 'env': env})
    call('POST', 'tickets/_refresh')
    first = {'should': [{'term': {'team': 'A'}}]}
    prod = {'term': {'env': 'prod'}}
    second = {**first, 'filter': [prod]}
    for condition in [first, second, {**second, 'minimum_should_match': 1},
                      {'filter': [prod, {'bool': first}]}, second]:
        call('GET', 'tickets/_search?request_cache=false', {'query': {'bool': condition}})


def verify(doc):
    result = []
    rows = iter(doc['calls'])
    stamp = doc['stamp']

    def inspect(method, route, body=None):
        m, r, b, _, status, obj = next(rows)
        assert (m, r, b) == (method, route, body) and status in (200, 201)
        if not route:
            assert obj['version']['number'] == '9.6.0'
        if '_license' in route:
            assert obj['license'] == {'type': 'basic', 'status': 'active'}
        if route.endswith('/_settings'):
            index, = obj.values()
            limits = index['settings']['index']['time_series']
            date = lambda s: datetime.fromisoformat(s.replace('Z', '+00:00'))
            assert date(limits['start_time']) <= date(stamp) < date(limits['end_time'])
        if '_bulk?' in route:
            entries = [item['create'] for item in obj['items']]
            assert obj['errors'] and entries[1]['_id'] == entries[2]['_id']
            assert (entries[0]['_id'] == entries[1]['_id']) == route.startswith('single')
            result.append([x['status'] for x in entries])
        if '_search?' in route:
            assert not obj['timed_out'] and not obj['_shards']['failed']
            hits = obj['hits']['hits']
            assert len(hits) == obj['hits']['total']['value']
            if route.startswith('tickets'):
                result.append(sorted(h['_id'] for h in hits))
            else:
                result.append(sorted((h['_source']['device'], h['_source']['used']) for h in hits))

    sequence(inspect, stamp)
    assert next(rows, None) is None
    print(doc['run'], stamp, result)
    assert result == [[201, 409, 409], [('a', 10)], [201, 201, 409],
                      [('a', 10), ('b', 25)], ['a', 'b'], ['a', 'c'], ['a'], ['a'], ['a', 'c']]
    return result


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    trial.sequence = lambda call: sequence(call, stamp)
    docs = []
    for n in (1, 2):
        path = HERE / f'run{n}.json'
        if sys.argv[1:] == ['--capture']:
            if path.exists():
                raise FileExistsError(path)
            data = trial.capture(n)
            with path.open('x') as f:
                json.dump(dict(stamp=stamp, **data), f, indent=2)
                f.write('\n')
            print(n, 'saved', flush=True)
        docs.append(json.loads(path.read_text()))
    a, b = docs
    assert a['stamp'] == b['stamp']
    assert a['calls'][0][-1]['cluster_uuid'] != b['calls'][0][-1]['cluster_uuid']
    assert verify(a) == verify(b)
