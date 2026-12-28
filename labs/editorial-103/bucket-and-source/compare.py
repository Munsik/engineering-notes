"""Local Docker image only. Pass a new output directory."""
import json
import subprocess
import sys
import time
from pathlib import Path

out = Path(sys.argv[1])
out.mkdir()
log = (out / 'responses.jsonl').open('x')


def docker(*args, data=None):
    return subprocess.check_output(['docker', *args], text=True, input=data, timeout=120).strip()


def api(method, path, body=None, allow=False):
    raw = docker('exec', '-i', node, 'curl', '-sS', '-D', '-', '-w', '\n%{http_code}', '-X', method,
                 '-H', 'Content-Type: application/json', 'http://127.0.0.1:9200/' + path,
                 '--data-binary', '@-', data=json.dumps(body) if isinstance(body, dict) else body or '')
    data, code = raw.rsplit('\n', 1)
    head, data = data.split('\n\n', 1)
    warnings = [x for x in head.splitlines() if x.lower().startswith('warning:')]
    result = json.loads(data)
    print(json.dumps([method, path, code, result, warnings]), file=log, flush=True)
    if not allow and (int(code) >= 400 or result.get('errors')):
        raise ValueError(path, str(result)[:360])
    return result


def search(index, query, aggs=None):
    result = api('POST', index+'/_search?request_cache=false',
                 {'track_total_hits': True, 'query': query, 'aggs': aggs or {}})
    assert not result['timed_out'] and result['_shards']['failed'] == 0
    hits = result['hits']
    ids = sorted(x['_id'] for x in hits['hits'])
    assert hits['total'] == dict(value=len(ids), relation='eq')
    return ids, result.get('aggregations', {})


def test():
    path = '_ml/anomaly_detectors/window'
    start, step = 1704067200000, 300000
    api('PUT', path, dict(analysis_config=dict(bucket_span='5m', detectors=[dict(function='count')]),
        analysis_limits=dict(model_memory_limit='32mb'), data_description=dict(time_field='time')))
    api('POST', path+'/_open')
    slots = [0, 1, 2, 4, 4, *range(5, 14)]
    api('POST', path+'/_data', ''.join(json.dumps(dict(time=start+i*step))+'\n' for i in slots))
    api('POST', path+'/_close')
    for size in (12, 8, 12):
        res = api('GET', path+'/results/buckets?exclude_interim=true&sort=timestamp&desc=true'
                  +f'&start={start}&end={start+12*step}&size={size}')
        rows = [(b['timestamp'], b['event_count']) for b in res['buckets']]
        print(size, res['count'], rows)
        assert res['count'] == 12 and not any(b['is_interim'] for b in res['buckets'])
        assert rows == [(start+i*step, slots.count(i)) for i in range(11, 11-size, -1)]

    api('PUT', 'clauses', {'settings': {'number_of_replicas': 0}, 'mappings': {'properties': {
        'section': {'type': 'keyword'}, 'body': {'type': 'text'}}}})
    docs = {'base': 'Apply by Friday.', 'exception': 'With approval, apply by Monday.'}
    for key, value in docs.items():
        api('PUT', 'clauses/_doc/'+key, {'section': key, 'body': value})
    api('POST', 'clauses/_refresh')
    for fields in (['section', 'body'], ['section'], ['section', 'body']):
        r = api('POST', 'clauses/_search?request_cache=false', {
            'query': {'match': {'body': 'apply'}}, 'sort': ['section'], '_source': fields})
        assert r['_shards']['failed'] == 0 and not r['timed_out']
        hits = r['hits']['hits']
        print(fields, [(h['_id'], h['_source']) for h in hits])
        assert [h['_id'] for h in hits] == list(docs)
        assert [h['_source'] for h in hits] == [
            dict(section=k, body=v) if 'body' in fields else dict(section=k) for k, v in docs.items()]


image = 'docker.elastic.co/elasticsearch/elasticsearch:9.6.0'
node = docker('run', '--pull=never', '-d', '--network=none', '--memory=3g',
              '-e', 'discovery.type=single-node', '-e', 'xpack.security.enabled=false',
              '-e', 'xpack.license.self_generated.type=trial', '-e', 'ES_JAVA_OPTS=-Xms1g -Xmx1g', image)
try:
    print(docker('inspect', '--format', '{{.Image}}', node))
    for _ in range(90):
        time.sleep(1)
        if docker('exec', node, 'sh', '-c', 'curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:9200/ || true') == '200':
            break
    api('GET', '?filter_path=version.number')
    for _ in range(30):
        if api('GET', '_license?filter_path=license.type,license.status', allow=True).get('license', {}).get('type') == 'trial':
            break
        time.sleep(1)
    else:
        raise TimeoutError('trial')
    test()
finally:
    docker('rm', '-f', '-v', node)
    log.close()
