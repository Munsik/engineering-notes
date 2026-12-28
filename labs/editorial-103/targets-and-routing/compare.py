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
                 '-H', 'Expect:', '-H', 'Content-Type: application/json', 'http://127.0.0.1:9200/' + path,
                 '--data-binary', '@-', data=json.dumps(body) if isinstance(body, dict) else body or '')
    data, code = raw.rsplit('\n', 1)
    head, data = data.split('\n\n', 1)
    warnings = [x for x in head.splitlines() if x.lower().startswith('warning:')]
    if not data.startswith('{'):
        (out / 'unexpected.txt').write_text(raw)
    result = json.loads(data)
    print(json.dumps([method, path, code, result, warnings]), file=log, flush=True)
    if not allow and (int(code) >= 400 or result.get('errors')):
        raise ValueError(path, str(result)[:360])
    return result


def query(q):
    result = api('POST', '_query', {'query': q})
    assert not result.get('is_partial', False)
    return sorted(result['values'])


def setup(name):
    api('PUT', name, dict(settings={'number_of_shards': 2, 'number_of_replicas': 0},
                          mappings={'properties': {f: {'type': 'keyword'} for f in
                                                   ('slot', 'approved_target', 'request_target', 'event_key')}}))


def test():
    setup('decisions')
    for targets, expected in [(('L1', 'L2'), ['match', 'match']),
                              (('L2', 'L1'), ['different', 'different']),
                              (('L1', None), ['match', 'unknown']),
                              (('L1', 'L2'), ['match', 'match'])]:
        for i, target in enumerate(targets, 1):
            api('PUT', f'decisions/_doc/{i}?refresh=true',
                dict(slot=str(i), approved=True, approved_target='L'+str(i), request_target=target))
        rows = query('FROM decisions | WHERE approved == true | EVAL verdict = CASE('
                     'approved_target IS NULL OR request_target IS NULL, "unknown", '
                     'approved_target == request_target, "match", "different") | KEEP slot, verdict')
        print(targets, rows, flush=True)
        assert rows == [['1', expected[0]], ['2', expected[1]]]

    for index, ids in [('sharedkeys', ['b', 'b']), ('uniquekeys', ['b', 'c'])]:
        setup(index)
        routes = {}
        for i in range(20):
            shard = api('GET', f'{index}/_search_shards?routing=r{i}')['shards'][0][0]['shard']
            routes.setdefault(shard, 'r'+str(i))
            if len(routes) == 2:
                break
        assert len(routes) == 2
        for i, key in enumerate(ids):
            api('PUT', f'{index}/_create/{key}?routing={routes[i]}&refresh=true',
                dict(event_key='E'+str(i+1)))
        hits = api('POST', index+'/_search', {'query': {'match_all': {}}})
        assert not hits['timed_out'] and not hits['_shards']['failed']
        assert sorted((h['_id'], h['_source']['event_key']) for h in hits['hits']['hits']) == list(zip(ids, ['E1','E2']))
        groups = query(f'FROM {index} METADATA _id | STATS BY _id')
        events = query(f'FROM {index} | STATS BY event_key')
        print(index, routes, groups, events, flush=True)
        assert groups == [[k] for k in sorted(set(ids))] and events == [['E1'], ['E2']]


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
