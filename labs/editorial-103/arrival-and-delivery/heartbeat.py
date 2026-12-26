"""Check missing, stale, boundary and recovered heartbeats."""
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
    idx = 'lab-wf-heartbeat'
    props = {'workflow': {'type': 'keyword'}, '@timestamp': {'type': 'date'}}
    call('PUT', idx, {'settings': settings, 'mappings': {'properties': props}})
    query = """FROM lab-wf-heartbeat
| WHERE workflow == "lab-wf-heartbeat"
| STATS last_run = MAX(@timestamp), runs = COUNT(*)
| WHERE runs == 0 OR last_run IS NULL OR last_run <= NOW() - 3 minutes"""
    fixed = query.replace('NOW()', 'TO_DATETIME("2026-01-01T00:03:00.000Z")')
    for key, stamp in [('other', '00:01:00.000'), ('edge', '00:00:00.000'), ('new', '00:00:00.001')]:
        event = {'workflow': 'other' if key == 'other' else idx,
                 '@timestamp': '2026-01-01T' + stamp + 'Z'}
        call('PUT', idx + '/_doc/' + key, event)
        call('POST', idx + '/_refresh')
        for statement in [query, fixed]:
            call('POST', '_query', {'query': statement})


def verify(doc):
    rows = iter(doc['calls'])
    status, values = [], []

    def inspect(method, path, body=None):
        m, p, b, _, code, obj = next(rows)
        assert (method, path, body) == (m, p, b) and code in (200, 201)
        status.append(code)
        if not p:
            assert obj['version']['number'] == '9.6.0'
        if p.startswith('_license'):
            assert obj['license'] == {'type': 'basic', 'status': 'active'}
        if p == '_query':
            assert not obj.get('is_partial', False)
            assert [col['name'] for col in obj['columns']] == ['last_run', 'runs']
            values.append(obj['values'])

    sequence(inspect)
    assert next(rows, None) is None
    print(doc['run'], values)
    assert values == [[[None, 0]], [[None, 0]],
                      [['2026-01-01T00:00:00.000Z', 1]], [['2026-01-01T00:00:00.000Z', 1]],
                      [['2026-01-01T00:00:00.001Z', 2]], []]
    return values, status


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    trial.sequence = sequence
    docs = []
    for n in (1, 2):
        path = HERE / f'heartbeat{n}.json'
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
