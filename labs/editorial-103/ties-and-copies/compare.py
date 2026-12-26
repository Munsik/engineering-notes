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


def query(index, body):
    r = api('POST', index+'/_search?request_cache=false', body)
    assert not r['timed_out'] and not r['_shards']['failed']
    return [h['_source'] for h in r['hits']['hits']]


def test():
    api('PUT', 'reviews')
    api('PUT', 'reviews/_doc/yes', dict(alert='A', ms=1000, verdict='TP'))
    for ms, expected in [(999, ['TP']), (1000, ['FP', 'TP']), (1001, ['TP'])]:
        api('PUT', 'reviews/_doc/no?refresh=true', dict(alert='A', ms=ms, verdict='FP'))
        rows = query('reviews', {'query': {'bool': {'filter': [
            {'term': {'alert.keyword': 'A'}}, {'range': {'ms': {'gte': 0, 'lte': 1000}}}
        ]}}, 'sort': [{'ms': 'desc'}], 'size': 2})
        latest = sorted(r['verdict'] for r in rows if r['ms'] == rows[0]['ms'])
        print(ms, latest)
        assert latest == expected

    for version in [1, 2]:
        for section in [1, 2, 3]:
            api('PUT', f'docs{version}/_doc/{section}?refresh=true',
                dict(version=version, section=section))
    for action, name, expected in [('add', 'docs1', [1, 2, 3]),
                                   ('add', 'docs2', [1, 1, 2]),
                                   ('remove', 'docs1', [1, 2, 3])]:
        result = api('POST', '_aliases', {'actions': [{action: {'index': name, 'alias': 'live'}}]})
        assert result['acknowledged']
        rows = query('live', {'query': {'match_all': {}}, 'sort': ['section', 'version'], 'size': 3})
        print(action, name, rows)
        assert [r['section'] for r in rows] == expected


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
