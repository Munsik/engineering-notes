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


def orders():
    for name in ['ordinary', 'external', 'wrong']:
        api('PUT', name, {'settings': {'number_of_replicas': 0}})
        values = [(3, 'cancelled'), (2, 'paid'), (3, 'cancelled'), (3, 'paid')]
        if name == 'wrong':
            values = [(3, 'paid'), (3, 'cancelled'), (4, 'cancelled')]
        for seq, status in values:
            path = name + '/_doc/A'
            suffix = '' if name == 'ordinary' else f'?version_type=external&version={seq}'
            result = api('PUT', path + suffix, {'seq': seq, 'status': status}, allow=True)
            print(name, seq, status, result.get('result', result.get('status')), api('GET', path)['_source'])


def precision():
    for name, kind in [('millis', 'date'), ('nanos', 'date_nanos')]:
        props = {'host': {'type': 'keyword', 'time_series_dimension': True},
                 'used': {'type': 'long', 'time_series_metric': 'gauge'},
                 '@timestamp': {'type': kind}}
        settings = {'index.mode': 'time_series', 'index.routing_path': ['host'],
                    'index.number_of_replicas': 0, 'index.number_of_shards': 1,
                    'index.time_series.start_time': '2026-12-24T15:00:00Z'}
        api('PUT', '_index_template/' + name, {'index_patterns': [name + '-*'], 'data_stream': {},
            'template': {'settings': settings, 'mappings': {'properties': props}}})
        stream = name + '-test'
        api('PUT', '_data_stream/' + stream)
        for frac, value in [('000100', 10), ('000200', 25), ('000200', 25)]:
            doc = {'@timestamp': '2026-12-24T15:29:00.' + frac + 'Z', 'host': 'x', 'used': value}
            r = api('POST', stream + '/_doc?op_type=create&refresh=true', doc, allow=True)
            print(name, frac, r.get('result', r.get('status')))
        result = api('POST', stream + '/_search', {'sort': ['@timestamp'], '_source': False,
            'fields': [{'field': '@timestamp', 'format': 'strict_date_optional_time_nanos'}, 'used']})
        print(name, [hit['fields'] for hit in result['hits']['hits']])


image = 'docker.elastic.co/elasticsearch/elasticsearch:9.6.0'
node = docker('run', '--pull=never', '-d', '--network=none', '--memory=3g',
              '-e', 'discovery.type=single-node', '-e', 'xpack.security.enabled=false',
              '-e', 'xpack.license.self_generated.type=basic', '-e', 'ES_JAVA_OPTS=-Xms1g -Xmx1g', image)
try:
    print(docker('inspect', '--format', '{{.Image}}', node))
    for _ in range(90):
        time.sleep(1)
        if docker('exec', node, 'sh', '-c', 'curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:9200/ || true') == '200':
            break
    api('GET', '?filter_path=version.number')
    for _ in range(30):
        if api('GET', '_license?filter_path=license.type,license.status', allow=True).get('license', {}).get('type') == 'basic':
            break
        time.sleep(1)
    else:
        raise TimeoutError('basic')
    orders()
    precision()
finally:
    docker('rm', '-f', '-v', node)
    log.close()
