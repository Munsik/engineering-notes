"""Compare canary receipts and bucket alignment with returned records."""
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
    for index in ('signals', 'latencies'):
        call('PUT', index, {'settings': settings,
                            'mappings': {'properties': {'at': {'type': 'date'}}}})
    for target, seq in [('a', 1), ('b', 1), ('a', 2)]:
        call('PUT', f'signals/_doc/{target}{seq}', {'host': target, 'seq': seq})
    for minute in range(0, 30, 5):
        call('PUT', f'latencies/_doc/{minute}',
             {'at': minute * 60000, 'ms': 100 if 10 <= minute < 25 else 10})
    call('POST', 'signals,latencies/_refresh')
    for key in ['b1', 'a2', 'b1']:
        call('POST', 'signals/_search',
             {'query': {'ids': {'values': ['a1', key]}}})
    for offset in ['0m', '10m', '0m']:
        call('POST', 'latencies/_search', {'size': 0, 'aggs': {'periods': {
            'date_histogram': {'field': 'at', 'fixed_interval': '15m', 'offset': offset},
            'aggs': {'mean': {'avg': {'field': 'ms'}}}}}})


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
            signals = p.startswith('signals')
            assert hits['total'] == {'value': 2 if signals else 6, 'relation': 'eq'}
            if signals:
                results.append(sorted(h['_source']['host'] for h in hits['hits']))
            else:
                results.append([(r['key'] // 60000, r['doc_count'], r['mean']['value'])
                                for r in obj['aggregations']['periods']['buckets']])

    sequence(inspect)
    assert next(rows, None) is None
    print(doc['run'], results)
    assert results[:3] == [['a', 'b'], ['a', 'a'], ['a', 'b']]
    default = [(0, 3, 40), (15, 3, 70)]
    shifted = [(-5, 2, 10), (10, 3, 100), (25, 1, 10)]
    assert results[3:] == [default, shifted, default]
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
