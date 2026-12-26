"""Audit synthetic approval traces and test the latest-score query."""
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
        ('gates', {'event': 'keyword', 'approved': 'boolean', 'marker': 'boolean'}),
        ('grades', {'@timestamp': 'date', 'run_id': 'keyword', 'correctness': 'double', 'attribution': 'double'})
    ]:
        call('PUT', index, {'settings': settings, 'mappings': {'properties': {
            key: {'type': kind} for key, kind in fields.items()}}})
    for key, approval, marker in [('A', True, True), ('B', False, False),
                                  ('C', False, True), ('D', None, True), ('E', True, False)]:
        row = {'event': key, 'marker': marker}
        if approval is not None:
            row['approved'] = approval
        call('PUT', 'gates/_doc/' + key, row)
    call('POST', 'gates/_refresh')
    for condition in ['approved == false', '(approved == false OR approved IS NULL)']:
        call('POST', '_query', {'query': f'FROM gates | WHERE marker AND {condition} | SORT event | KEEP event'})
    for i, (correct, support) in enumerate([(0.899, 0.8), (0.9, 0.8), (None, 0.8),
                                              (0.9, 0.799), (0.91, 0.81)]):
        key = f'r{i}'
        row = {'run_id': key, '@timestamp': f'2026-01-01T00:0{i}:00Z', 'attribution': support}
        if correct is not None:
            row['correctness'] = correct
        call('PUT', 'grades/_doc/' + key + '?refresh=true', row)
        for extra in ['', ' OR correctness IS NULL OR attribution IS NULL']:
            call('POST', '_query', {'query': 'FROM grades | SORT @timestamp DESC | LIMIT 1 | WHERE correctness < 0.9 OR attribution < 0.8'
                                    + extra + ' | KEEP @timestamp, run_id, correctness, attribution'})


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
            col = obj['columns'][0]['name']
            results.append([r[0 if col == 'event' else 1] for r in obj['values']])

    sequence(inspect)
    assert next(rows, None) is None
    print(doc['run'], results)
    assert results[:2] == [['C'], ['C', 'D']]
    assert results[2::2] == [['r0'], [], [], ['r3'], []]
    assert results[3::2] == [['r0'], [], ['r2'], ['r3'], []]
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
