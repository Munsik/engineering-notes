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


def compare(name, key, expected, stages):
    for i, values in enumerate(stages):
        index = name + str(i)
        api('PUT', index, {'settings': {'number_of_shards': 1, 'number_of_replicas': 0},
            'mappings': {'properties': {f: {'type': 'keyword'} for f in ['key', 'detail']}}})
        for value in values:
            api('POST', index + '/_doc', {'key': key, 'detail': value})
        api('POST', index + '/_refresh')
        group = {'terms': {'field': 'key'}}
        for detail in (False, True):
            if detail:
                group['aggs'] = {'parts': {'terms': {'field': 'detail'}}}
            r = api('POST', index + '/_search', {'size': 0, 'aggs': {'groups': group}})
            assert not r['timed_out'] and not r['_shards']['failed']
            row, = r['aggregations']['groups']['buckets']
            print(index, row['key'], row['doc_count'])
            if detail:
                counts = {b['key']: b['doc_count'] for b in row['parts']['buckets']}
                print(counts, 'missing', sorted(set(expected)-counts.keys()),
                      'extra', {k:v-1 for k,v in counts.items() if v>1})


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
    compare('events', '42', ['a','b'], [['a','b'], ['a','a'], ['a','b']])
    compare('receipts', 'X', ['mail','webhook'],
            [['mail','webhook'], ['mail','mail'], ['mail','mail','webhook']])
finally:
    docker('rm', '-f', '-v', node)
    log.close()
