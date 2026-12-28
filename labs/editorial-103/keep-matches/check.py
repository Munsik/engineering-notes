"""Run in a private disposable container using the adjacent test harness."""
import json
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'field-visibility'))
import trial


def sequence(call):
    call('GET', '')
    call('GET', '_license?filter_path=license.type,license.status')
    call('GET', '_nodes/plugins?filter_path=nodes.*.plugins.name,nodes.*.plugins.version')
    settings = {'number_of_replicas': 0, 'number_of_shards': 1}
    call('PUT', 'events', {
        'settings': {**settings, 'index.mapping.total_fields.limit': 1,
                     'index.mapping.total_fields.ignore_dynamic_beyond_limit': True},
        'mappings': {'properties': {'fixed': {'type': 'keyword'}}}})
    for step in ('old', 'raise', 'new', 'old'):
        if step == 'raise':
            call('PUT', 'events/_settings', {'index.mapping.total_fields.limit': 2})
        else:
            call('PUT', 'events/_doc/' + step, {'fixed': 'x', 'extra': 7})
        call('POST', 'events/_refresh')
        call('GET', 'events/_mapping')
        for query in ({'match_all': {}}, {'term': {'extra': 7}}, {'term': {'_ignored': 'extra'}}):
            call('POST', 'events/_search?request_cache=false', {'query': query})

    old = {'id': 'old', 'synonyms': 'notebook => laptop'}
    new = {'id': 'new', 'synonyms': 'portable => laptop'}
    route = '_synonyms/catalog'
    for i, rules in enumerate(([old], [new], [old, new], [old], None)):
        if rules is None:
            call('PUT', route + '/new', {'synonyms': new['synonyms']})
        else:
            call('PUT', route, {'synonyms_set': rules})
        if i == 0:
            analysis = {
                'filter': {'expandterms': dict(type='synonym_graph', synonyms_set='catalog',
                                               updateable=True, lenient=False)},
                'analyzer': {'lookup': dict(type='custom', tokenizer='standard',
                                            filter=['lowercase', 'expandterms'])}}
            call('PUT', 'titles', {
                'settings': {**settings, 'analysis': analysis},
                'mappings': {'properties': {'title': dict(type='text', analyzer='standard',
                                                           search_analyzer='lookup')}}})
            call('PUT', 'titles/_doc/a', {'title': 'laptop'})
            call('POST', 'titles/_refresh')
        call('GET', route)
        for word in ('notebook', 'portable'):
            call('POST', 'titles/_search?request_cache=false', {'query': {'match': {'title': word}}})


def verify(doc):
    calls = iter(doc['calls'])
    ids, keys, sets = [], [], []

    def inspect(method, route, body=None):
        m, r, b, _, status, obj = next(calls)
        assert (method, route, body) == (m, r, b) and status in (200, 201)
        if not route:
            assert obj['version']['number'] == '9.6.0'
        if '_license' in route:
            assert obj['license'] == {'type': 'basic', 'status': 'active'}
        if '_mapping' in route:
            keys.append('extra' in obj['events']['mappings']['properties'])
        if route == '_synonyms/catalog' and method == 'GET':
            sets.append(sorted(x['id'] for x in obj['synonyms_set']))
        if '_search?' in route:
            assert not obj['timed_out'] and not obj['_shards']['failed']
            hits = obj['hits']['hits']
            assert len(hits) == obj['hits']['total']['value']
            if route.startswith('events'):
                assert all(h['_source']['extra'] == 7 for h in hits)
            ids.append(' '.join(sorted(h['_id'] for h in hits)))

    sequence(inspect)
    print(doc['run'], keys, sets, ids, flush=True)
    assert next(calls, None) is None
    assert keys == [False, False, True, True]
    assert ids[:12] == ['old', '', 'old'] * 2 + ['new old', 'new', 'old', 'new old', 'new old', '']
    assert sets == [['old'], ['new'], ['new', 'old'], ['old'], ['new', 'old']]
    assert ids[12:] == ['a', '', '', 'a', 'a', 'a', 'a', '', 'a', 'a']
    return keys, sets, ids


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('Assertions required')
    trial.sequence = sequence
    for run in (1, 2):
        path = HERE / f'run{run}.json'
        if sys.argv[1:] == ['--capture']:
            doc = trial.capture(run)
            with path.open('x') as output:
                json.dump(doc, output, ensure_ascii=False, indent=2)
                output.write('\n')
        doc = json.loads(path.read_text())
        value = verify(doc)
        if run == 1:
            first, result = doc, value
        else:
            assert first['calls'][0][-1]['cluster_uuid'] != doc['calls'][0][-1]['cluster_uuid']
            assert result == value
