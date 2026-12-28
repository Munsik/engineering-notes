"""Two isolated controls. Only --capture launches containers, with networking disabled."""
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'forecast-and-limits'))
import trial

T = 1767225600000
H = 3600000
SIGNAL = [{'ts': T+i*H, 'v': {144: 150, 160: 100}.get(i, 20+i%3)} for i in range(168)]
RANKS = [{'initial': 31-i, 'rank': i} for i in range(1, 31)]
trial.DATA = dict(signal=SIGNAL, ranks=RANKS)


def sequence(send, run, pause=time.sleep):
    send('GET', '')
    send('GET', '_license?filter_path=license.type,license.status')
    for name, rows, types in [('ranks', RANKS, dict(initial='integer', rank='integer')),
                              ('signal', SIGNAL, dict(ts='date', v='double'))]:
        send('PUT', name, {'settings': {'number_of_replicas': 0, 'number_of_shards': 1},
                           'mappings': {'properties': {k: {'type': v} for k, v in types.items()}}})
        bulk = ''.join('{"index":{}}\n'+json.dumps(row)+'\n' for row in rows)
        send('POST', name+'/_bulk?refresh=true&filter_path=errors', bulk)
    for window, bonus in [(0, 0), (10, 50), (30, 50), (30, 1), (10, 50)]:
        body = {'size': 30 if not window else 10,
                'query': {'script_score': {'query': {'match_all': {}},
                                           'script': {'source': "doc['initial'].value"}}}}
        if window:
            body['rescore'] = {'window_size': window, 'query': {
                'rescore_query': {'constant_score': {'filter': {'term': {'rank': 15}}, 'boost': bonus}}}}
        send('POST', 'ranks/_search?filter_path=timed_out,_shards,hits.hits._source,hits.hits._score',
             body, 'rank')
    for name in ['reference', 'custom', 'schedule', 'restored']:
        job = '_ml/anomaly_detectors/'+name
        feed = '_ml/datafeeds/feed-'+name
        detector = {'function': 'high_mean', 'field_name': 'v'}
        if name == 'custom':
            detector['custom_rules'] = [{'actions': ['skip_result'], 'conditions': [
                {'applies_to': 'actual', 'operator': 'gt', 'value': 125}]}]
        send('PUT', job, {'analysis_config': {'bucket_span': '1h', 'detectors': [detector]},
                          'data_description': {'time_field': 'ts'},
                          'analysis_limits': {'model_memory_limit': '16mb'}})
        if name == 'schedule':
            send('PUT', '_ml/calendars/maintenance', {'job_ids': [name]})
            send('POST', '_ml/calendars/maintenance/events', {'events': [{
                'description': 'synthetic', 'start_time': T+144*H, 'end_time': T+145*H}]})
        send('PUT', feed, {'job_id': name, 'indices': ['signal']})
        send('POST', job+'/_open')
        send('POST', feed+'/_start', {'start': str(T), 'end': str(T+168*H)})
        for _ in range(60):
            info = send('GET', job+'/_stats?filter_path=jobs.state,jobs.data_counts.processed_record_count')
            if info['jobs'][0]['state'] == 'closed':
                break
            pause(1)
        else:
            raise TimeoutError(name)
        send('POST', job+'/results/records', {'exclude_interim': True, 'page': {'size': 500}}, name)


def verify(data, run):
    assert data['run'] == run and data['input'] == trial.DATA
    calls = iter(data['calls'])
    def replay(method, path, body=None, tag=None):
        row = next(calls)
        assert row[:4] == [method, path, body, tag] and row[4] in (200, 201)
        r = row[-1]
        if not path:
            assert r['version']['number'] == '9.6.0'
        if path.startswith('_license'):
            assert r['license'] == {'type': 'trial', 'status': 'active'}
        if '_bulk' in path:
            assert not r['errors']
        if tag == 'rank':
            assert not r['timed_out'] and not r['_shards']['failed']
            print(run, [x['_source']['rank'] for x in r['hits']['hits']])
        if '/_stats' in path and r['jobs'][0]['state'] == 'closed':
            assert r['jobs'][0]['data_counts']['processed_record_count'] == 168
        if path.endswith('/results/records'):
            assert len(r['records']) == r['count']
            print(run, tag, sorted(((x['timestamp']-T)//H, x['record_score']) for x in r['records']))
        return r
    sequence(replay, run, lambda _: None)
    assert next(calls, None) is None


if __name__ == '__main__':
    if not __debug__ or sys.argv[1:] not in ([], ['--capture']):
        raise SystemExit('python3 -B compare.py [--capture]')
    trial.sequence = sequence
    for i in [1, 2]:
        p = HERE/f'run{i}.json'
        if sys.argv[1:]:
            result = trial.capture(i)
            with p.open('x') as f:
                json.dump(result, f, indent=2)
                f.write('\n')
        verify(json.loads(p.read_text()), i)
