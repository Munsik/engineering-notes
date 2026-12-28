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


def storage():
    doc = {'@timestamp': '2026-12-24T12:00:30Z', 'service': {'name': 'red'}, 'route': ['b', 'a', 'b']}
    for label, extra in [('plain', {}), ('requested', {'index.mapping.source.mode': 'synthetic'}),
                         ('logsdb', {'index.mode': 'logsdb'}), ('columns', {'index.mode': 'logsdb_columnar'})]:
        settings = {'number_of_shards': 1, 'number_of_replicas': 0, **extra}
        props = {'route': {'type': 'keyword'}, 'service.name': {'type': 'keyword'}, '@timestamp': {'type': 'date'}}
        created = api('PUT', label, {'settings': settings, 'mappings': {'properties': props}}, allow=True)
        if not created.get('acknowledged'):
            print(label, created)
            continue
        mode = api('GET', label + '/_settings/index.mode,index.codec,index.mapping.source.mode,index.sort.field?include_defaults=true&flat_settings=true')
        api('PUT', label + '/_doc/1', doc)
        got = api('GET', label + '/_source/1')
        print(label, mode, got, got == doc)


def receipts():
    props = {k: {'type': 'keyword'} for k in ['site', 'host.name', 'data_stream.dataset']}
    props['event.ingested'] = {'type': 'date'}
    api('PUT', 'flow', {'settings': {'number_of_replicas': 0}, 'mappings': {'properties': props}})
    for i, (site, stamp) in enumerate([('A', '11:45:30'), ('B', '11:45:31'), ('A', '12:00:29')]):
        api('PUT', 'flow/_doc/' + str(i) + '?refresh=true', {
            'site': site, 'host.name': 'h', 'data_stream.dataset': 'app',
            'event.ingested': '2026-12-24T' + stamp + 'Z'})
        if i == 0:
            continue
        for suffix in ['', ', site']:
            now = 'TO_DATETIME("2026-12-24T12:00:30Z")'
            query = f"""FROM flow
                | WHERE event.ingested >= {now} - 1 day AND event.ingested <= {now}
                | STATS last_ingested = MAX(event.ingested) BY data_stream.dataset, host.name{suffix}
                | EVAL silent_min = DATE_DIFF("minutes", last_ingested, {now})
                | SORT last_ingested"""
            for condition in ['', ' | WHERE silent_min >= 15']:
                print(i, suffix, condition, api('POST', '_query', {'query': query + condition})['values'])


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
    storage()
    receipts()
finally:
    docker('rm', '-f', '-v', node)
    log.close()
