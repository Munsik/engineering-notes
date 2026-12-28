"""Run twice with --capture on a Docker host, or replay the stored checks offline."""
from pathlib import Path
import json
import os
import platform
import secrets
import subprocess
import sys
import time

IMAGE = 'docker.elastic.co/elasticsearch/elasticsearch:9.6.0'
INDEX = 'notes-catalog'
RULES = '_synonyms/notes-laptop'
QUERY = {'query': {'match': {'title': 'notebook'}}}


def docker(*args, **kw):
    return subprocess.check_output(['docker', *args], timeout=100, text=True, **kw).strip()


def trial():
    password = secrets.token_hex(24)
    cid = docker('run', '--pull=never', '-d', '--rm', '--network', 'none',
                 '--memory', '2100m', '--cpus', '1',
                 '-e', 'discovery.type=single-node', '-e', 'ELASTIC_PASSWORD',
                 '-e', 'xpack.security.enabled=true', '-e', 'xpack.security.http.ssl.enabled=false',
                 '-e', 'xpack.ml.enabled=false', '-e', 'ingest.geoip.downloader.enabled=false',
                 '-e', 'ES_JAVA_OPTS=-Xms768m -Xmx768m', IMAGE,
                 env=dict(os.environ, ELASTIC_PASSWORD=password))
    try:
        for _ in range(120):
            if docker('exec', cid, 'bash', '-c',
                      'curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:9200 || true') == '401':
                break
            time.sleep(1)
        else:
            raise TimeoutError('startup')

        def call(method, route, body=None):
            config = 'user = "elastic:' + password + '"\n'
            if body is not None:
                config += 'data = ' + json.dumps(json.dumps(body)) + '\n'
            raw = docker('exec', '-i', cid, 'curl', '-sS', '-K', '-', '--max-time', '60',
                         '-H', 'Content-Type: application/json', '-X', method, '-w', '\n%{http_code}',
                         'http://127.0.0.1:9200/' + route, input=config)
            resp, code = raw.rsplit('\n', 1)
            if code not in ('200', '201'):
                raise ValueError((route, code, resp[:300]))
            result = json.loads(resp)
            if result.get('timed_out') or result.get('_shards', {}).get('failed', 0):
                raise ValueError((route, result))
            return result

        out = dict(version=call('GET', '?filter_path=version.number')['version']['number'],
                   arch=platform.machine(), image=IMAGE)
        out['set'] = call('PUT', RULES, {'synonyms_set': [{'id':'init','synonyms':'tv, television'}]})['result']
        out['index'] = call('PUT', INDEX, {
            'settings': {'number_of_shards': 1, 'number_of_replicas': 0, 'refresh_interval': '-1',
                         'analysis': {
                             'filter': {'related': {'type':'synonym_graph', 'synonyms_set':'notes-laptop',
                                                    'updateable':True}},
                             'analyzer': {'words': {'tokenizer':'standard', 'filter':['lowercase','related']}}}},
            'mappings': {'properties': {'title': {'type':'text', 'analyzer':'standard',
                                                  'search_analyzer':'words'}}}})['acknowledged']
        out['document'] = call('PUT', INDEX+'/_doc/1?refresh=true', {'title':'laptop'})['result']

        def stats():
            rc = call('GET', INDEX+'/_stats/request_cache')['_all']['primaries']['request_cache']
            return [rc['hit_count'], rc['miss_count']]

        def probe(name, method, route, body):
            r = call(method, INDEX+route, body)
            n = r['count'] if 'count' in r else r['hits']['total']['value']
            out[name] = [n, *stats()]

        def counts(phase):
            probe(phase+'_count', 'POST', '/_count', QUERY)
            probe(phase+'_zero', 'POST', '/_search', dict(QUERY, size=0))

        out['start'] = stats()
        counts('cold')
        counts('warm')
        r = call('PUT', RULES+'/pair', {'synonyms':'laptop, notebook'})
        out['rule'] = r['result']
        out['reload'] = [d['reloaded_analyzers'] for d in r['reload_analyzers_details']['reload_details']
                         if d['index'] == INDEX]
        out['updated'] = stats()
        counts('after')
        probe('uncached', 'POST', '/_search?request_cache=false', dict(QUERY, size=0))
        probe('top10', 'POST', '/_search', dict(QUERY, size=10))
        out['clear'] = call('POST', INDEX+'/_cache/clear?request=true')['_shards']
        counts('clear1')
        counts('clear2')
        return out
    finally:
        docker('rm', '-f', cid)


if __name__ == '__main__' and sys.argv[1:] == ['--capture']:
    for i in range(2):
        print(json.dumps(trial(), sort_keys=True), flush=True)


def verify():
    runs = Path(__file__).with_name('runs.ndjson').read_text().splitlines()
    if len(runs) != 2:
        raise ValueError('two fresh nodes required')
    for line in runs:
        r = json.loads(line)
        expected = {
            'version':'9.6.0', 'image':IMAGE, 'arch':'arm64', 'set':'created', 'index':True,
            'document':'created', 'start':[0,0], 'rule':'created', 'reload':[['words']],
            'clear':{'total':1, 'successful':1, 'failed':0},
            'cold_count':[0,0,1], 'cold_zero':[0,0,2], 'warm_count':[0,1,2], 'warm_zero':[0,2,2],
            'updated':[2,2], 'after_count':[0,3,2], 'after_zero':[0,4,2], 'uncached':[1,4,2],
            'top10':[1,4,2], 'clear1_count':[1,4,3], 'clear1_zero':[1,4,4],
            'clear2_count':[1,5,4], 'clear2_zero':[1,6,4],
        }
        if r != expected:
            raise ValueError({k: (r.get(k),expected.get(k)) for k in r.keys() | expected.keys()
                              if r.get(k) != expected.get(k)})
    # Earlier ECH and Nori runs were separate and did not include the bypass control.
    folder = Path(__file__).resolve().parents[2]/'search/synonyms/results'
    b, h = [json.loads((folder/f'exp_{k}.json').read_text()) for k in ('b','h')]
    if [b['before']['galaxy'],b['after']['galaxy']] != [0,0]:
        raise ValueError('B: check the observed count')
    if (h['before_count'], h['before_count_again'], h['after_count'], h['after_search_size10'],
        h['after_clear_count'], h['rc_before']['hit_count'], h['rc_after']['hit_count'],
        h['rc_before']['miss_count'], h['rc_after']['miss_count']) != (0,0,0,1,1,1,2,1,1):
        raise ValueError('H: check counts and cache statistics')
    print('B and H reconciled separately. Both isolated runs passed 12 probes each.')


if __name__ == '__main__' and sys.argv[1:] != ['--capture']:
    if sys.argv[1:]:
        raise SystemExit('Use no arguments to verify or --capture to run two isolated trials')
    verify()
