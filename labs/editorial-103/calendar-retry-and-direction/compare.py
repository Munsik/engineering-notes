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
    path = '_ml/calendars/window/events'
    api('PUT', '_ml/calendars/window', {})
    event = {'description': 'maintenance', 'start_time': '2026-12-01T01:00:00Z',
             'end_time': '2026-12-01T03:00:00Z'}
    for i in range(2):
        api('POST', path, {'events': [event]})
        items = api('GET', path)['events']
        print('events', len(items), [(x.get('skip_result'), x.get('skip_model_update')) for x in items])
    for item in items:
        api('DELETE', path + '/' + item['event_id'])
    assert not api('GET', path)['events']

    def rule(rhs):
        api('PUT', '_synonyms/furniture', {'synonyms_set': [
            {'id': 'one-way', 'synonyms': rhs}]})

    rule('sofa => sofa, couch')
    settings = {'number_of_replicas': 0, 'analysis': {
        'filter': {'expand_words': {'type': 'synonym_graph', 'synonyms_set': 'furniture',
                                    'updateable': True, 'lenient': False}},
        'analyzer': {'lookup': {'tokenizer': 'standard', 'filter': ['lowercase', 'expand_words']}}}}
    api('PUT', 'catalog', {'settings': settings, 'mappings': {'properties': {
        'title': {'type': 'text', 'analyzer': 'standard', 'search_analyzer': 'lookup'}}}})
    for key, title in [('a', 'sofa'), ('b', 'couch')]:
        api('PUT', 'catalog/_doc/'+key, {'title': title})
    api('POST', 'catalog/_refresh')
    for i, rhs in enumerate(('sofa => sofa, couch', 'sofa, couch', 'sofa => sofa, couch')):
        if i:
            rule(rhs)
        matches = [search('catalog', {'match': {'title': t}})[0] for t in ('sofa', 'couch')]
        print(rhs, matches)
        assert matches == [['a', 'b'], ['a', 'b'] if i == 1 else ['b']]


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
