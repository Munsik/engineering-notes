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
    raw = docker('exec', '-i', node, 'curl', '-sS', '-w', '\n%{http_code}', '-X', method,
                 '-H', 'Content-Type: application/json', 'http://127.0.0.1:9200/' + path,
                 '--data-binary', '@-', data=json.dumps(body) if isinstance(body, dict) else body or '')
    data, code = raw.rsplit('\n', 1)
    result = json.loads(data)
    print(json.dumps([method, path, code, result]), file=log, flush=True)
    if not allow and (int(code) >= 400 or result.get('errors')):
        raise ValueError(path, str(result)[:360])
    return result


def sequences():
    for kind in ('long', 'keyword'):
        index = 'seq-' + kind
        api('PUT', index, {'mappings': {'properties': {'seq': {'type': kind}, 'name': {'type': 'keyword'}}}})
        for name, seq in [('a', [7]), ('b', [7, 7]), ('c', [7, 8]), ('d', None)]:
            api('PUT', f'{index}/_doc/{name}?refresh=true', {'name': name, 'seq': seq})
        api('GET', index + '/_search')
        query = f'FROM {index} | EVAL n = MV_COUNT(seq) | KEEP name, n | SORT name'
        print(kind, api('POST', '_query', {'query': query})['values'])
        api('PUT', index + '/_doc/b?refresh=true', {'name': 'b', 'seq': [7]})
        print(kind, api('POST', '_query', {'query': query})['values'])


def subfields():
    api('PUT', 'items', {'mappings': {'properties': {'title': {'type': 'text'}}}})
    for key in ['old', 'new']:
        api('PUT', 'items/_doc/' + key + '?refresh=true', {'title': 'Red Cup'})
        if key == 'old':
            api('PUT', 'items/_mapping', {'properties': {
                'title': {'type': 'text', 'fields': {'raw': {'type': 'keyword'}}}}})
    for step in ['before', 'after']:
        if step == 'after':
            api('POST', 'items/_update_by_query?refresh=true', {'query': {'ids': {'values': ['old']}}})
        for query in [{'match_all': {}}, {'exists': {'field': '_ignored'}},
                      {'term': {'title.raw': 'Red Cup'}}]:
            hits = api('POST', 'items/_search', {'query': query})['hits']['hits']
            print(step, query, sorted(h['_id'] for h in hits))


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
    sequences()
    subfields()
finally:
    docker('rm', '-f', '-v', node)
    log.close()
