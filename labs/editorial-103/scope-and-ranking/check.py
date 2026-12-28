"""Verify distinct host sets and alias-backed vector ranks."""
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
    call('PUT', 'hosts', {'settings': settings, 'mappings': {'properties': {
        'at': {'type': 'date'}, 'host': {'type': 'keyword'}}}})
    for i, h in enumerate('ab'):
        call('PUT', f'hosts/_doc/{i}', {'at': 0, 'host': h})
    for names in ['ab', 'cd', 'ab']:
        for i, h in enumerate(names, 2):
            call('PUT', f'hosts/_doc/{i}', {'at': 900000, 'host': h})
        call('POST', 'hosts/_refresh')
        ids = {'terms': {'field': 'host', 'size': 10}}
        call('POST', 'hosts/_search', {'size': 0, 'aggs': {'all_hosts': ids, 'per': {
            'date_histogram': {'field': 'at', 'fixed_interval': '15m'},
            'aggs': {'hosts': ids}}}})
    for index, order in [('old-set', 'ab'), ('new-set', 'ba')]:
        call('PUT', index, {'settings': settings, 'mappings': {'properties': {
            'v': {'type': 'dense_vector', 'dims': 2, 'index': True, 'similarity': 'cosine'}}}})
        for h, vector in zip(order, [[1, 0], [0, 1]]):
            call('PUT', f'{index}/_doc/{h}', {'v': vector})
    call('POST', 'old-set,new-set/_refresh')
    previous = None
    for index, q in [('old-set', [1, 0]), ('new-set', [1, 0]),
                     ('new-set', [0, 1]), ('old-set', [1, 0])]:
        if index != previous:
            actions = []
            if previous:
                actions.append({'remove': {'index': previous, 'alias': 'read-set', 'must_exist': True}})
            actions.append({'add': {'index': index, 'alias': 'read-set'}})
            call('POST', '_aliases', {'actions': actions})
        call('POST', 'read-set/_search', {'knn': {
            'field': 'v', 'query_vector': q, 'k': 2, 'num_candidates': 2}, 'size': 2})
        previous = index


def verify(doc):
    rows, groups, ranks, status = iter(doc['calls']), [], [], []

    def keys(obj):
        assert obj['sum_other_doc_count'] == 0
        return ''.join(sorted(x['key'] for x in obj['buckets']))

    def inspect(method, path, body=None):
        m, p, b, _, code, obj = next(rows)
        assert (method, path, body) == (m, p, b) and code in (200, 201)
        status.append(code)
        if not p:
            assert obj['version']['number'] == '9.6.0'
        if p.startswith('_license'):
            assert obj['license'] == {'type': 'basic', 'status': 'active'}
        if p == '_aliases':
            assert obj['acknowledged'] and not obj.get('errors')
        if p.endswith('_search'):
            assert not obj['timed_out'] and not obj['_shards']['failed']
            if p.startswith('hosts'):
                assert obj['hits']['total'] == {'value': 4, 'relation': 'eq'}
                a = obj['aggregations']
                buckets = a['per']['buckets']
                assert [(x['key'], x['doc_count']) for x in buckets] == [(0, 2), (900000, 2)]
                groups.append([keys(a['all_hosts'])] + [keys(x['hosts']) for x in buckets])
            else:
                ranks.append([(x['_index'], x['_id']) for x in obj['hits']['hits']])

    sequence(inspect)
    assert next(rows, None) is None
    print(doc['run'], groups, ranks)
    normal = ['ab', 'ab', 'ab']
    assert groups == [normal, ['abcd', 'ab', 'cd'], normal]
    assert ranks == [[(index, key) for key in order] for index, order in
                     [('old-set', 'ab'), ('new-set', 'ba'), ('new-set', 'ab'), ('old-set', 'ab')]]
    return groups, ranks, status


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
