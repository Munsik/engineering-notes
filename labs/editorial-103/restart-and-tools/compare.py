import json
import sys
from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec

HERE = Path(__file__).resolve().parent
spec = spec_from_file_location('local_node', HERE.parent / 'pipeline-and-outcomes' / 'compare.py')
node = module_from_spec(spec)
spec.loader.exec_module(node)


PREFIX = 'run'
START = 1704067200000
STEP = 300000


def sequence(call):
    call('GET', '')
    call('GET', '_license?filter_path=license.type,license.status')
    for name, slots in [('full', list(range(14))), ('gap', [0, 1, 2, 4, 4, *range(5, 14)])]:
        path = '_ml/anomaly_detectors/' + name
        call('PUT', path, dict(analysis_config=dict(bucket_span='5m', detectors=[dict(function='count')]),
                              analysis_limits=dict(model_memory_limit='32mb'), data_description=dict(time_field='time')))
        call('POST', path+'/_open')
        call('POST', path+'/_data', ''.join(json.dumps(dict(time=START+i*STEP))+'\n' for i in slots))
        call('POST', path+'/_close')
        bucket = path+'/results/buckets?exclude_interim=true&sort=timestamp&desc=true&size=12'
        call('GET', bucket)
        call('GET', bucket+'&start=1704067200000&end=1704070800000')
    call('PUT', 'lab-wf-heartbeat', dict(settings=dict(number_of_replicas=0), mappings=dict(properties={
        'workflow':dict(type='keyword'), '@timestamp':dict(type='date')})))
    for stamp in ['00:00', '00:05', '00:00']:
        call('PUT', 'lab-wf-heartbeat/_doc/a?refresh=true', {
            'workflow':'lab-wf-heartbeat','@timestamp':'2024-01-01T'+stamp+':00Z'})
        call('POST', '_query', dict(query="""FROM lab-wf-heartbeat
| WHERE workflow == "lab-wf-heartbeat"
| STATS last_run = MAX(@timestamp), runs = COUNT(*)
| WHERE runs == 0 OR last_run IS NULL OR last_run <= TO_DATETIME("2024-01-01T00:03:00Z") - 3 minutes"""))


def check(doc):
    calls = iter(doc['calls'])
    observed = []
    def replay(method, path, body=None):
        m, p, data, _, status, res = next(calls)
        assert (m, p, data) == (method, path, body)
        assert status == 202 if path.endswith('/_data') else status in (200, 201)
        if not path:
            assert res['version']['number'] == '9.6.0'
        if path.startswith('_license'):
            assert res['license'] == {'status':'active', 'type':'trial'}
        if '/results/buckets' in path:
            assert all(not x['is_interim'] for x in res['buckets'])
            observed.append(sorted([(x['timestamp']-START)//STEP, x['event_count']] for x in res['buckets']))
        if path == '_query':
            assert not res.get('is_partial')
            observed.append(len(res['values']))
    sequence(replay)
    assert next(calls, None) is None
    print(doc['run'], observed)
    for j in [0, 2]:
        assert len(observed[j]) == 12 and observed[j][-1][0] >= 12
        counts = [1]*12
        if j:
            counts[3:5] = [0, 2]
        assert observed[j+1] == [[i,c] for i,c in enumerate(counts)]
    assert observed[4:] == [1, 0, 1]


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    node.sequence = sequence
    for i in (1, 2):
        p = HERE / f'{PREFIX}{i}.json'
        if '--capture' in sys.argv[1:]:
            result = node.capture(i)
            with p.open('x') as out:
                json.dump(result, out, indent=2)
                out.write('\n')
    a, b = [json.loads((HERE / f'{PREFIX}{i}.json').read_text()) for i in (1, 2)]
    assert a['calls'][0][-1]['cluster_uuid'] != b['calls'][0][-1]['cluster_uuid']
    check(a)
    check(b)
