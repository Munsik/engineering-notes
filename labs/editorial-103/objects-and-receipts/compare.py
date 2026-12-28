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
    hops = [{'name': 'z', 'ms': 10}, {'name': 'a', 'ms': 90}]
    for idx in ['stored', 'synthetic', 'kept']:
        obj = {'type': 'object', 'properties': {'name': {'type': 'keyword'}, 'ms': {'type': 'integer'}}}
        if idx == 'kept':
            obj['synthetic_source_keep'] = 'all'
        settings = {} if idx == 'stored' else {'index.mapping.source.mode': 'synthetic'}
        api('PUT', idx, {'settings': settings, 'mappings': {'properties': {'hops': obj}}})
        api('PUT', idx + '/_doc/1?refresh=true', {'hops': hops})
        result = api('GET', idx + '/_doc/1')['_source']['hops']
        print(idx, result)
        assert (result == hops) == (idx != 'synthetic')

    api('PUT', 'receipts', {'mappings': {'properties': {
        'host.name': {'type': 'keyword'}, 'data_stream.dataset': {'type': 'keyword'},
        'event.ingested': {'type': 'date'}}}})
    now = 'TO_DATETIME("2026-12-25T09:00:00Z")'
    summary = ('FROM receipts | STATS docs = COUNT(*), stamped = COUNT(event.ingested), '
               'latest = MAX(event.ingested) BY host.name | SORT host.name | LIMIT 10')
    quiet = (f'FROM receipts | WHERE event.ingested >= {now} - 1 day AND event.ingested <= {now} '
             '| STATS last_ingested = MAX(event.ingested) BY data_stream.dataset, host.name '
             f'| EVAL silent_min = DATE_DIFF("minutes", last_ingested, {now}) '
             '| WHERE silent_min >= 15 | KEEP host.name, silent_min | LIMIT 10')
    old, new = ['2026-12-25T08:' + mm + ':00Z' for mm in ('44', '59')]
    for phase, stamps, valid, alert in [('full', [old, new], 2, []), ('partial', [old, None], 1, [['B', 16]]),
                                        ('absent', [None, None], 0, []), ('restored', [old, new], 2, [])]:
        for host, times in [('A', [old, new]), ('B', stamps)]:
            for i, stamp in enumerate(times):
                api('PUT', f'receipts/_doc/{host}{i}?refresh=true',
                    {'host.name': host, 'data_stream.dataset': 'demo', 'event.ingested': stamp})
        rows, alerts = [api('POST', '_query', {'query': q})['values'] for q in (summary, quiet)]
        print(phase, rows, alerts)
        assert [r[:2] for r in rows] == [[2, 2], [2, valid]] and alerts == alert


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
