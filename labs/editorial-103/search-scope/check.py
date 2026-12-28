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
    for step in [None, '_close', '_open?wait_for_active_shards=1']:
        if step:
            call('POST', 'ledger-old/' + step)
        call('GET', '_resolve/index/ledger-*?expand_wildcards=all')
        call('GET', 'ledger-*/_search?allow_no_indices=false&allow_partial_search_results=false',
             {'query': {'match_all': {}}})
    call('PUT', 'items', {'settings': settings,
                          'mappings': {'properties': {'tag': {'type': 'keyword'}}}})
    for key, tags in zip('abcd', ['red', ['red', 'blue'], 'blue', None]):
        call('PUT', 'items/_doc/' + key, {'tag': tags} if tags else {})
    call('POST', 'items/_refresh')
    call('GET', 'items/_search', {'query': {'term': {'tag': 'red'}}})
    for stage in ['', 'MV_EXPAND tag | ', '']:
        call('POST', '_query', {'query': 'FROM items METADATA _id | ' + stage +
                                'WHERE tag == "red" | KEEP _id | LIMIT 10'})


def verify(doc):
    rows = iter(doc['calls'])
    results, closed = [], []

    def inspect(method, path, body=None):
        m, p, b, _, status, obj = next(rows)
        assert (method, path, body) == (m, p, b) and status in (200, 201)
        if not p:
            assert obj['version']['number'] == '9.6.0'
        if p.startswith('_license'):
            assert obj['license'] == {'type': 'basic', 'status': 'active'}
        if p.startswith('_resolve'):
            attrs = {i['name']: i['attributes'] for i in obj['indices']}
            assert 'open' in attrs['ledger-new']
            closed.append('closed' in attrs['ledger-old'])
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
    print(doc['run'], closed, results)
    assert closed == [False, True, False]
    assert results == [list(x) for x in ('ab', 'b', 'ab', 'ab', 'a', 'ab', 'a')]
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
