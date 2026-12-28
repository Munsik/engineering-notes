"""Check identity across agents and product labels."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'field-visibility'))
import trial


def sequence(call):
    call('GET', '')
    call('GET', '_license?filter_path=license.type,license.status')
    settings = dict(number_of_shards=1, number_of_replicas=0)
    for index, fields, docs in [
        ('receipts', {'agent': {'type': 'keyword'}, 'seq': {'type': 'integer'}},
         [('a', {'agent': 'A', 'seq': 1}), ('b', {'agent': 'B', 'seq': 1})]),
        ('labels', {'title': {'type': 'text', 'analyzer': 'nori',
                              'fields': {'raw': {'type': 'keyword'}}}},
         [('a', {'title': '정상'}), ('b', {'title': '비정상'})])
    ]:
        call('PUT', index, {'settings': settings, 'mappings': {'properties': fields}})
        for key, doc in docs:
            call('PUT', index + '/_doc/' + key, doc)
        call('POST', index + '/_refresh')
    for agent in ['B', 'A', 'B']:
        call('PUT', 'receipts/_doc/b?refresh=true', {'agent': agent, 'seq': 1})
        call('GET', 'receipts/_search', {'query': {'match_all': {}}})
    for title in ['정상', '비정상']:
        call('POST', 'labels/_analyze', {'field': 'title', 'text': title})
    for q in [{'match': {'title': '정상'}}, {'term': {'title.raw': '정상'}},
              {'match': {'title': '정상'}}]:
        call('GET', 'labels/_search', {'query': q})


def verify(doc):
    rows = iter(doc['calls'])
    results = []

    def inspect(method, path, body=None):
        m, p, b, _, status, obj = next(rows)
        assert (method, path, body) == (m, p, b) and status in (200, 201)
        if not p:
            assert obj['version']['number'] == '9.6.0'
        if p.startswith('_license'):
            assert obj['license'] == {'type': 'basic', 'status': 'active'}
        if '/_search' in p:
            assert not obj['timed_out'] and not obj['_shards']['failed']
            hits = obj['hits']
            assert hits['total'] == {'value': len(hits['hits']), 'relation': 'eq'}
            if p.startswith('receipts'):
                results.append(sorted([x['_source']['agent'], x['_source']['seq']] for x in hits['hits']))
            else:
                results.append(sorted(x['_id'] for x in hits['hits']))
        if p.endswith('_analyze'):
            results.append([x['token'] for x in obj['tokens']])

    sequence(inspect)
    assert next(rows, None) is None
    print(doc['run'], results)
    a, b = ['A', 1], ['B', 1]
    assert results == [[a, b], [a, a], [a, b], ['정상'], ['정상'], ['a', 'b'], ['a'], ['a', 'b']]
    return results


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    trial.sequence = sequence
    docs = []
    for n in (1, 2):
        path = HERE / f'run{n}.json'
        if sys.argv[1:] == ['--capture']:
            if path.exists():
                raise FileExistsError(path)
            data = trial.capture(n)
            with path.open('x') as out:
                json.dump(data, out, indent=2)
                out.write('\n')
            print(n, 'saved', flush=True)
        docs.append(json.loads(path.read_text()))
    a, b = docs
    assert a['calls'][0][-1]['cluster_uuid'] != b['calls'][0][-1]['cluster_uuid']
    assert verify(a) == verify(b)
