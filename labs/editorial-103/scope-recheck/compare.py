"""Compare the intended record set with the actual search scope."""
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
    for index, key in [('ledger-old', 'a'), ('ledger-new', 'b')]:
        call('PUT', index, {'settings': settings})
        call('PUT', index + '/_doc/' + key + '?refresh=true', {'entry': key})
    for hidden, scope in [(False, 'open'), (True, 'open'), (True, 'open,hidden'), (False, 'open')]:
        call('PUT', 'ledger-old/_settings', {'index.hidden': hidden})
        call('GET', 'ledger-*/_search?allow_no_indices=false&allow_partial_search_results=false&expand_wildcards=' + scope,
             {'query': {'match_all': {}}})
    call('PUT', 'items', {'settings': settings,
                          'mappings': {'properties': {'tag': {'type': 'keyword'}}}})
    for key, tags in zip('abcd', ['red', ['red', 'rose'], 'blue', None]):
        call('PUT', 'items/_doc/' + key, {'tag': tags} if tags else {})
    call('POST', 'items/_refresh')
    call('GET', 'items/_search', {'query': {'prefix': {'tag': 'r'}}})
    for stage in ['', 'STATS BY _id | ', '']:
        call('POST', '_query', {'query': 'FROM items METADATA _id | MV_EXPAND tag | WHERE tag LIKE "r*" | ' +
                                stage + 'KEEP _id | LIMIT 10'})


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
            results.append(sorted(x['_id'] for x in hits['hits']))
        if p == '_query':
            assert not obj['is_partial'] and obj['columns'][0]['name'] == '_id'
            results.append(sorted(x[0] for x in obj['values']))

    sequence(inspect)
    assert next(rows, None) is None
    print(doc['run'], results)
    assert results == [list(x) for x in ('ab', 'b', 'ab', 'ab', 'ab', 'abb', 'ab', 'abb')]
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
