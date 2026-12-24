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
    api('PUT', '_ingest/pipeline/omit', {'processors': [
        {'drop': {'if': "ctx.kind == 'probe'"}}]})
    settings = {'number_of_replicas': 0}
    api('PUT', 'inbox', {'settings': settings})
    def send(keys, pipeline):
        body = ''.join(json.dumps({'create': {'_id': key}})+'\n'+
                       json.dumps({'kind': kind})+'\n' for key, kind in keys)
        result = api('POST', 'inbox/_bulk?refresh=true'+pipeline, body)
        state = [(x['create']['status'], x['create']['result']) for x in result['items']]
        ids = search('inbox', {'match_all': {}})[0]
        print('bulk', result['errors'], state, ids)
        return ids
    rows = [('a', 'order'), ('b', 'probe')]
    first = send(rows, '&pipeline=omit')
    if first == ['a']:
        send(rows[1:], '')

    api('PUT', 'tickets', {'settings': settings, 'mappings': {'properties': {
        'status': {'type': 'keyword'}, 'key': {'type': 'keyword'}}}})
    for key, status in [('a', 'open'), ('b', 'closed'), ('c', None), ('d', 'absent')]:
        doc = {'key': key}
        if status != 'absent':
            doc['status'] = status
        api('PUT', 'tickets/_doc/'+key, doc)
    api('POST', 'tickets/_refresh')
    query = {'bool': {'must_not': [{'term': {'status': 'closed'}}]}}
    print('DSL', search('tickets', query)[0])
    for extra in ('', ' OR status IS NULL'):
        result = api('POST', '_query?allow_partial_results=false',
                     {'query': 'FROM tickets | WHERE status != "closed"'+extra+' | KEEP key | SORT key | LIMIT 10'})
        assert not result.get('is_partial', False)
        print('ES|QL', extra, result['values'])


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
