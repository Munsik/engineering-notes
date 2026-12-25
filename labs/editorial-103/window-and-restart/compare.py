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
    def query(q):
        res = api('POST', '_query', {'query': q})
        assert not res.get('is_partial')
        return res['values']

    def put(index, key, **doc):
        api('PUT', f'{index}/_doc/{key}?refresh=true', doc)

    api('PUT', 'scores', {'mappings': {'properties': {
        'timestamp': {'type': 'date'}, 'result_type': {'type': 'keyword'},
        'score': {'type': 'double'}, 'is_interim': {'type': 'boolean'}}}})
    for middle in (89, 90):
        for i, (minute, score, kind, interim) in enumerate([
                (0, 95, 'record', False), (5, middle, 'record', False), (10, 91, 'record', False),
                (0, 99, 'bucket', False), (5, 100, 'record', True)]):
            put('scores', i, timestamp=f'2026-12-25T18:{minute:02d}:00Z',
                score=score, result_type=kind, is_interim=interim)
        rows = query('FROM scores | WHERE is_interim == false '
                     '| STATS peak = MAX(score) WHERE result_type == "record", '
                     'hits = COUNT(*) WHERE result_type == "record" AND score >= 90 '
                     'BY start = BUCKET(timestamp, 600s) | SORT start | LIMIT 10')
        print(middle, rows)
        assert [x[:2] for x in rows] == [[95, 1 + int(middle == 90)], [91, 1]]

    api('PUT', 'receipts', {'mappings': {'properties': {
        'session_id': {'type': 'keyword'}, 'seq': {'type': 'integer'}}}})
    expected = {(s, n) for s in ['before', 'after'] for n in [1, 2]}
    for i, (s, n) in enumerate([('before', 1), ('before', 2), ('before', 2), ('after', 1), ('after', 2)]):
        put('receipts', i, session_id=s, seq=n)
        if i < 3:
            continue
        grouped = query('FROM receipts | STATS copies = COUNT(*) BY seq | SORT seq | LIMIT 10')
        detail = query('FROM receipts | STATS copies = COUNT(*) BY session_id, seq '
                       '| SORT session_id, seq | LIMIT 10')
        missing = sorted(expected - {(s, n) for _, s, n in detail})
        extras = sum(count - 1 for count, _, _ in detail)
        print(i + 1, grouped, detail, missing, extras)
        assert grouped == [[2, 1], [i - 1, 2]]
        assert missing == ([('after', 2)] if i == 3 else []) and extras == 1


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
