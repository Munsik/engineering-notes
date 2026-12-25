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


def test():
    definition = dict(description='가' * 180000, processors=[])
    path = '_ingest/pipeline/korean'
    for escaped, size, code in [(False, 540034, 200), (True, 1080034, 400), (False, 540034, 200)]:
        raw = json.dumps(definition, ensure_ascii=escaped, separators=(',', ':'))
        assert len(raw.encode()) == size and json.loads(raw) == definition
        reply = api('PUT', path, raw, allow=True)
        if code == 400:
            assert reply['status'] == 400 and 'max_pipeline_size' in str(reply['error'])
        else:
            assert reply['acknowledged']
        saved = api('GET', path)[path.split('/')[-1]]
        assert {k: saved[k] for k in definition} == definition
        assert set(saved) - set(definition) <= {'created_date_millis', 'modified_date_millis'}
        print(escaped, size, code, 'saved definition matches')

    key = 'A-20261225T0902Z'
    expected = dict(space='A', scheduled='2026-12-25T09:02:00Z', report='v2')
    for index, value in [('current', 'v2'), ('stale', 'v1')]:
        create = index + '/_create/' + key
        assert api('PUT', create, dict(expected, report=value))['result'] == 'created'
        result = api('PUT', create, expected, allow=True)
        assert result['status'] == 409
        stored = api('GET', index+'/_doc/'+key)['_source']
        assert (stored == expected) == (value == 'v2')
        print(index, result['status'], stored['report'], stored == expected)
    assert api('PUT', 'stale/_create/'+key+'-v2', expected)['result'] == 'created'
    for suffix, value in [('', 'v1'), ('-v2', 'v2')]:
        assert api('GET', 'stale/_doc/'+key+suffix)['_source'] == dict(expected, report=value)
        print('stale', key+suffix, value)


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
