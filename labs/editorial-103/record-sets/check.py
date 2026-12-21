"""Compare event identities and required evidence with returned records."""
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
    call('PUT', 'receipts', {'settings': settings})
    for slot, event in [(1, 'a'), (2, 'b'), (2, 'a'), (2, 'b')]:
        call('PUT', f'receipts/_doc/{slot}?refresh=true', {'event': event})
        if slot == 2:
            call('GET', 'receipts/_search', {'query': {'match_all': {}}})
    call('PUT', 'parts', {'settings': settings})
    for rank, key in enumerate(['base', 'note', 'exception', 'private'], 1):
        call('PUT', 'parts/_doc/' + key, {'rank': rank, 'visible': key != 'private'})
    call('POST', 'parts/_refresh')
    for size in (2, 3, 2):
        call('POST', 'parts/_search', {'size': size, 'sort': [{'rank': 'asc'}],
                                      'query': {'term': {'visible': True}}})


def verify(doc):
    rows, results, status_codes = iter(doc['calls']), [], []

    def inspect(method, path, body=None):
        m, p, b, _, status, obj = next(rows)
        assert (m, p, b) == (method, path, body) and status in (200, 201)
        status_codes.append(status)
        if not p:
            assert obj['version']['number'] == '9.6.0'
        if p.startswith('_license'):
            assert obj['license'] == {'type': 'basic', 'status': 'active'}
        if p.endswith('_search'):
            assert not obj['timed_out'] and not obj['_shards']['failed']
            hits = obj['hits']
            events = p.startswith('receipts')
            assert hits['total'] == {'value': 2 if events else 3, 'relation': 'eq'}
            if events:
                results.append(sorted(h['_source']['event'] for h in hits['hits']))
            else:
                results.append([h['_id'] for h in hits['hits']])

    sequence(inspect)
    assert next(rows, None) is None
    print(doc['run'], results)
    assert results[:3] == [['a', 'b'], ['a', 'a'], ['a', 'b']]
    pair = ['base', 'note']
    assert results[3:] == [pair, pair + ['exception'], pair]
    return results, status_codes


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
