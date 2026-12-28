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
    api('PUT', 'canary', {'settings': {'number_of_replicas': 0},
        'mappings': {'properties': {'seq': {'type': 'integer'}, 'agent.id': {'type': 'keyword'}}}})
    # One file, one host, one post-cutover interval, no other events.
    for second in ('new', 'old', None, 'new'):
        for seq, owner in ((1, 'new'), (2, second)):
            doc = {'seq': seq}
            if owner:
                doc['agent'] = {'id': owner}
            api('PUT', 'canary/_doc/'+str(seq), doc)
        api('POST', 'canary/_refresh')
        got = api('POST', 'canary/_search?request_cache=false', {'sort': ['seq']})
        assert not got['timed_out'] and got['_shards']['failed'] == 0
        assert got['hits']['total'] == dict(value=2, relation='eq')
        rows = [hit['_source'] for hit in got['hits']['hits']]
        pairs = [(r['seq'], r.get('agent', {}).get('id')) for r in rows]
        print(pairs)
        assert pairs == [(1, 'new'), (2, second)]
        assert (pairs == [(1, 'new'), (2, 'new')]) == (second == 'new')

    for total in (500, 5000, None, 500):
        payload = {'analysis_config': {'bucket_span': '15m', 'detectors': [
            {'function': 'count', 'partition_field_name': 'host.name'}], 'influencers': ['host.name']},
            'max_bucket_cardinality': {'host.name': 500}}
        if total is not None:
            payload['overall_cardinality'] = {'host.name': total}
        value = api('POST', '_ml/anomaly_detectors/_estimate_model_memory', payload, allow=True)
        print(total, value)
        if total is None:
            assert value.get('status') == 400
        else:
            assert value['model_memory_estimate'] == ('26mb' if total == 500 else '167mb')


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
