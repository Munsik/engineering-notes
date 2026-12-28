import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'field-visibility'))
import trial


def sequence(call):
    call('GET', '')
    call('GET', '_license?filter_path=license.type,license.status')
    call('GET', '_nodes/plugins?filter_path=nodes.*.plugins.name,nodes.*.plugins.version')
    rules = {'splitko': '도시교통 도시 교통', 'wholeko': '도시교통'}
    analysis = {
        'tokenizer': {k: dict(type='nori_tokenizer', decompound_mode='discard',
                              user_dictionary_rules=[rule]) for k, rule in rules.items()},
        'analyzer': {k: dict(type='custom', tokenizer=k) for k in rules}
    }
    for name, analyzer in zip(['before', 'after'], rules):
        field = dict(type='text', analyzer=analyzer, term_vector='yes')
        call('PUT', name, {'settings': {'analysis': analysis, 'number_of_replicas': 0},
                           'mappings': {'properties': {'title': field}}})
        if name == 'before':
            call('PUT', 'before/_doc/a', {'title': '도시교통'})
        else:
            call('POST', '_reindex', {'source': {'index': 'before'}, 'dest': {'index': 'after'}})
        call('POST', name + '/_refresh')
        call('POST', name + '/_termvectors/a', {'fields': ['title'], 'term_statistics': False})
        for query in rules:
            call('POST', name + '/_analyze', {'analyzer': query, 'text': '도시교통'})
            args = {'query': '도시교통', 'analyzer': query}
            call('POST', name + '/_search', {'query': {'match_phrase': {'title': args}}})


def verify(doc):
    it = iter(doc['calls'])
    ids, stored, tokens = [], [], []

    def check(method, route, body=None):
        m, r, b, _, status, result = next(it)
        assert (method, route, body) == (m, r, b) and status in (200, 201)
        if not route:
            assert result['version']['number'] == '9.6.0'
        elif '_license' in route:
            assert result['license'] == {'type': 'basic', 'status': 'active'}
        elif route == '_reindex':
            assert not result['failures'] and result['total'] == result['created'] == 1
        elif '_termvectors' in route:
            assert result['_id'] == 'a'
            stored.append(sorted(result['term_vectors']['title']['terms']))
        elif '_analyze' in route:
            tokens.append([x['token'] for x in result['tokens']])
        elif '_search' in route:
            assert not result['timed_out'] and result['_shards']['failed'] == 0
            ids.append([x['_id'] for x in result['hits']['hits']])

    sequence(check)
    assert next(it, None) is None
    print(doc['run'], stored, tokens, ids)
    assert stored == [sorted(['도시', '교통']), ['도시교통']]
    assert tokens == [['도시', '교통'], ['도시교통']] * 2
    assert ids == [['a'], [], [], ['a']]
    return stored, tokens, ids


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
        value = verify(json.loads(path.read_text()))
        if run == 1:
            first = value
        else:
            assert first == value
