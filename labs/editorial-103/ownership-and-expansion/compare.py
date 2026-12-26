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
    api('PUT', 'samples', {'settings': {'number_of_replicas': 0},
        'mappings': {'properties': {'req': {'type': 'keyword'}, 'ms': {'type': 'long'},
                                    'time': {'type': 'date'}}}})
    count = {'value_count': {'field': 'ms'}}
    aggs = {'values_seen': count, 'average': {'avg': {'field': 'ms'}},
            'per_request': {'terms': {'field': 'req'}, 'aggs': {'n': count}}}
    for misplaced in (False, True, False):
        for key, minute, value in [('a', '01', [10, 90] if misplaced else 10),
                                   ('b', '02', None if misplaced else 90)]:
            row = {'time': '2026-01-01T00:'+minute+':00Z', 'req': key}
            if value is not None:
                row['ms'] = value
            api('PUT', 'samples/_doc/'+key, row)
        api('POST', 'samples/_refresh')
        ids, result = search('samples', {'range': {'time': {'gte': '2026-01-01T00:00:00Z',
                              'lt': '2026-01-01T00:15:00Z'}}}, aggs)
        detail = {b['key']: b['n']['value'] for b in result['per_request']['buckets']}
        totals = ids, result['values_seen']['value'], result['average']['value']
        print(totals, detail)
        assert totals == (['a', 'b'], 2, 50)
        assert detail == ({'a': 2, 'b': 0} if misplaced else {'a': 1, 'b': 1})

    def rule(rhs):
        api('PUT', '_synonyms/furniture', {'synonyms_set': [
            {'id': 'one-way', 'synonyms': 'sofa => '+rhs}]})

    rule('couch')
    settings = {'number_of_replicas': 0, 'analysis': {
        'filter': {'expand_words': {'type': 'synonym_graph', 'synonyms_set': 'furniture',
                                    'updateable': True, 'lenient': False}},
        'analyzer': {'lookup': {'tokenizer': 'standard', 'filter': ['lowercase', 'expand_words']}}}}
    api('PUT', 'catalog', {'settings': settings, 'mappings': {'properties': {
        'title': {'type': 'text', 'analyzer': 'standard', 'search_analyzer': 'lookup'}}}})
    for key, title in [('a', 'sofa'), ('b', 'couch')]:
        api('PUT', 'catalog/_doc/'+key, {'title': title})
    api('POST', 'catalog/_refresh')
    for i, rhs in enumerate(('couch', 'sofa, couch', 'couch')):
        if i:
            rule(rhs)
        matches = [search('catalog', {'match': {'title': t}})[0] for t in ('sofa', 'couch')]
        print(rhs, matches)
        assert matches == [['a', 'b'] if i == 1 else ['b'], ['b']]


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
    test()
finally:
    docker('rm', '-f', '-v', node)
    log.close()
