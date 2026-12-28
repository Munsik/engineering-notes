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


def routing():
    api('PUT', 'receipts', {'settings': {'number_of_shards': 4, 'number_of_replicas': 0},
                            'mappings': {'_routing': {'required': True}}})

    def shard(key):
        result = api('GET', 'receipts/_search_shards?routing=' + key + '&filter_path=shards.shard')
        return result['shards'][0][0]['shard']

    original = 'tenant-000'
    first = shard(original)
    alternatives = {}
    for i in range(1, 101):
        key = f'tenant-{i:03}'
        alternatives.setdefault(shard(key) == first, key)
        if len(alternatives) == 2:
            break
    for key in [original, original, '', alternatives[True], alternatives[False]]:
        suffix = '&routing=' + key if key else ''
        result = api('PUT', 'receipts/_create/42?refresh=true' + suffix,
                     {'tenant': original, 'request': 'one'}, allow=True)
        print(key, result.get('status', result.get('result')))
    api('GET', 'receipts/_search')
    api('GET', 'receipts/_search?routing=' + original)
    api('DELETE', 'receipts/_doc/42?refresh=true&routing=' + alternatives[False])
    api('GET', 'receipts/_search')


def migration():
    for src, amounts in [('east', [10, 40]), ('west', [20, 30])]:
        for i, amount in enumerate(amounts, 1):
            api('PUT', f'{src}/_doc/{i}?refresh=true', {'origin': src, 'amount': amount})
    for target, order in [('ew', ['east', 'west']), ('we', ['west', 'east']),
                          ('prefixed', ['east', 'west'])]:
        for src in order:
            request = {'source': {'index': src}, 'dest': {'index': target}}
            if target == 'prefixed':
                request['script'] = {'lang': 'painless', 'source': 'ctx._id = params.prefix + ctx._id',
                                     'params': {'prefix': src + '-'}}
            api('POST', '_reindex?refresh=true', request)
        result = api('POST', target + '/_search', {'aggs': {'amount': {'sum': {'field': 'amount'}}}})
        print(target, result['aggregations'], sorted((h['_id'], h['_source']['amount'])
                                                    for h in result['hits']['hits']))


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
    routing()
    migration()
finally:
    docker('rm', '-f', '-v', node)
    log.close()
