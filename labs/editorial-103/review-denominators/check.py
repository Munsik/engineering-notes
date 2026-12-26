"""Check cutoff membership and exact string lookup on two fresh nodes."""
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
    for name in ['alerts', 'decisions']:
        props = {'alert_id': {'type': 'keyword'}}
        config = settings.copy()
        if name == 'decisions':
            config['index.mode'] = 'lookup'
            props.update(verdict={'type': 'keyword'}, reviewed_ms={'type': 'long'})
        call('PUT', name, {'settings': config, 'mappings': {'properties': props}})
    for key in 'ABC':
        call('PUT', 'alerts/_doc/' + key, {'alert_id': key})
    for key, value, t in [('A', 'tp', 1000), ('B', 'fp', 1001)]:
        call('PUT', 'decisions/_doc/' + key, dict(alert_id=key, verdict=value, reviewed_ms=t))
    call('POST', 'alerts,decisions/_refresh')
    for expr in ['verdict', 'CASE(reviewed_ms <= 1000, verdict, "pending")']:
        call('POST', '_query', {'query': 'FROM alerts | LOOKUP JOIN decisions ON alert_id '
                                f'| EVAL outcome = {expr} | SORT alert_id | KEEP alert_id, outcome'})
    limited = dict(settings, **{'index.mapping.total_fields.limit': 4,
                               'index.mapping.total_fields.ignore_dynamic_beyond_limit': True})
    template = {'strings': {'match_mapping_type': 'string', 'mapping': {'type': 'keyword'}}}
    for name in ['ordinary', 'exact']:
        call('PUT', name, {'settings': limited, 'mappings': {
            'dynamic_templates': [] if name == 'ordinary' else [template]}})
        for k in ['k1', 'k2', 'k3']:
            call('PUT', name + '/_doc/' + k, {k: 'green'})
        call('POST', name + '/_refresh')
        call('GET', name + '/_mapping')
        for query in [{'match_all': {}}, {'exists': {'field': 'k3'}}, {'term': {'k3': 'green'}}]:
            call('POST', name + '/_search?request_cache=false', {'query': query})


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
        if path == '_query':
            assert not obj.get('is_partial', False)
            assert [x['name'] for x in obj['columns']] == ['alert_id', 'outcome']
            results.append(obj['values'])
        if path.endswith('/_mapping'):
            props = obj[path.split('/')[0]]['mappings']['properties']
            results.append({k: [v['type'], sorted(v.get('fields', {}))] for k, v in props.items()})
        if '/_search?' in path:
            assert not obj['timed_out'] and not obj['_shards']['failed']
            hits = obj['hits']['hits']
            for h in hits:
                assert h['_source'] == {h['_id']: 'green'}
            results.append({h['_id']: h.get('_ignored', []) for h in hits})

    sequence(inspect)
    assert next(rows, None) is None
    print(doc['run'], results)
    assert results[:2] == [[['A', 'tp'], ['B', 'fp'], ['C', None]],
                           [['A', 'tp'], ['B', 'pending'], ['C', 'pending']]]
    assert results[2:6] == [{k: ['text', ['keyword']] for k in ('k1', 'k2')},
                            {'k1': [], 'k2': [], 'k3': ['k3']}, {}, {}]
    assert results[6:] == [{k: ['keyword', []] for k in ('k1', 'k2', 'k3')},
                           {'k1': [], 'k2': [], 'k3': []}, {'k3': []}, {'k3': []}]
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
