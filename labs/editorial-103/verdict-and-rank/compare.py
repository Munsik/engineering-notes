"""Compare the IDs in a decision window and the order of two fixed vectors."""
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
    for index, fields in [
        ('reviews', {'alert': {'type': 'keyword'}, 'minute': {'type': 'integer'}}),
        ('sections', {'v': {'type': 'dense_vector', 'dims': 2, 'index': False}})
    ]:
        call('PUT', index, {'settings': settings, 'mappings': {'properties': fields}})
    call('PUT', 'reviews/_doc/1', {'alert': 'a', 'minute': 0})
    for minute in (9, 10, 9):
        if minute == 10:
            call('PUT', 'reviews/_doc/3', {'alert': 'a', 'minute': 1})
        call('PUT', 'reviews/_doc/2?refresh=true', {'alert': 'b', 'minute': minute})
        call('GET', 'reviews/_search', {'query': {'range': {'minute': {'gte': 0, 'lt': 10}}}})
        if minute == 10:
            call('DELETE', 'reviews/_doc/3')
    call('PUT', 'sections/_doc/a', {'v': [1, 0]})
    call('PUT', 'sections/_doc/b?refresh=true', {'v': [0, 1]})
    for q in ([1, 0], [0, 1], [1, 0]):
        script = {'source': "cosineSimilarity(params.q, 'v') + 1.0", 'params': {'q': q}}
        call('GET', 'sections/_search', {'query': {'script_score': {
            'query': {'match_all': {}}, 'script': script}}})


def verify(doc):
    rows = iter(doc['calls'])
    results = []

    def inspect(method, path, body=None):
        m, p, b, _, status, obj = next(rows)
        assert (m, p, b) == (method, path, body) and status in (200, 201)
        if not p:
            assert obj['version']['number'] == '9.6.0'
        if p.startswith('_license'):
            assert obj['license'] == {'type': 'basic', 'status': 'active'}
        if p.endswith('_search'):
            assert not obj['timed_out'] and obj['_shards']['failed'] == 0
            hits = obj['hits']
            assert hits['total'] == {'value': 2, 'relation': 'eq'} and len(hits['hits']) == 2
            if p.startswith('reviews'):
                results.append(sorted(x['_source']['alert'] for x in hits['hits']))
            else:
                assert [x['_score'] for x in hits['hits']] == [2, 1]
                results.append([x['_id'] for x in hits['hits']])

    sequence(inspect)
    assert next(rows, None) is None
    print(doc['run'], results)
    ab = ['a', 'b']
    assert results == [ab, ['a', 'a'], ab, ab, ['b', 'a'], ab]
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
