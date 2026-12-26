"""Verify unequal sample counts and changes in score membership."""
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
    for name, fields in [('samples', {'window': 'keyword', 'cpu': 'double'}),
                         ('scores', {'initial': 'double', 'current': 'double', 'final': 'boolean'})]:
        props = {k: {'type': v} for k, v in fields.items()}
        call('PUT', name, {'settings': settings, 'mappings': {'properties': props}})
    for i, (window, cpu) in enumerate([('a', 10), ('a', 20), ('a', 30), ('b', 100), ('b', None)]):
        call('PUT', f'samples/_doc/{i}', dict(window=window, cpu=cpu))
    for key, first, now, final in [('a', 90, 89, True), ('b', 88, 90, True),
                                   ('c', 92, 92, True), ('d', 95, None, True),
                                   ('e', 97, 97, False)]:
        call('PUT', 'scores/_doc/' + key, dict(initial=first, current=now, final=final))
    call('POST', 'samples,scores/_refresh')
    aggs = {'all_values': {'stats': {'field': 'cpu'}},
            'windows': {'terms': {'field': 'window', 'size': 2},
                        'aggs': {'values': {'stats': {'field': 'cpu'}}}},
            'mean_of_means': {'avg_bucket': {'buckets_path': 'windows>values.avg'}}}
    call('POST', 'samples/_search?request_cache=false', dict(size=0, aggs=aggs))
    filters = [{'term': {'final': True}}, {'exists': {'field': 'current'}},
               {'exists': {'field': 'initial'}}]
    for field in [None, 'initial', 'current']:
        extra = [{'range': {field: {'gte': 90}}}] if field else []
        call('POST', 'scores/_search?request_cache=false', {'query': {'bool': {'filter': filters + extra}}})


def verify(doc):
    rows = iter(doc['calls'])
    results = []

    def inspect(method, path, body=None):
        m, p, b, _, code, obj = next(rows)
        assert (method, path, body) == (m, p, b) and code in (200, 201)
        if not p:
            assert obj['version']['number'] == '9.6.0'
        if p.startswith('_license'):
            assert obj['license'] == {'type': 'basic', 'status': 'active'}
        if '/_search?' in path:
            assert not obj['timed_out'] and not obj['_shards']['failed']
            if path.startswith('samples/'):
                ag = obj['aggregations']
                assert obj['hits']['total'] == {'relation': 'eq', 'value': 5}
                buckets = ag['windows']['buckets']
                results.append({v['key']: (v['doc_count'], v['values']['count'],
                                           v['values']['sum'], v['values']['avg']) for v in buckets})
                results.append([ag['all_values'][k] for k in ['count', 'sum', 'avg']])
                results.append(ag['mean_of_means']['value'])
            else:
                hits = obj['hits']['hits']
                assert obj['hits']['total'] == {'relation': 'eq', 'value': len(hits)}
                results.append(sorted(h['_id'] for h in hits))

    sequence(inspect)
    assert next(rows, None) is None
    print(doc['run'], results)
    assert results[0] == {'a': (3, 3, 60, 20), 'b': (2, 1, 100, 100)}
    assert results[1:3] == [[4, 160, 40], 60]
    assert results[3:] == [['a', 'b', 'c'], ['a', 'c'], ['b', 'c']]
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
