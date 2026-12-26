"""Compare stats projections and score denominators on disposable nodes."""
import json
import sys
from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec

HERE = Path(__file__).resolve().parent
spec = spec_from_file_location('local_node', HERE.parent / 'pipeline-and-outcomes' / 'compare.py')
node = module_from_spec(spec)
spec.loader.exec_module(node)


FED = '--fed' in sys.argv[1:]
PREFIX = 'fed' if FED else 'run'


def sequence(call):
    call('GET', '')
    call('GET', '_license?filter_path=license.type,license.status')
    path = '_ml/anomaly_detectors/small'
    call('PUT', path, dict(analysis_config=dict(bucket_span='15m', detectors=[dict(function='count')]),
                           analysis_limits=dict(model_memory_limit='16mb'), data_description=dict(time_field='time')))
    call('POST', path+'/_open')
    for suffix in ('', '?filter_path=jobs.job_id,jobs.state,jobs.data_counts.processed_record_count,jobs.model_size_stats.model_bytes,jobs.model_size_stats.memory_status', ''):
        call('GET', path+'/_stats'+suffix)
    if FED:
        call('POST', path+'/_data', '{"time":1700000000000}\n{"time":1700001800000}\n')
        call('POST', path+'/_close')
        call('GET', path+'/_stats')
    call('PUT', 'grades', dict(settings=dict(number_of_replicas=0),
                               mappings=dict(properties=dict(score=dict(type='integer')))))
    for score in [0, None, 0]:
        call('PUT', 'grades/_doc/a', dict(score=1))
        call('PUT', 'grades/_doc/b?refresh=true', {} if score is None else dict(score=score))
        call('POST', 'grades/_search', dict(aggs=dict(rate=dict(avg=dict(field='score')),
                                                       graded=dict(value_count=dict(field='score')))))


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
        if '_stats' in path:
            job, = res['jobs']
            assert job['job_id'] == 'small' and job['state'] == ('closed' if len(observed) == 3 else 'opened')
            stats = job['model_size_stats']
            assert job['data_counts']['processed_record_count'] == (2 if len(observed)==3 else 0)
            if len(observed)==3:
                print('Closed', stats.get('model_bytes'), stats.get('peak_model_bytes'), stats['memory_status'])
            observed.append([stats.get('model_bytes_memory_limit'), 'peak_model_bytes' in stats])
        if path.endswith('_search'):
            assert not res['timed_out'] and not res['_shards']['failed']
            assert sorted(x['_id'] for x in res['hits']['hits']) == ['a','b']
            agg = res['aggregations']
            observed.append([agg['graded']['value'], agg['rate']['value']])
    sequence(replay)
    assert next(calls, None) is None
    print(doc['run'], observed)
    assert observed[:3] == [[16, False], [None, False], [16, False]]
    if FED:
        assert observed[3] == [16777216, True]
    assert observed[3+int(FED):] == [[2, .5], [1, 1], [2, .5]]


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
