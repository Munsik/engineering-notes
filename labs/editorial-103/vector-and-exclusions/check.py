"""Check vector decoding and input selection on synthetic records."""
import base64
import struct
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'field-visibility'))
import trial

coords = [1.0, 2.0, 3.0]
encoded = "P4AAAEAAAABAQAAA"


def sequence(call):
    call('GET', '')
    call('GET', '_license?filter_path=license.type,license.status')
    settings = dict(number_of_shards=1, number_of_replicas=0)
    call('PUT', 'vectors', {'settings': {**settings, 'index.mapping.exclude_source_vectors': False},
                            'mappings': {'properties': {'v': {'type': 'dense_vector', 'dims': 3}}}})
    for key, value in [('a', encoded), ('b', coords)]:
        call('PUT', 'vectors/_doc/' + key, {'v': value})
    call('POST', 'vectors/_refresh')
    for field in ['v', {'field': 'v', 'format': 'binary'}, 'v']:
        call('POST', 'vectors/_search', {'fields': [field]})
    call('PUT', 'requests', {'settings': settings, 'mappings': {'properties': {
        'origin': {'type': 'keyword'}, 'path': {'type': 'keyword'}, 'ms': {'type': 'long'}}}})
    rows = {'A': (0, '/health', 'probe'), 'B': (1, '/health', 'user'),
            'C': (2, '/app', 'user'), 'D': (59999, '/app', None)}
    for key in 'ABCDC':
        ms, path, origin = rows[key]
        event = dict(ms=ms, path=path)
        if origin:
            event['origin'] = origin
        call('PUT', 'requests/_doc/' + key, event)
    call('POST', 'requests/_refresh')
    for term in [None, {'path': '/health'}, {'origin': 'probe'}, None]:
        query = {'filter': [{'range': {'ms': {'gte': 0, 'lt': 60000}}}]}
        if term:
            query['must_not'] = [{'term': term}]
        call('POST', 'requests/_search', {'query': {'bool': query}})


def verify(doc):
    rows = iter(doc['calls'])
    status, decoded, retained = [], [], []

    def inspect(method, path, body=None):
        m, p, b, _, code, obj = next(rows)
        assert (method, path, body) == (m, p, b) and code in (200, 201)
        status.append(code)
        if not p:
            assert obj['version']['number'] == '9.6.0'
        if p.startswith('_license'):
            assert obj['license'] == {'type': 'basic', 'status': 'active'}
        if p.endswith('_search'):
            assert not obj['timed_out'] and not obj['_shards']['failed']
            hits = {h['_id']: h for h in obj['hits']['hits']}
            assert obj['hits']['total'] == {'relation': 'eq', 'value': len(hits)}
            if p.startswith('vectors'):
                assert set(hits) == {'a', 'b'}
                ok = 0
                for key, hit in hits.items():
                    assert hit['_source']['v'] == (encoded if key == 'a' else coords)
                    values = hit['fields']['v']
                    if len(values) == 1 and isinstance(values[0], str):
                        raw = base64.b64decode(values[0], validate=True)
                        assert list(struct.unpack('>fff', raw)) == coords
                        ok += 1
                    else:
                        assert values == coords
                decoded.append(ok)
            else:
                retained.append(''.join(sorted(hits)))

    sequence(inspect)
    assert next(rows, None) is None
    print(doc['run'], decoded, retained)
    assert decoded == [0, 2, 0] and retained == ['ABCD', 'CD', 'BCD', 'ABCD']
    return decoded, retained, status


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
