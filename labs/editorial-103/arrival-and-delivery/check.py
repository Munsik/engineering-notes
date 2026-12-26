"""Compare event and arrival windows, then reconcile synthetic receipts."""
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
    call('PUT', 'samples', {'settings': settings, 'mappings': {'properties': {
        'event_ms': {'type': 'long'}, 'arrival_ms': {'type': 'long'}}}})
    for key, event, arrival in [('A', 0, 1), ('B', 299999, 300000), ('C', 300000, 300001)]:
        call('PUT', 'samples/_doc/' + key, dict(event_ms=event, arrival_ms=arrival))
    call('POST', 'samples/_refresh')
    for field in ('event_ms', 'arrival_ms'):
        for start in (0, 300000):
            bounds = {'gte': start, 'lt': start + 300000}
            call('POST', 'samples/_search', {'query': {'range': {field: bounds}}})
    call('PUT', 'receipts', {'settings': settings, 'mappings': {'properties': {
        'slot': {'type': 'keyword'}}}})
    for key, slot in [('one', 'A'), ('two', 'A'), ('three', 'C'), ('four', 'B')]:
        call('PUT', 'receipts/_doc/' + key, {'slot': slot})
        if key in ('three', 'four'):
            call('POST', 'receipts/_refresh')
            call('POST', 'receipts/_search', {'query': {'match_all': {}}})


def verify(doc):
    rows = iter(doc['calls'])
    status, windows, receipts = [], [], []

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
            if p.startswith('samples'):
                windows.append(''.join(sorted(hits)))
            else:
                receipts.append(''.join(sorted(h['_source']['slot'] for h in hits.values())))

    sequence(inspect)
    assert next(rows, None) is None
    print(doc['run'], windows, receipts)
    assert windows == ['AB', 'C', 'A', 'BC']
    assert receipts == ['AAC', 'AABC']
    return windows, receipts, status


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
