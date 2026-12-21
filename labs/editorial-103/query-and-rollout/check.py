"""Check optional clauses and per-agent receipts on two fresh nodes."""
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
    for name, fields in [('tags', {'tag': 'keyword', 'env': 'keyword'}),
                         ('receipts', {'agent': 'keyword', 'seq': 'integer', 'received_ms': 'long'})]:
        props = {k: {'type': v} for k, v in fields.items()}
        call('PUT', name, {'settings': settings, 'mappings': {'properties': props}})
    for key, value in [('two', 'ab'), ('three', 'abc'), ('four', 'abcd'), ('other', 'abcde')]:
        call('PUT', 'tags/_doc/' + key, dict(tag=list(value), env='dev' if key == 'other' else 'prod'))
    for key, seq, t in [('a', 1, 0), ('a', 2, 500), ('b', 1, 300), ('b', 1, 999), ('b', 2, 1000)]:
        call('PUT', f'receipts/_doc/{key}-{t}', dict(agent=key, seq=seq, received_ms=t))
    call('POST', 'tags,receipts/_refresh')
    for minimum in ['75%', '-25%']:
        query = {'bool': {'filter': {'term': {'env': 'prod'}},
                          'should': [{'term': {'tag': x}} for x in 'abcde'],
                          'minimum_should_match': minimum}}
        call('POST', 'tags/_search?request_cache=false', {'query': query})
    for end in [1000, 1001]:
        query = {'range': {'received_ms': {'gte': 0, 'lt': end}}}
        call('POST', 'receipts/_search?request_cache=false', {'query': query})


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
            hits = obj['hits']['hits']
            assert obj['hits']['total'] == {'relation': 'eq', 'value': len(hits)}
            if path.startswith('tags/'):
                results.append(sorted(h['_id'] for h in hits))
            else:
                results.append(sorted((h['_source']['agent'], h['_source']['seq']) for h in hits))

    sequence(inspect)
    assert next(rows, None) is None
    print(doc['run'], results)
    assert results[:2] == [['four', 'three'], ['four']]
    expected = [('a', 1), ('a', 2), ('b', 1), ('b', 2)]
    assert results[2] == expected[:3] + [('b', 1)]
    assert results[3] == results[2] + [('b', 2)]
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
